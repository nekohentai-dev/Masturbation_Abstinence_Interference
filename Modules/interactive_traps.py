import tkinter as tk
import random
import ctypes
import webbrowser
import threading
try:
    import keyboard
except ImportError:
    keyboard = None

class InteractiveTraps:
    """インタラクティブ・システム干渉アプローチのトラップ管理クラス"""
    
    def __init__(self, asset_manager):
        self.asset_manager = asset_manager
        self.is_hooking = False

    def show_do_not_press_widget(self, root, fetishes):
        """絶対に押すなウィジェット (マウスを近づけると震える・逃げる)"""
        win = tk.Toplevel(root)
        win.attributes('-topmost', True)
        
        sw = win.winfo_screenwidth()
        sh = win.winfo_screenheight()
        
        # 初期位置
        cx = random.randint(100, sw - 300)
        cy = random.randint(100, sh - 200)
        win.geometry(f"250x120+{cx}+{cy}")
        win.title("システムからの誘惑")
        win.configure(bg="black")
        
        f_word = random.choice(fetishes) if fetishes else "最高の動画"
        
        tk.Label(win, text="禁欲中ですよね？\n押したら取り返しがつきませんよ。", bg="black", fg="white", font=("", 9)).pack(pady=5)
        
        btn = tk.Button(win, text=f"絶対押すな\n（{f_word}の極上画像）", bg="red", fg="white", font=("", 12, "bold"))
        btn.pack(expand=True, fill=tk.BOTH, padx=10, pady=10)
        
        def on_hover(event):
            # ウィジェットが震えるか、ランダムな位置に少しジャンプする
            current_x = win.winfo_x()
            current_y = win.winfo_y()
            offset_x = random.randint(-50, 50)
            offset_y = random.randint(-50, 50)
            new_x = max(0, min(sw - 250, current_x + offset_x))
            new_y = max(0, min(sh - 120, current_y + offset_y))
            win.geometry(f"250x120+{new_x}+{new_y}")
            
        btn.bind("<Enter>", on_hover)
        
        def on_press():
            # 押してしまった場合のペナルティ（別トラップを連鎖させる等）
            import tkinter.messagebox as messagebox
            messagebox.showwarning("警告", f"押してしまいましたか…\nあなたが求めた「{f_word}」の画像を表示するフェイズに移行します（フェイク）")
            win.destroy()
            
        btn.config(command=on_press)

    def start_ng_word_monitoring(self):
        """NGワード（「動画」「検索」など）のタイピングを監視し、ブラウザ誤作動などを誘発する"""
        if keyboard is None:
            print("keyboard モジュールがインストールされていないため、NGワード監視をスキップします。")
            return
            
        if self.is_hooking:
            return
            
        self.is_hooking = True
        
        # 簡易的実装: 特定の文字列が入力されたらコールバックを実行
        # ※ IMEを経由する日本語入力の場合、一文字ずつの検知が難しい場合があるため部分的な英字や直接のHotWordのみ登録
        try:
            # 例："porn", "xvideos", またはローマ字の "douga"
            def on_trigger_browser():
                import Modules.visual_traps as vt
                vt_instance = vt.VisualTraps(self.asset_manager)
                vt_instance.browser_hijack([])
            
            keyboard.add_word_listener("douga", on_trigger_browser, triggers=['enter', 'space'])
            keyboard.add_word_listener("porn", on_trigger_browser, triggers=['enter', 'space'])
            print("NGワード監視を開始しました。(ローマ字: douga, porn 等)")
        except Exception as e:
            print(f"NGワード監視の設定に失敗しました: {e}")
            
    def stop_ng_word_monitoring(self):
        """NGワードの監視を停止"""
        if keyboard and self.is_hooking:
            try:
                keyboard.unhook_all()
                self.is_hooking = False
            except Exception:
                pass
