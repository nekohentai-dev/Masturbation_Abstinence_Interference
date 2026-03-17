import os
import json
import re
import random
import numpy as np
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import ElasticNetCV
from sklearn.decomposition import NMF

class Analyzer:
    def __init__(self, save_path="analyzer_history.json", settings_path="analyzer_settings.json"):
        self.save_path = save_path
        self.settings_path = settings_path
        self.history = []
        self.last_tag_scores = []
        self.last_nmf_topics = []
        self.last_used_nmf_group = None
        
        self.search_exclude_tags = {"ai_generated", "furry", "guro", "scat"}
        
        # フィルタリング設定のデフォルト
        self.enable_filter = True
        self.filter_prefixes = True
        self.max_nmf_topics = 5
        self.custom_ignore_tags = {
            "highres", "absurdres", "translated", "commentary_request", "english_text",
            "japanese_text", "text", "watermark", "signature", "comic", "patreon", 
            "bad_id", "1girl", "1boy", "solo", "looking_at_viewer", "simple_background",
            "white_background", "transparent_background"
        }
        
        self._load_settings()
        self._load_from_disk()
        
    def _load_settings(self):
        try:
            if os.path.exists(self.settings_path):
                with open(self.settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.enable_filter = data.get("enable_filter", True)
                    self.filter_prefixes = data.get("filter_prefixes", True)
                    if "custom_ignore_tags" in data:
                        self.custom_ignore_tags = set(data["custom_ignore_tags"])
                    if "search_exclude_tags" in data:
                        self.search_exclude_tags = set(data["search_exclude_tags"])
                    if "max_nmf_topics" in data:
                        self.max_nmf_topics = int(data["max_nmf_topics"])
        except Exception as e:
            print(f"Failed to load settings: {e}")
            
    def _save_settings(self):
        try:
            with open(self.settings_path, "w", encoding="utf-8") as f:
                data = {
                    "enable_filter": self.enable_filter,
                    "filter_prefixes": self.filter_prefixes,
                    "max_nmf_topics": self.max_nmf_topics,
                    "custom_ignore_tags": list(self.custom_ignore_tags),
                    "search_exclude_tags": list(self.search_exclude_tags)
                }
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to save settings: {e}")
            
    def _load_from_disk(self):
        try:
            if os.path.exists(self.save_path):
                with open(self.save_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    
                self.history = []
                for item in data:
                    tags = item[0]
                    score = item[1]
                    # 互換性維持: 過去バージョンで "tag1 tag2" と保存されていた場合はリストに戻す
                    if isinstance(tags, str):
                        tags = tags.split()
                    self.history.append((tags, score))
                print(f"Loaded {len(self.history)} previous evaluations.")
        except Exception as e:
            print(f"Failed to load history: {e}")
            
    def _save_to_disk(self):
        try:
            with open(self.save_path, "w", encoding="utf-8") as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Failed to save history: {e}")
            
    def add_feedback(self, score, tags):
        # タグは生のリストのまま保存し、フィルタリングは計算時に行う
        self.history.append((tags, score))
        self._save_to_disk()
                
    def undo_last(self):
        """直前の評価を取り消します。"""
        if self.history:
            self.history.pop()
            self._save_to_disk()
            return True
        return False
        
    def get_top_tags(self, limit=10, target_group_idx=None):
        # 履歴が少ない場合はランダム
        if len(self.history) < 5: # 少しデータが貯まるまで待つ方が安定します
            return []
            
        X_strings = []
        y = []
        
        # 3. 直近の評価を重視する「時間減衰（忘却機能）」の導入用
        weights = []
        total_samples = len(self.history)
        
        # 4. 外見・髪色などの「属性タグ」の正規表現ブロック
        # xxx_hair, xxx_eyes, xxx_background, xxx_skin などを除外
        attr_pattern = re.compile(r'_(hair|eyes|background|skin)$|^hair_')
        
        for i, (tags, score) in enumerate(self.history):
            if self.enable_filter:
                filtered_tags = [t for t in tags if t not in self.custom_ignore_tags]
                if self.filter_prefixes:
                    filtered_tags = [t for t in filtered_tags if not t.startswith(("artist:", "character:"))]
                # 正規表現フィルターの適用
                filtered_tags = [t for t in filtered_tags if not attr_pattern.search(t)]
            else:
                filtered_tags = tags
                
            tag_string = " ".join(filtered_tags)
            X_strings.append(tag_string)
            
            # 1. 評価スコア（目的変数）の正規化 (-1.0 〜 1.0)
            # 現在のscoreは0, 50, 100を想定しているためスケーリング
            normalized_score = (score - 50.0) / 50.0
            y.append(normalized_score)
            
            # 時間減衰ウェイト: 古いものほど小さく(例: 0.2), 新しいものほど大きく(1.0)
            # 指数減衰させることで直近の変化にすぐついていく
            decay_rate = 0.05
            age = total_samples - 1 - i
            weight = np.exp(-decay_rate * age)
            weights.append(weight)
        
        # TF-IDFではなく、単純な有無(binary=True)でベクトル化
        # min_df=2 にすることで、1回しか登場していない完全なノイズタグを最初から除外します
        vectorizer = CountVectorizer(min_df=2, binary=True, token_pattern=r"(?u)\S+")
        
        try:
            X = vectorizer.fit_transform(X_strings)
            
            # 2. ElasticNetCV による L1(Lasso) と L2(Ridge) のハイブリッド最適化
            # Lassoの強力な「特徴（性癖）の抽出精度」と、
            # Ridgeの「幅広い関連タグへの緩やかなスコア分配」を両立させます。
            # データに合わせてベストな L1/L2 比率(l1_ratio)を自動で探し出します。
            model = ElasticNetCV(
                l1_ratio=[.1, .5, .7, .9, .95, .99, 1],
                cv=min(5, max(2, total_samples // 3)), 
                max_iter=10000, 
                tol=1e-3, 
                random_state=42
            )
            model.fit(X, y, sample_weight=np.array(weights))
            
            feature_names = vectorizer.get_feature_names_out()
            tag_scores = list(zip(feature_names, model.coef_))
            
            self.last_tag_scores = sorted(tag_scores, key=lambda x: x[1], reverse=True)
            self.last_tag_scores = sorted(tag_scores, key=lambda x: x[1], reverse=True)
            
            # マイナスのタグ（嫌い）を抽出 (ElasticNetの結果から全体共通の地雷タグを取得)
            negative_tags = [(tag, coef) for tag, coef in self.last_tag_scores if coef < 0]
            
            selected_tags = []
            
            # --- 新機能: NMFによる性癖クラスタリング ---
            # 1. 好き(Score > 50)と評価された画像だけを抽出
            liked_strings = []
            
            # 4. 外見・髪色などの「属性タグ」の正規表現ブロック
            # xxx_hair, xxx_eyes, xxx_background, xxx_skin などを除外
            attr_pattern = re.compile(r'_(hair|eyes|background|skin)$|^hair_')
            
            for tags, score in self.history:
                if score > 50:
                    if self.enable_filter:
                        filtered = [t for t in tags if t not in self.custom_ignore_tags]
                        if self.filter_prefixes:
                            filtered = [t for t in filtered if not t.startswith(("artist:", "character:"))]
                        filtered = [t for t in filtered if not attr_pattern.search(t)]
                    else:
                        filtered = tags
                    liked_strings.append(" ".join(filtered))
                    
            # 2. クラスタリングには最低限のデータが必要
            nmf_success = False
            if len(liked_strings) >= 5:
                nmf_vectorizer = CountVectorizer(min_df=2, binary=True, token_pattern=r"(?u)\S+")
                try:
                    X_liked = nmf_vectorizer.fit_transform(liked_strings)
                    
                    # トピック数(性癖グループの数)を動的に決定。設定値(デフォルト5)を上限とする
                    n_topics = min(self.max_nmf_topics, max(2, len(liked_strings) // 5))
                    
                    nmf_model = NMF(n_components=n_topics, random_state=42, init='nndsvda', max_iter=1000)
                    W = nmf_model.fit_transform(X_liked)
                    H = nmf_model.components_
                    
                    # 3. 検索クエリの生成: 今回の検索で使う性癖グループ(トピック)をランダムに1つ選ぶ
                    chosen_topic_idx = random.randint(0, n_topics - 1)
                    topic_weights = H[chosen_topic_idx]
                    
                    feature_names_nmf = nmf_vectorizer.get_feature_names_out()
                    
                    # 分析されたすべてのトピック（性癖グループ）をUI表示用に保存
                    self.last_nmf_topics = []
                    for topic_idx, topic in enumerate(H):
                        top_idx = topic.argsort()[:-11:-1] # 各トピックの上位10件
                        topic_tags = [(feature_names_nmf[i], topic[i]) for i in top_idx if topic[i] > 0]
                        if topic_tags:
                            self.last_nmf_topics.append(topic_tags)

                    # 3. 検索クエリの生成: 今回の検索で使う性癖グループ(トピック)をランダムに1つ選ぶ、または指定されたものを使う
                    if target_group_idx is not None and 0 <= target_group_idx < len(self.last_nmf_topics):
                        chosen_topic_idx = target_group_idx
                    else:
                        chosen_topic_idx = random.randint(0, len(self.last_nmf_topics) - 1)
                        
                    self.last_used_nmf_group = chosen_topic_idx + 1 # 1-indexed (Group 1, Group 2...)
                    chosen_topic_tags = self.last_nmf_topics[chosen_topic_idx]
                    
                    # 選ばれたトピックの中から上位のタグをピックアップ
                    for tag, weight in chosen_topic_tags:
                        if len(selected_tags) < limit:
                            selected_tags.append(tag)
                            
                    nmf_success = len(selected_tags) > 0
                except Exception as e:
                    print(f"NMF error: {e}")
            
            # NMFによる抽出ができなかった場合（データ不足など）のフォールバック
            if not nmf_success:
                self.last_nmf_topics = [] # クリア
                positive_tags = [(tag, coef) for tag, coef in self.last_tag_scores if coef > 0]
                if not positive_tags:
                    return []
                tags_list, weights_list = zip(*positive_tags)
                weights_list = np.array(weights_list)
                temperature = 0.5
                exp_weights = np.exp(weights_list / temperature)
                probs = exp_weights / np.sum(exp_weights)
                num_samples = min(limit, len(positive_tags))
                selected_tags = np.random.choice(tags_list, size=num_samples, replace=False, p=probs).tolist()
            
            # 全体共通の地雷タグ(マイナスタグ)を追加する
            if negative_tags:
                # 嫌いなタグのワースト3を取得してマイナス検索として付与
                worst_tags = sorted(negative_tags, key=lambda x: x[1])[:3]
                for worst_tag, _ in worst_tags:
                    selected_tags.append(f"-{worst_tag}")
            
            return selected_tags
            
        except ValueError:
            # 語彙が少なすぎる（共通タグがない）場合のエラー回避
            return []
        except Exception as e:
            print(f"ML analysis error: {e}")
            return []
