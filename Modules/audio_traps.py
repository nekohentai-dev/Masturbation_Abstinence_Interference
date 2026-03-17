import os
import random
import pygame
import winsound
import threading
import time

class AudioTraps:
    """聴覚的アプローチのトラップ管理クラス"""
    def __init__(self, asset_manager):
        self.asset_manager = asset_manager
        
        # pygame mixerの初期化
        try:
            pygame.mixer.init()
            self.mixer_initialized = True
        except Exception as e:
            print(f"pygame.mixerの初期化に失敗しました: {e}")
            self.mixer_initialized = False

    def trigger_ghost_whisper(self):
        """極小音量での環境音・幻聴の再生"""
        if not self.mixer_initialized:
            return
            
        audio_path = self.asset_manager.get_random_audio_path()
        if audio_path and os.path.exists(audio_path):
            try:
                sound = pygame.mixer.Sound(audio_path)
                # 0.01〜0.05の非常に小さな音量に設定して「空耳感」を出す
                sound.set_volume(random.uniform(0.01, 0.05))
                sound.play()
                print(f"ゴースト・ウィスパー再生: {audio_path}")
            except Exception as e:
                print(f"音声再生エラー: {e}")

    def trigger_fake_notification_sound(self):
        """Windowsのシステム音のすり替え（のシミュレーション）"""
        # アセットがあればそれをダミー通知音として再生、なければシステムビープ音
        if not self.mixer_initialized:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            return

        audio_path = self.asset_manager.get_random_audio_path()
        if audio_path and os.path.exists(audio_path):
            try:
                sound = pygame.mixer.Sound(audio_path)
                # 今回は少し大きめの音量で再生して勘違いさせる
                sound.set_volume(0.3)
                sound.play()
                print(f"フェイク通知音再生: {audio_path}")
            except Exception:
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        else:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
