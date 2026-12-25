import os
import time
import threading

# 設置 VLC 的安裝路徑，這裡應該是包含所有 VLC DLL 文件的目錄
# 必須在 import vlc 之前加入，python-vlc 在 import 時就會載入 libvlc
vlc_path = 'C:/Program Files/VideoLAN/VLC'
file_path = './mp3/rick_roll.mp3'
os.add_dll_directory(vlc_path)

import vlc
import pkl_GTA


def play_music(file_path, stop_event):
    """播放音樂；播完（或出錯）時 set stop_event 通知動畫停止，
    反過來 stop_event 被 set（例如 Ctrl+C）時也會停止音樂。"""
    instance = vlc.Instance()
    player = instance.media_player_new()
    player.set_media(instance.media_new(file_path))
    player.play()
    try:
        while not stop_event.is_set():
            if player.get_state() in (vlc.State.Ended, vlc.State.Error, vlc.State.Stopped):
                break
            stop_event.wait(0.2)
    finally:
        player.stop()
        player.release()
        instance.release()
        stop_event.set()


if __name__=="__main__":
    g = pkl_GTA.GTA()
    g.prepare()     # GIF 沒變就直接讀快取，否則重新轉換
    for i in range(3,0,-1):
        g.clear_screen()
        print(f"即將開始撥放影片...{i}\n請確保有足夠空間顯示動畫")
        time.sleep(1)

    stop_event = threading.Event()
    play_thread = threading.Thread(target=play_music, args=(file_path, stop_event), daemon=True)
    play_thread.start()
    try:
        time.sleep(0.5)
        g.dancing(stop_event)   # 音樂播完就會自動結束
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        play_thread.join()
    print("Playback stopped.")
