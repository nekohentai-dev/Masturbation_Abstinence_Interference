import random
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import sv_ttk

from api_fetcher import Rule34Fetcher
from analyzer import Analyzer

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("性癖アナライザー (Sexuality Analyzer)")
        self.geometry("900x850")
        
        sv_ttk.set_theme("dark")
        
        default_font = ("Segoe UI", 10)
        self.option_add("*Font", default_font)
        
        style = ttk.Style()
        style.configure("Treeview", rowheight=28)
        
        try:
            self.fetcher = Rule34Fetcher()
        except ValueError as e:
            messagebox.showerror("設定エラー", str(e))
            self.destroy()
            return

        self.analyzer = Analyzer()
        
        self.current_post = None
        self.current_image = None
        self.target_post = None
        self.current_query = None
        self.retry_count = 0
        self.browsing_history = []
        
        self.bind("<Control-z>", self._undo)
        self.bind("<Control-s>", self._save_image_local)
        
        self._create_widgets()
        self.load_next_image()
        
    def _create_widgets(self):
        # 外枠
        self.outer_frame = ttk.Frame(self)
        self.outer_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 左側（従来通りのメイン画面）
        self.main_frame = ttk.Frame(self.outer_frame)
        self.main_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 右側全体用フレーム
        self.right_panel = ttk.Frame(self.outer_frame, width=300)

        # 1. リアルタイムタグスコア用サイドバー
        self.sidebar_frame = ttk.Frame(self.right_panel)
        
        sidebar_lbl = ttk.Label(self.sidebar_frame, text="リアルタイムタグスコア", font=("", 12, "bold"))
        sidebar_lbl.pack(pady=(0, 5))
        
        search_f = ttk.Frame(self.sidebar_frame)
        search_f.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(search_f, text="検索:").pack(side=tk.LEFT)
        self.inline_search_var = tk.StringVar()
        ttk.Entry(search_f, textvariable=self.inline_search_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5,0))
        
        cols = ("Tag", "Score")
        self.inline_tree = ttk.Treeview(self.sidebar_frame, columns=cols, show="headings")
        self.inline_tree.heading("Tag", text="タグ")
        self.inline_tree.heading("Score", text="スコア係数")
        self.inline_tree.column("Tag", width=200, anchor=tk.W)
        self.inline_tree.column("Score", width=80, anchor=tk.E)
        
        sb = ttk.Scrollbar(self.sidebar_frame, orient=tk.VERTICAL, command=self.inline_tree.yview)
        self.inline_tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.inline_tree.pack(fill=tk.BOTH, expand=True)
        self.inline_search_var.trace_add("write", lambda *a: self._update_inline_tree())
        
        # 2. 検索クエリ用サイドバー
        self.query_sidebar_frame = ttk.Frame(self.right_panel)
        
        query_lbl = ttk.Label(self.query_sidebar_frame, text="現在の検索クエリ", font=("", 12, "bold"))
        query_lbl.pack(pady=(10, 5))
        
        self.query_tree = ttk.Treeview(self.query_sidebar_frame, columns=("Tag",), show="headings")
        self.query_tree.heading("Tag", text="検索クエリタグ")
        self.query_tree.column("Tag", width=280, anchor=tk.W)
        
        q_sb = ttk.Scrollbar(self.query_sidebar_frame, orient=tk.VERTICAL, command=self.query_tree.yview)
        self.query_tree.configure(yscrollcommand=q_sb.set)
        q_sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.query_tree.pack(fill=tk.BOTH, expand=True)

        # 3. NMF性癖クラスタ表示用サイドバー
        self.nmf_sidebar_frame = ttk.Frame(self.right_panel)
        
        nmf_lbl = ttk.Label(self.nmf_sidebar_frame, text="NMF 性癖グループ", font=("", 12, "bold"))
        nmf_lbl.pack(pady=(10, 5))
        
        self.nmf_tree = ttk.Treeview(self.nmf_sidebar_frame, columns=("Tag", "Weight"), show="tree headings")
        self.nmf_tree.heading("#0", text="グループ")
        self.nmf_tree.heading("Tag", text="タグ")
        self.nmf_tree.heading("Weight", text="重み")
        self.nmf_tree.column("#0", width=80, anchor=tk.W)
        self.nmf_tree.column("Tag", width=150, anchor=tk.W)
        self.nmf_tree.column("Weight", width=50, anchor=tk.E)
        
        n_sb = ttk.Scrollbar(self.nmf_sidebar_frame, orient=tk.VERTICAL, command=self.nmf_tree.yview)
        self.nmf_tree.configure(yscrollcommand=n_sb.set)
        n_sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.nmf_tree.pack(fill=tk.BOTH, expand=True)

        self.btn_copy_nmf = ttk.Button(self.nmf_sidebar_frame, text="📋 タグをクリップボードにコピー", command=self._copy_nmf_tags)
        self.btn_copy_nmf.pack(fill=tk.X, pady=(5,0))

        # 4. 現在の画像のタグ一覧 (Quick Filter)
        self.current_tags_sidebar_frame = ttk.Frame(self.right_panel)
        curr_tags_lbl = ttk.Label(self.current_tags_sidebar_frame, text="現在の画像のタグ", font=("", 12, "bold"))
        curr_tags_lbl.pack(pady=(10, 5))
        curr_tags_sub = ttk.Label(self.current_tags_sidebar_frame, text="(ダブルクリックで即除外)", font=("", 9))
        curr_tags_sub.pack(pady=(0, 5))
        
        self.current_tags_tree = ttk.Treeview(self.current_tags_sidebar_frame, columns=("Tag",), show="headings")
        self.current_tags_tree.heading("Tag", text="タグ")
        self.current_tags_tree.column("Tag", width=200, anchor=tk.W)
        self.current_tags_tree.bind("<Double-1>", self._quick_exclude_tag)
        
        ct_sb = ttk.Scrollbar(self.current_tags_sidebar_frame, orient=tk.VERTICAL, command=self.current_tags_tree.yview)
        self.current_tags_tree.configure(yscrollcommand=ct_sb.set)
        ct_sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.current_tags_tree.pack(fill=tk.BOTH, expand=True)
        
        # 画像表示用ラベル
        self.image_label = ttk.Label(self.main_frame, text="画像を読み込み中...")
        self.image_label.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # コントロールパネル
        self.control_frame = ttk.Frame(self.main_frame)
        self.control_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        # 評価ボタン用フレーム
        self.eval_frame = ttk.Frame(self.control_frame)
        self.eval_frame.pack(pady=15) # Increased padding
        
        # Undoボタン
        self.btn_undo = ttk.Button(self.eval_frame, text="↶ 戻る", command=self._undo, width=12)
        self.btn_undo.pack(side=tk.LEFT, padx=(0, 20))

        # 嫌いボタン (score 0)
        self.btn_dislike = ttk.Button(self.eval_frame, text="👎 嫌い", command=lambda: self.on_eval(0), width=18, style="Accent.TButton")
        self.btn_dislike.pack(side=tk.LEFT, padx=15)

        # 普通ボタン (score 50)
        self.btn_neutral = ttk.Button(self.eval_frame, text="😐 普通", command=lambda: self.on_eval(50), width=18)
        self.btn_neutral.pack(side=tk.LEFT, padx=15)

        # 好きボタン (score 100)
        self.btn_like = ttk.Button(self.eval_frame, text="👍 好き", command=lambda: self.on_eval(100), width=18, style="Accent.TButton")
        self.btn_like.pack(side=tk.LEFT, padx=15)
        
        # 保存ボタン
        self.btn_save_img = ttk.Button(self.eval_frame, text="💾 保存", command=self._save_image_local, width=12)
        self.btn_save_img.pack(side=tk.LEFT, padx=(20, 0))
        
        # 取得中のボタン無効化管理用リスト
        self.eval_buttons = [self.btn_dislike, self.btn_neutral, self.btn_like, self.btn_undo, self.btn_save_img]
        
        # オプション用フレーム (タグ表示ボタンなど)
        self.options_frame = ttk.Frame(self.control_frame)
        self.options_frame.pack(pady=(0, 10))
        
        # NMF Focus Mode
        lbl_focus = ttk.Label(self.options_frame, text="NMF 指定検索:")
        lbl_focus.pack(side=tk.LEFT, padx=(0, 2))
        self.focus_var = tk.StringVar(value="ランダム (自動)")
        self.cbo_focus = ttk.Combobox(self.options_frame, textvariable=self.focus_var, state="readonly", width=15)
        self.cbo_focus.pack(side=tk.LEFT, padx=(0, 15))
        
        # サイドバー切替チェックボックス (Tag Scores)
        self.show_sidebar_var = tk.BooleanVar(value=False)
        self.chk_sidebar = ttk.Checkbutton(self.options_frame, text="タグスコアを表示", variable=self.show_sidebar_var, command=self._toggle_sidebars)
        self.chk_sidebar.pack(side=tk.LEFT, padx=5)

        # サイドバー切替チェックボックス (Search Query)
        self.show_query_var = tk.BooleanVar(value=False)
        self.chk_query = ttk.Checkbutton(self.options_frame, text="検索クエリを表示", variable=self.show_query_var, command=self._toggle_sidebars)
        self.chk_query.pack(side=tk.LEFT, padx=5)

        # サイドバー切替チェックボックス (NMF Topics)
        self.show_nmf_var = tk.BooleanVar(value=False)
        self.chk_nmf = ttk.Checkbutton(self.options_frame, text="NMFグループを表示", variable=self.show_nmf_var, command=self._toggle_sidebars)
        self.chk_nmf.pack(side=tk.LEFT, padx=5)
        
        # サイドバー切替チェックボックス (Current Tags)
        self.show_curr_tags_var = tk.BooleanVar(value=False)
        self.chk_curr_tags = ttk.Checkbutton(self.options_frame, text="画像のタグを表示", variable=self.show_curr_tags_var, command=self._toggle_sidebars)
        self.chk_curr_tags.pack(side=tk.LEFT, padx=5)
        
        # 設定ボタン
        self.settings_button = ttk.Button(self.options_frame, text="⚙ 設定", command=self.open_settings_window)
        self.settings_button.pack(side=tk.LEFT, padx=5)
        
    def _toggle_sidebars(self):
        show_scores = self.show_sidebar_var.get()
        show_query = self.show_query_var.get()
        show_nmf = self.show_nmf_var.get()
        show_curr_tags = self.show_curr_tags_var.get()
        
        if show_scores or show_query or show_nmf or show_curr_tags:
            self.right_panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
            
            if show_scores:
                self.sidebar_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
                self._update_inline_tree()
            else:
                self.sidebar_frame.pack_forget()
                
            if show_query:
                self.query_sidebar_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
            else:
                self.query_sidebar_frame.pack_forget()

            if show_nmf:
                self.nmf_sidebar_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
            else:
                self.nmf_sidebar_frame.pack_forget()
                
            if show_curr_tags:
                self.current_tags_sidebar_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
            else:
                self.current_tags_sidebar_frame.pack_forget()
                
            # 表示するサイドバーの数に合わせて横幅を動的に広げる
            target_width = 800
            if show_scores: target_width += 300
            if show_query: target_width += 300
            if show_nmf: target_width += 320
            if show_curr_tags: target_width += 220
            
            # ディスプレイ解像度を超える場合は制限する(簡易対応)
            screen_width = self.winfo_screenwidth()
            target_width = min(target_width, screen_width - 50)
            
            self.geometry(f"{target_width}x800")
        else:
            self.right_panel.pack_forget()
            self.geometry("800x800")
            
    def _update_inline_tree(self):
        if not self.show_sidebar_var.get():
            return
        for item in self.inline_tree.get_children():
            self.inline_tree.delete(item)
        query = self.inline_search_var.get().lower()
        for tag, score in self.analyzer.last_tag_scores:
            if query in tag.lower():
                self.inline_tree.insert("", tk.END, values=(tag, f"{score:.3f}"))
                

    def _update_nmf_tree(self):
        for item in self.nmf_tree.get_children():
            self.nmf_tree.delete(item)
            
        topics = self.analyzer.last_nmf_topics
        if not topics:
            self.nmf_tree.insert("", tk.END, text="未分類", values=("データ不足 (< 5)", ""))
            return
            
        for i, topic_tags in enumerate(topics):
            parent = self.nmf_tree.insert("", tk.END, text=f"グループ {i+1}", open=True)
            for tag, weight in topic_tags:
                self.nmf_tree.insert(parent, tk.END, values=(tag, f"{weight:.3f}"))
                
        # 更新されたNMFグループをコンボボックス(Focus)に反映
        focus_options = ["ランダム (自動)"] + [f"グループ {i+1}" for i in range(len(topics))]
        self.cbo_focus.config(values=focus_options)
        if self.focus_var.get() not in focus_options:
            self.focus_var.set("ランダム (自動)")

    def _update_current_tags_tree(self):
        for item in self.current_tags_tree.get_children():
            self.current_tags_tree.delete(item)
            
        if self.current_post and hasattr(self.current_post, 'tags'):
            for tag in self.current_post.tags:
                self.current_tags_tree.insert("", tk.END, values=(tag,))
                
    def _quick_exclude_tag(self, event):
        selected = self.current_tags_tree.selection()
        if not selected: return
        item = self.current_tags_tree.item(selected[0])
        tag = item['values'][0]
        
        self.analyzer.search_exclude_tags.add(tag)
        self.analyzer._save_settings()
        messagebox.showinfo("クイックフィルター", f"'{tag}' を除外リストに追加しました。今後の検索から除外されます。")
        
    def _copy_nmf_tags(self):
        selected = self.nmf_tree.selection()
        if not selected:
            messagebox.showinfo("情報", "コピーするNMFグループを選択してください。")
            return
            
        item_id = selected[0]
        parent_id = self.nmf_tree.parent(item_id)
        target_group_id = parent_id if parent_id else item_id
        
        tags = []
        for child_id in self.nmf_tree.get_children(target_group_id):
            child_item = self.nmf_tree.item(child_id)
            tags.append(child_item['values'][0])
            
        if tags:
            tag_str = ", ".join(tags)
            self.clipboard_clear()
            self.clipboard_append(tag_str)
            messagebox.showinfo("コピー完了", "タグをクリップボードにコピーしました（プロンプト用として利用できます！）\n\n" + tag_str)

    def _undo(self, event=None):
        if not self.browsing_history:
            messagebox.showinfo("取り消し", "取り消す履歴がありません。")
            return
            
        if self.analyzer.undo_last():
            # Get previous state
            prev_post, prev_img, prev_query = self.browsing_history.pop()
            
            self.current_post = prev_post
            self.current_query = prev_query
            
            if prev_img:
                self._display_image(prev_img)
            
            # Re-update UI trees for the reverted state
            for item in self.query_tree.get_children():
                self.query_tree.delete(item)
            if self.current_query:
                for q in self.current_query:
                    self.query_tree.insert("", tk.END, values=(q,))
            else:
                self.query_tree.insert("", tk.END, values=("(ランダム)",))
                
            self._update_inline_tree()
            self._update_nmf_tree()
            self._update_current_tags_tree()

    def _save_image_local(self, event=None):
        if not getattr(self, '_raw_pil_image', None) or not self.current_post:
            return
            
        import os
        
        folder_name = "未分類"
        if self.analyzer.last_used_nmf_group is not None:
            folder_name = f"Group_{self.analyzer.last_used_nmf_group}"
            
        save_dir = os.path.join("saved_images", folder_name)
        os.makedirs(save_dir, exist_ok=True)
        
        filename = f"{self.current_post.id}.jpg"
        save_path = os.path.join(save_dir, filename)
        
        try:
            rgb_im = self._raw_pil_image.convert('RGB')
            rgb_im.save(save_path, quality=95)
            messagebox.showinfo("保存完了", f"画像を以下の場所に保存しました:\n{save_path}")
        except Exception as e:
            messagebox.showerror("エラー", f"画像の保存に失敗しました: {e}")
                
        
    def open_settings_window(self):
        if hasattr(self, 'settings_win') and self.settings_win.winfo_exists():
            self.settings_win.lift()
            return
            
        self.settings_win = tk.Toplevel(self)
        self.settings_win.title("分析設定")
        self.settings_win.geometry("550x500")
        
        # メインのフィルタリングトグル
        enable_var = tk.BooleanVar(value=self.analyzer.enable_filter)
        chk_enable = ttk.Checkbutton(self.settings_win, text="Enable Meta-Tag Filtering (ノイズタグの除外を有効化)", variable=enable_var)
        chk_enable.pack(pady=(20, 5), padx=20, anchor=tk.W)
        
        # プレフィックストグル
        prefixes_var = tk.BooleanVar(value=self.analyzer.filter_prefixes)
        chk_prefixes = ttk.Checkbutton(self.settings_win, text="Also exclude 'artist:*' and 'character:*' tags (作者・キャラ名を除外)", variable=prefixes_var)
        chk_prefixes.pack(pady=5, padx=40, anchor=tk.W)
        
        lbl = ttk.Label(self.settings_win, text="Analysis Ignored Tags (分析スコアから除外するノイズタグ - 空白区切り):")
        lbl.pack(pady=(15, 5), padx=20, anchor=tk.W)
        
        txt = tk.Text(self.settings_win, height=6, bg="#2b2b2b", fg="#ffffff", insertbackground="white")
        txt.pack(fill=tk.BOTH, expand=True, padx=20)
        txt.insert("1.0", " ".join(sorted(self.analyzer.custom_ignore_tags)))
        
        lbl_exclude = ttk.Label(self.settings_win, text="Search Exclusion Tags (画像取得時に絶対除外するタグ - 空白区切り):")
        lbl_exclude.pack(pady=(15, 5), padx=20, anchor=tk.W)
        
        txt_exclude = tk.Text(self.settings_win, height=4, bg="#2b2b2b", fg="#ffffff", insertbackground="white")
        txt_exclude.pack(fill=tk.BOTH, expand=True, padx=20)
        txt_exclude.insert("1.0", " ".join(sorted(self.analyzer.search_exclude_tags)))
        
        # NMF Max Topics
        nmf_frame = ttk.Frame(self.settings_win)
        nmf_frame.pack(fill=tk.X, padx=20, pady=(15, 5))
        ttk.Label(nmf_frame, text="分析する性癖グループの最大数:").pack(side=tk.LEFT)
        nmf_var = tk.StringVar(value=str(self.analyzer.max_nmf_topics))
        nmf_spin = ttk.Spinbox(nmf_frame, from_=2, to=20, increment=1, width=8, textvariable=nmf_var)
        nmf_spin.pack(side=tk.LEFT, padx=10)
        
        def save():
            self.analyzer.enable_filter = enable_var.get()
            self.analyzer.filter_prefixes = prefixes_var.get()
            
            raw = txt.get("1.0", tk.END).replace(',', ' ').split()
            self.analyzer.custom_ignore_tags = set(raw)

            raw_ex = txt_exclude.get("1.0", tk.END).replace(',', ' ').split()
            self.analyzer.search_exclude_tags = set(raw_ex)
            
            try:
                self.analyzer.max_nmf_topics = int(nmf_var.get())
            except ValueError:
                pass # Default to whatever it implicitly is if invalid

            self.analyzer._save_settings()
            
            # 再計算して表示を更新
            self.analyzer.get_top_tags(limit=10)
            self._update_inline_tree()
            self.settings_win.destroy()
            
        btn = ttk.Button(self.settings_win, text="設定を保存して再計算", command=save, style="Accent.TButton")
        btn.pack(pady=20)
        
    def set_eval_buttons_state(self, state):
        for btn in self.eval_buttons:
            btn.config(state=state)
            
    def load_next_image(self):
        # 画像URL取得待ちを明確にし、ボタンを無効化
        self.image_label.config(text="rule34から画像を取得中... (少々お待ちください)", image='')
        self.set_eval_buttons_state(tk.DISABLED)
        self.update()
        
        # ML予測とネットワーク通信は別スレッドで実行し、UIのフリーズを防ぐ
        threading.Thread(target=self._fetch_thread, daemon=True).start()

    def _fetch_thread(self):
        focus_val = self.focus_var.get()
        target_group_idx = None
        if focus_val != "ランダム (自動)" and focus_val.startswith("グループ"):
            try:
                target_group_idx = int(focus_val.replace("グループ", "").strip()) - 1
            except ValueError:
                pass
                
        top_tags = self.analyzer.get_top_tags(limit=10, target_group_idx=target_group_idx)
        
        if not self.target_post:
            query = top_tags if (top_tags and random.random() > 0.3) else []
            if query is None:
                query = []

            # 検索時に絶対除外するタグを付与
            for ex_tag in self.analyzer.search_exclude_tags:
                if ex_tag:
                    query.append(f"-{ex_tag}")

            if len(query) == 0:
                query = None
                
            self.current_query = query
            
            post = self.fetcher.get_random_post(query)
            if not post:
                self.retry_count += 1
                wait_time = min(2000 * (2 ** (self.retry_count - 1)), 30000)
                # TkinterへのUI更新指令はメインスレッドで行う
                self.after(0, self._on_fetch_error, f"画像の取得に失敗しました。あと {wait_time/1000:.1f} 秒で再試行します...", wait_time)
                return
            
            self.target_post = post
            self.retry_count = 0
            
        post = self.target_post
        img_url = getattr(post, 'image', getattr(post, 'file_url', None))
        
        if not img_url or img_url.endswith(('.mp4', '.webm')):
            self.target_post = None
            self.after(0, self._on_fetch_error, "動画・アニメーションをスキップします...", 500)
            return
            
        img = self.fetcher.download_image(img_url)
        if not img:
            err_str = getattr(self.fetcher, 'last_download_error', "")
            if "429" in err_str or "Too Many Requests" in err_str:
                self.retry_count += 1
                wait_time = min(2000 * (2 ** (self.retry_count - 1)), 30000)
                self.after(0, self._on_fetch_error, f"画像ダウンロード制限に到達しました。あと {wait_time/1000:.1f} 秒で再試行します...", wait_time)
            else:
                self.target_post = None
                self.after(0, self._on_fetch_error, "画像のダウンロードに失敗しました (404等)。スキップします...", 1000)
            return
            
        # 成功時はメインスレッドに結果を渡す
        self.after(0, self._on_fetch_success, post, img)
        
    def _on_fetch_error(self, message, wait_time):
        self.image_label.config(text=message)
        self.after(wait_time, self.load_next_image)

    def _on_fetch_success(self, post, img):
        self.target_post = None
        self.retry_count = 0
        self.current_post = post
        
        self._display_image(img)
        self.set_eval_buttons_state(tk.NORMAL)
        
        # 検索クエリの更新表示 (Sidebar Treeview)
        for item in self.query_tree.get_children():
            self.query_tree.delete(item)
            
        if self.current_query:
            for q in self.current_query:
                self.query_tree.insert("", tk.END, values=(q,))
        else:
            self.query_tree.insert("", tk.END, values=("(ランダム)",))
                
        self._update_inline_tree()
        self._update_nmf_tree()
        self._update_current_tags_tree()
        
    def _display_image(self, img):
        """アスペクト比を維持して画像をリサイズし表示します。"""
        self._raw_pil_image = img # 保存用・Undo用にオリジナルを保持
        
        label_width = self.image_label.winfo_width()
        label_height = self.image_label.winfo_height()
        
        if label_width <= 1 or label_height <= 1:
            # まだ描画されていない場合はデフォルトサイズを設定
            label_width, label_height = 800, 600
            
        img_ratio = img.width / img.height
        label_ratio = label_width / label_height
        
        if img_ratio > label_ratio:
            new_width = label_width
            new_height = int(label_width / img_ratio)
        else:
            new_height = label_height
            new_width = int(label_height * img_ratio)
            
        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
        self.current_image = ImageTk.PhotoImage(img) # 参照を保持
        
        self.image_label.config(image=self.current_image, text="")
        
    def on_eval(self, score):
        if not self.current_post:
            return
            
        # Record history for Undo mechanism
        if len(self.browsing_history) >= 50:
            self.browsing_history.pop(0)
        self.browsing_history.append((self.current_post, getattr(self, '_raw_pil_image', None), self.current_query))
            
        # rule34Pyのpostからタグリストを取得
        tags = getattr(self.current_post, 'tags', [])
        
        self.analyzer.add_feedback(score, tags)
        
        # 次の画像をロード
        self.load_next_image()

if __name__ == "__main__":
    app = App()
    app.mainloop()
