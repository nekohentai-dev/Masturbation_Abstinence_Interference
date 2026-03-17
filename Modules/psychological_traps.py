import random
from win11toast import toast

class PsychologicalTraps:
    """心理戦・情報操作アプローチのトラップ管理クラス"""
    
    def __init__(self):
        self.health_messages = [
            "【健康アラート】最新の研究：過度なオナ禁は男性ホルモン受容体を低下させる危険性があります。",
            "【医学情報】適度な射精（週に2〜3回）は、前立腺ガンのリスクを劇的に下げることが証明されました。",
            "【ストレス警告】コルチゾール値が急上昇している可能性があります。リラックスを心がけてください。"
        ]
        
    def show_fake_health_info(self):
        """もっともらしいフェイク健康情報をWindowsトーストで流す"""
        try:
            msg = random.choice(self.health_messages)
            toast("Windows ヘルスケア", msg, duration="short", icon="C:/Windows/System32/SecurityHealthSystray.exe")
            print("フェイク健康情報をトースト通知しました。")
        except Exception as e:
            print(f"トースト通知に失敗しました: {e}")

    def show_fake_dm(self, fetish_word):
        """架空のDM通知（Discord風などを装う）"""
        try:
            users = ["えちえちボット", "匿名ユーザー", "魅惑のお姉さん"]
            user = random.choice(users)
            msg = f"この動画、もう見た…？ 君の好きな「{fetish_word}」の総集編らしいよ…！"
            
            # icon="https://.." 等でWebアイコンも指定可能（今回はデフォルト）
            toast(f"Discord - {user} からのメッセージ", msg, duration="short")
            print(f"フェイクDM通知({fetish_word})をトースト通知しました。")
        except Exception as e:
             print(f"フェイクDMトースト通知に失敗しました: {e}")

    def show_comrade_dropout(self):
        """連帯責任感・緊張感を破壊する通知"""
        try:
            comrades = ["たかし", "匿名さん", "ユーザー8932", "ライバルA"]
            target = random.choice(comrades)
            msg = f"悲報：{target} さんが誘惑に負け、タイマーをリセットしました。「もう限界だった」とのことです。"
            
            toast("禁欲サポートシステム通信", msg, duration="short")
            print("仲間脱落の通知をトーストで送信しました。")
        except Exception as e:
             print(f"仲間脱落トースト通知に失敗しました: {e}")
