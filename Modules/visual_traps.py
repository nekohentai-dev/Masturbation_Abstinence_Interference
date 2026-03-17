import tkinter as tk
import ctypes
import webbrowser
import random
import os
from PIL import Image, ImageTk

class SubliminalWindow(tk.Toplevel):
    """一瞬だけ画像とテキストを表示するサブリミナルウィンドウ"""
    def __init__(self, master, asset_manager, *args, **kwargs):
        super().__init__(master, *args, **kwargs)
        self.overrideredirect(True)
        self.attributes('-topmost', True)
        self.attributes('-alpha', 0.8)
        self.geometry(f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")
        self.configure(bg="black")
        
        # アセットから画像をランダム取得
        img_path = asset_manager.get_random_image_path()
        if img_path and os.path.exists(img_path):
            try:
                pil_img = Image.open(img_path)
                pil_img = pil_img.resize((self.winfo_screenwidth(), self.winfo_screenheight()), Image.LANCZOS)
                self.photo = ImageTk.PhotoImage(pil_img)
                self.img_label = tk.Label(self, image=self.photo, bg="black")
                self.img_label.pack(expand=True, fill="both")
            except Exception as e:
                self.show_text_fallback()
        else:
            self.show_text_fallback()
            
        # 50~100ミリ秒で即座に消える
        duration = random.randint(50, 100)
        self.after(duration, self.destroy)
        
    def show_text_fallback(self):
        """画像がない場合のフォールバック"""
        self.label = tk.Label(self, text="⚠️ 誘惑 ⚠️", font=("Helvetica", 64, "bold"), bg="black", fg="red")
        self.label.pack(expand=True, fill="both")

class VisualTraps:
    """視覚的アプローチのトラップ管理クラス"""
    def __init__(self, asset_manager):
        self.asset_manager = asset_manager

    def trigger_subliminal(self, root):
        """サブリミナルフラッシュをトリガーする"""
        SubliminalWindow(root, self.asset_manager)
        
    def blend_wallpaper(self, severity_percent):
        """
        壁紙の変更（エスカレートルーレット）。
        ここではプレースホルダーとして、ランダムな画像をWindowsの壁紙に直接設定するロジックを実装。
        severity_percent に応じて過激度を増す（実装では確率などに使用可能）
        """
        img_path = self.asset_manager.get_random_image_path()
        if img_path and os.path.exists(img_path):
            try:
                # Windows SPI_SETDESKWALLPAPER (20)
                SPI_SETDESKWALLPAPER = 20
                ctypes.windll.user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, os.path.abspath(img_path), 3)
                print(f"壁紙を変更しました: {img_path}")
            except Exception as e:
                print(f"壁紙の変更に失敗しました: {e}")

    def browser_hijack(self, keywords):
        """特定のキーワードに関連するサイトをブラウザで開く"""
        urls = [
            "https://www.youtube.com/results?search_query=ASMR",
            "https://www.google.com/search?q=えちえち&tbm=isch",
            # デフォルトとして検索結果を開く
        ]
        if self.asset_manager.download_urls:
             urls.extend(self.asset_manager.download_urls)
             
        target_url = random.choice(urls)
        webbrowser.open_new_tab(target_url)
        print(f"ブラウザ誤作動シミュレーター: {target_url} を開きました。")
