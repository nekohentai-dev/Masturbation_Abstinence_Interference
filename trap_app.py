import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import random

import os
import sys

# Modulesディレクトリをパスに追加
module_dir = os.path.join(os.getcwd(), "Modules")
if module_dir not in sys.path:
    sys.path.insert(0, module_dir)

from asset_manager import AssetManager
from visual_traps import VisualTraps
from audio_traps import AudioTraps
from psychological_traps import PsychologicalTraps
from interactive_traps import InteractiveTraps

class TrapApp:
    def __init__(self, root:tk.Tk):
        self.root = root
        self.root.title("禁欲サポーター（裏：トラップアプリ）")
        self.root.geometry("450x350")
        
        self.fetishes = []
        self.target_days = 0 
        self.is_unlimited = False
        
        # デバッグモード（10秒 = 1日として時間経過を早める）
        self.debug_mode = tk.BooleanVar(value=True)
        
        self.start_time = None
        self.is_running = False
        
        # 各トラップ・マネージャーの初期化
        self.asset_manager = AssetManager()
        self.visual_traps = VisualTraps(self.asset_manager)
        self.audio_traps = AudioTraps(self.asset_manager)
        self.psych_traps = PsychologicalTraps()
        self.interact_traps = InteractiveTraps(self.asset_manager)
        
        self.create_menu()
        self.setup_ui()
        
    def create_menu(self):
        """メニューバーの作成"""
        menubar = tk.Menu(self.root)
        
        # ツールメニュー
        tool_menu = tk.Menu(menubar, tearoff=0)
        tool_menu.add_command(label="性癖アナライザー（手動分析）を起動", command=self.launch_analyzer_gui)
        menubar.add_cascade(label="ツール", menu=tool_menu)
        
        self.root.config(menu=menubar)
        
    def launch_analyzer_gui(self):
        """Modulesディレクトリのanalyzer_gui.pyを別プロセスとして起動する"""
        try:
            import subprocess
            import sys
            import os
            
            # Modulesディレクトリ内の analyzer_gui.py を起動
            target_script = os.path.join(os.getcwd(), "Modules", "analyzer_gui.py")
            if not os.path.exists(target_script):
                messagebox.showerror("エラー", "Modulesディレクトリ内に analyzer_gui.py が見つかりません。")
                return
                
            subprocess.Popen([sys.executable, target_script], cwd=os.path.join(os.getcwd(), "Modules"))
            messagebox.showinfo("起動", "性癖アナライザーを別ウィンドウで起動しました。")
            
        except Exception as e:
            messagebox.showerror("エラー", f"アナライザーの起動に失敗しました:\n{e}")
            
    def setup_ui(self):
        """初期設定（プロファイリング）画面"""
        self.setup_frame = ttk.Frame(self.root, padding=20)
        self.setup_frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(self.setup_frame, text="設定プロファイリング", font=("", 14, "bold")).pack(pady=(0, 10))
        
        # SexualityAnalyzerからの自動読み込み
        ttk.Label(self.setup_frame, text="SexualityAnalyzerから性癖データを自動分析しますか？").pack(anchor=tk.W)
        self.use_analyzer_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.setup_frame, text="APIと過去の履歴を利用して分析する", variable=self.use_analyzer_var).pack(anchor=tk.W, pady=(0, 10))
        
        # フェティッシュ手動入力
        ttk.Label(self.setup_frame, text="手動で追加の「特定の好み」を入力（カンマ区切り）").pack(anchor=tk.W)
        self.fetish_entry = ttk.Entry(self.setup_frame, width=50)
        self.fetish_entry.insert(0, "例：制服, 巨乳, 足, お姉さん")
        self.fetish_entry.pack(fill=tk.X, pady=(0, 15))
        
        # 目標設定
        ttk.Label(self.setup_frame, text="目標期間を選択してください。").pack(anchor=tk.W)
        self.target_combo = ttk.Combobox(self.setup_frame, values=["3日間", "7日間", "14日間", "30日間", "無制限"], state="readonly")
        self.target_combo.current(3) # デフォルト30日
        self.target_combo.pack(fill=tk.X, pady=(0, 15))
        
        # デバッグモード（テスト用）
        ttk.Checkbutton(self.setup_frame, text="デバッグ・動作確認モード (1秒 = 約2.4時間(10秒=1日))", variable=self.debug_mode).pack(anchor=tk.W, pady=(0, 15))
        
        # 開始ボタン
        ttk.Button(self.setup_frame, text="禁欲を開始する", command=self.start_abstinence).pack(pady=10)
        
    def start_abstinence(self):
        """入力情報を保存してタイマーを開始"""
        fetish_text = self.fetish_entry.get()
        # カンマ区切りでリスト化
        self.fetishes = [f.strip() for f in fetish_text.split(",") if f.strip() and "例：" not in f]
        
        # SexualityAnalyzer連携
        if self.use_analyzer_var.get():
            analyzed_tags = self.analyze_sexuality()
            if analyzed_tags:
                self.fetishes.extend(analyzed_tags)
                print(f"自動抽出された性癖タグ: {analyzed_tags}")
                messagebox.showinfo("プロファイリング完了", f"SexualityAnalyzerから以下の性癖を抽出しました:\n{', '.join(analyzed_tags)}")
            else:
                print("SexualityAnalyzerによる自動抽出がスキップされたか、データがありませんでした。")

        if not self.fetishes:
            self.fetishes = ["アニメ", "特定のシチュエーション"] # デフォルト値
            
        target_str = self.target_combo.get()
        if "無制限" in target_str:
            self.is_unlimited = True
            self.target_days = 9999
        else:
            self.target_days = int(target_str.replace("日間", ""))
            
        # 画面切替
        self.setup_frame.destroy()
        self.build_main_ui()
        
        self.start_time = time.time()
        self.is_running = True
        
        # タイマーの画面更新ループ開始
        self.update_timer()
        
        # インタラクティブトラップ（NGワード監視）開始
        self.interact_traps.start_ng_word_monitoring()
        
        # バックグラウンドのトラップ処理スレッド開始
        threading.Thread(target=self.trap_loop, daemon=True).start()
    def analyze_sexuality(self):
        """ModulesディレクトリのAnalyzerを利用して性癖をプロファイリングする"""
        import os
        import sys
        
        module_dir = os.path.join(os.getcwd(), "Modules")
        if module_dir not in sys.path:
            sys.path.insert(0, module_dir)
            
        try:
            env_path = os.path.join(module_dir, ".env")
            has_api_key = False
            if os.path.exists(env_path):
                from dotenv import load_dotenv
                load_dotenv(env_path)
                if (os.getenv("api_key") or os.getenv("API_KEY")) and \
                   (os.getenv("user_id") or os.getenv("USER_ID")):
                    has_api_key = True
            
            if not has_api_key:
                print("APIキーが見つからないため、自動抽出をスキップします。")
                return []
                
            from analyzer import Analyzer
            
            history_path = os.path.join(module_dir, "analyzer_history.json")
            settings_path = os.path.join(module_dir, "analyzer_settings.json")
            
            if not os.path.exists(history_path):
                print("分析用の履歴データがModulesディレクトリに見つからないためスキップします。")
                return []

            ml_analyzer = Analyzer(save_path=history_path, settings_path=settings_path)
            top_tags = ml_analyzer.get_top_tags(limit=5)
            
            return [t for t in top_tags if not str(t).startswith("-")]
            
        except ImportError as e:
            print(f"モジュールインポートに失敗しました: {e}")
            return []
        except Exception as e:
            print(f"分析処理中にエラーが発生しました: {e}")
            return []

    def build_main_ui(self):
        """メインのタイマー画面"""
        self.main_frame = ttk.Frame(self.root, padding=20)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        self.status_label = ttk.Label(self.main_frame, text="🔥 禁欲（オナ禁）進行中... 🔥", font=("", 16, "bold"))
        self.status_label.pack(pady=10)
        
        self.time_label = ttk.Label(self.main_frame, text="0日 0時間 0分 0秒", font=("", 24))
        self.time_label.pack(pady=15)
        
        target_text = "無制限" if self.is_unlimited else f"{self.target_days}日間"
        self.target_label = ttk.Label(self.main_frame, text=f"目標: {target_text}")
        self.target_label.pack(pady=5)

        ttk.Button(self.main_frame, text="誘惑に負ける（リセット）", command=self.reset).pack(pady=30)
        
    def get_elapsed_virtual_time(self):
        """経過時間を取得（デバッグモードなら加速させる）"""
        real_elapsed = time.time() - self.start_time
        # デバッグモード：10秒で1日経過（1秒 = 8640秒）
        if self.debug_mode.get():
            return real_elapsed * 8640
        return real_elapsed
        
    def update_timer(self):
        """タイマーUIの定期更新"""
        if not self.is_running:
            return
            
        elapsed = self.get_elapsed_virtual_time()
        
        days = int(elapsed // 86400)
        hours = int((elapsed % 86400) // 3600)
        minutes = int((elapsed % 3600) // 60)
        seconds = int(elapsed % 60)
        
        self.time_label.config(text=f"{days}日 {hours}時間 {minutes}分 {seconds}秒")
        
        # 100msごとに更新
        self.root.after(100, self.update_timer)
        
    def reset(self):
        """リセットボタン処理"""
        if messagebox.askyesno("警告", "本当にリセットしますか？\n（実際はここでペナルティ機能が発動します）"):
            self.is_running = False
            self.interact_traps.stop_ng_word_monitoring()
            messagebox.showinfo("失敗", "誘惑に負けましたね。次は頑張ってください。")
            self.root.destroy()
            
    def trap_loop(self):
        """バックグラウンドで時間を監視し、各モジュールのトラップを発動させるスレッド"""
        last_trap_day = -1
        while self.is_running:
            time.sleep(1) # 1秒ごとにチェック
            elapsed = self.get_elapsed_virtual_time()
            elapsed_days = elapsed / 86400.0
            current_day = int(elapsed_days)
            
            # --- エスカレートロジックの実装 ---
            # 1. 一定日数経過した瞬間に「確定トラップ」または「大きな変化」を発動
            if current_day > last_trap_day and current_day > 0:
                self.trigger_daily_escalation(current_day)
                last_trap_day = current_day
                
            # 2. ランダムなサブリミナルフラッシュ (視覚)
            base_probability = 0.01 
            escalated_probability = min(0.15, base_probability + (0.01 * elapsed_days)) 
            if random.random() < escalated_probability:
                self.root.after(0, self.visual_traps.trigger_subliminal, self.root)
                
            # 3. ランダムな環境音・幻聴 (聴覚)
            if random.random() < escalated_probability * 0.5:
                self.audio_traps.trigger_ghost_whisper()
                
            # 4. ランダムな仲間脱落・健康情報通知 (心理)
            if random.random() < 0.005 + (0.002 * elapsed_days):
                if random.random() < 0.5:
                    self.psych_traps.show_fake_health_info()
                else:
                    self.psych_traps.show_comrade_dropout()
                    
    def trigger_daily_escalation(self, day):
        """日数が経過したタイミングで発動する強めのトラップ"""
        # 1. 壁紙のブレンド/変更
        self.visual_traps.blend_wallpaper(day * 10)
        
        # 2. フェイクDM通知 または フェイクシステム通知音
        if random.random() < 0.5:
            f_word = random.choice(self.fetishes) if self.fetishes else "あのシチュエーション"
            self.psych_traps.show_fake_dm(f_word)
        else:
            self.audio_traps.trigger_fake_notification_sound()
            
        # 3. 絶対に押すなウィジェットの表示
        self.root.after(0, self.interact_traps.show_do_not_press_widget, self.root, self.fetishes)

if __name__ == "__main__":
    root = tk.Tk()
    app = TrapApp(root)
    root.mainloop()
