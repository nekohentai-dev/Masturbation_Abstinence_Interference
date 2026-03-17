import os
import random
import re
from io import BytesIO
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

import requests
import rule34Py
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("api_key") or os.getenv("API_KEY")
USER_ID = os.getenv("user_id") or os.getenv("USER_ID")

class Rule34Fetcher:
    def __init__(self):
        if not API_KEY or not USER_ID:
            raise ValueError(".envファイルにapi_keyとuser_idを設定してください。")
            
        self.r34 = rule34Py.rule34Py()
        self.r34.api_key = API_KEY
        self.r34.user_id = USER_ID
        self.pending_post_id = None
        self.last_download_error = ""
        self.post_queue = []
        self.current_query = None
    
    def get_random_post(self, tags_query=None):
        """
        指定されたタグクエリに基づいてランダムなポストを取得します。
        一定数（最大20件など）を一度に取得してキューに保持することでAPIの429制限を回避します。
        """
        try:
            if self.pending_post_id:
                post = self.r34.get_post(self.pending_post_id)
                self.pending_post_id = None
                return post
                
            # クエリが変わった、またはキューが空になった場合は新しくAPIを叩く
            if self.current_query != tags_query or not self.post_queue:
                self.current_query = tags_query
                self.post_queue = []
                
                if tags_query and len(tags_query) > 0:
                    page = random.randint(0, 5) # 検索結果の中から適当なページ
                    res = self.r34.search(tags_query, page_id=page, limit=100)
                    if not res:
                        # ヒットしなければランダムから20件取るが、除外タグ(マイナスから始まるもの)は維持する
                        fallback_tags = [t for t in tags_query if t.startswith('-')]
                        fallback_tags = fallback_tags if fallback_tags else [""]
                        res = self.r34.search(fallback_tags, page_id=random.randint(0, 5000), limit=20)
                        if not res:
                            # ページが深すぎてヒットしなかった場合は浅いページで再取得
                            res = self.r34.search(fallback_tags, page_id=random.randint(0, 100), limit=20)
                            if not res:
                                return None
                else:
                    # クエリがない場合は全体から20件取得
                    res = self.r34.search([""], page_id=random.randint(0, 5000), limit=20)
                    if not res:
                        res = self.r34.search([""], page_id=random.randint(0, 100), limit=20)
                        if not res:
                            return None
                        
                # 取得したリストをシャッフルして最大20件をキューに追加
                random.shuffle(res)
                self.post_queue = res[:20]
                
            # キューから1件取り出して返す
            if self.post_queue:
                return self.post_queue.pop(0)
            else:
                return None
                
        except Exception as e:
            err_str = str(e)
            
            if "Expecting value" in err_str or "JSONDecodeError" in err_str:
                print(f"Post fetch error (Cloudflare/HTML response): {err_str}")
                return None
                
            print(f"Post fetch error: {err_str}")
            if "429" in err_str or "Too Many Requests" in err_str:
                m = re.search(r'id=(\d+)', err_str)
                if m:
                    self.pending_post_id = int(m.group(1))
            return None

    def download_image(self, url):
        """URLから画像をダウンロードしてPillow Imageオブジェクトを返します。"""
        self.last_download_error = ""
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            img = Image.open(BytesIO(response.content))
            return img
        except Exception as e:
            self.last_download_error = str(e)
            print(f"Image download error: {e}")
            return None
