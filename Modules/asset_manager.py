import os
import random
import glob
import requests
import json
import threading

class AssetManager:
    """セクシーな画像や環境音などのアセットを管理するクラス"""
    
    def __init__(self, settings_path="asset_settings.json"):
        self.settings_path = settings_path
        self.image_dirs = []
        self.audio_dirs = []
        self.download_urls = []
        
        self.images = []
        self.audios = []
        
        self.load_settings()
        self.collect_assets()
        
    def load_settings(self):
        """設定ファイルから指定されたディレクトリやURLを読み込む"""
        if os.path.exists(self.settings_path):
            with open(self.settings_path, "r", encoding="utf-8") as f:
                settings = json.load(f)
                self.image_dirs = settings.get("image_dirs", ["./assets/images"])
                self.audio_dirs = settings.get("audio_dirs", ["./assets/audio"])
                self.download_urls = settings.get("download_urls", [
                    # ダミー用（例としてプレースホルダー画像）
                    "https://picsum.photos/800/600"
                ])
        else:
            # デフォルト設定を作成
            self.image_dirs = ["./assets/images"]
            self.audio_dirs = ["./assets/audio"]
            self.download_urls = [
                "https://picsum.photos/800/600"
            ]
            
            # デフォルトディレクトリを作成
            try:
                os.makedirs("./assets/images", exist_ok=True)
                os.makedirs("./assets/audio", exist_ok=True)
            except Exception:
                pass
                
            with open(self.settings_path, "w", encoding="utf-8") as f:
                json.dump({
                    "image_dirs": self.image_dirs,
                    "audio_dirs": self.audio_dirs,
                    "download_urls": self.download_urls
                }, f, indent=4, ensure_ascii=False)
                
    def collect_assets(self):
        """ローカルディレクトリからのファイル収集と、足りない場合のダウンロード"""
        self.images = []
        for d in self.image_dirs:
            if os.path.isdir(d):
                for ext in ["*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif"]:
                    self.images.extend(glob.glob(os.path.join(d, ext)))
                
        self.audios = []
        for d in self.audio_dirs:
            if os.path.isdir(d):
                for ext in ["*.wav", "*.mp3", "*.ogg"]:
                    self.audios.extend(glob.glob(os.path.join(d, ext)))
                
        # 画像が全くない場合は、バックグラウンドでダミーURLからダウンロードしておく
        if not self.images and self.download_urls:
            threading.Thread(target=self._download_dummy_images, daemon=True).start()
            
    def _download_dummy_images(self):
        """画像がない場合のフォールバックとして外部APIから一時取得する"""
        try:
            target_dir = self.image_dirs[0] if self.image_dirs else "./assets/images"
            os.makedirs(target_dir, exist_ok=True)
            for i, url in enumerate(self.download_urls):
                resp = requests.get(url, timeout=5)
                if resp.status_code == 200:
                    ext = "jpg"
                    if "image/png" in resp.headers.get("Content-Type", ""):
                        ext = "png"
                    filename = os.path.join(target_dir, f"dummy_{i}.{ext}")
                    with open(filename, "wb") as f:
                        f.write(resp.content)
                    self.images.append(filename)
        except Exception as e:
            print(f"ダミー画像のダウンロードに失敗しました: {e}")

    def get_random_image_path(self):
        """ランダムな画像のパスを取得"""
        if self.images:
            return random.choice(self.images)
        return None
        
    def get_random_audio_path(self):
        """ランダムな音声のパスを取得"""
        if self.audios:
            return random.choice(self.audios)
        return None
