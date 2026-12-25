import time
import threading

import pkl_GTA
from audio import play_music

file_path = './mp3/rick_roll.mp3'


if __name__=="__main__":
    g = pkl_GTA.GTA()
    g.prepare()     # GIF 沒變就直接讀快取，否則重新轉換
    for i in range(3,0,-1):
        g.clear_screen()
        print(f"即將開始撥放影片...{i}\n請確保有足夠空間顯示動畫")
        time.sleep(1)

    # 音樂播完會 set stop_event 讓動畫停止；Ctrl+C 時反過來停止音樂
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
