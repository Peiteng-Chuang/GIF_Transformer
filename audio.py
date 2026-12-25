"""不依賴 VLC 的音訊播放。

- Windows：用系統內建的 winmm.dll（MCI），透過 ctypes 呼叫，不需安裝任何套件
- macOS：系統內建的 afplay
- Linux：ffplay / mpg123 / paplay（擇一已安裝者）
"""
import os
import sys
import shutil
import subprocess


def play_music(file_path, stop_event, poll=0.2):
    """播放音樂直到播完或 stop_event 被 set；結束時一定會 set stop_event。"""
    try:
        if os.name == 'nt':
            _play_windows(os.path.abspath(file_path), stop_event, poll)
        else:
            _play_subprocess(os.path.abspath(file_path), stop_event, poll)
    except Exception as e:
        print(f"\n無法播放音樂：{e}", file=sys.stderr)
    finally:
        stop_event.set()


def _play_windows(path, stop_event, poll):
    import ctypes
    winmm = ctypes.WinDLL('winmm')
    buf = ctypes.create_unicode_buffer(256)

    def mci(cmd):
        err = winmm.mciSendStringW(cmd, buf, len(buf), None)
        if err:
            msg = ctypes.create_unicode_buffer(256)
            winmm.mciGetErrorStringW(err, msg, len(msg))
            raise RuntimeError(f"MCI 錯誤（{cmd}）：{msg.value}")
        return buf.value

    alias = f"gta_music_{id(stop_event)}"
    mci(f'open "{path}" type mpegvideo alias {alias}')
    try:
        mci(f'play {alias}')
        while not stop_event.is_set():
            if mci(f'status {alias} mode') != 'playing':
                break
            stop_event.wait(poll)
    finally:
        winmm.mciSendStringW(f'close {alias}', None, 0, None)


def _play_subprocess(path, stop_event, poll):
    candidates = [
        ['afplay', path],
        ['ffplay', '-nodisp', '-autoexit', '-loglevel', 'quiet', path],
        ['mpg123', '-q', path],
        ['paplay', path],
    ]
    cmd = next((c for c in candidates if shutil.which(c[0])), None)
    if cmd is None:
        raise RuntimeError("找不到可用的播放程式（afplay / ffplay / mpg123 / paplay）")
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        while not stop_event.is_set() and proc.poll() is None:
            stop_event.wait(poll)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
