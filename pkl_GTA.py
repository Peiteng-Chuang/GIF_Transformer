import os, sys, time, pickle
import cv2
import numpy as np
from PIL import Image, ImageSequence


class GTA(object):

    def __init__(self,
                 gif_path='./gif_to_transform/target.gif',          #GIF檔案的路徑，我將目標設為target.gif
                 save_path='./gif_frame/',                          #GIF切片後的圖片存放路徑（僅 save_frames 除錯用）
                 file_name = './frame_pkl/thebigpkl.pkl',           #ASCII 幀快取的 pkl 文件路徑
                 WIDTH = 120,                                       #設定輸出圖像寬度
                 HEIGHT = 37,                                       #設定輸出圖像高度
                 ascii_char = "$$$$@@@@####****              ",     # rickroll專用
                 frame_delay = 0.040                                #每幀間隔秒數
                 ):
        self.gif_path = gif_path
        self.save_path = save_path
        self.gif = Image.open(gif_path)
        self.frame_count = getattr(self.gif, 'n_frames', 1)

        self.file_name = file_name
        self.WIDTH = WIDTH # 寬
        self.HEIGHT = HEIGHT # 高
        #self.ascii_char ="   ._\"^\:=,;><~+=?][1  "        # 無牙龍專用
        self.ascii_char = ascii_char
        self.frame_delay = frame_delay
        self._lut = np.array(list(ascii_char))   # 灰階索引 -> 字元 查表
        self.frames = None                       # 每一幀是一整個已經接好的字串


    def clear_screen(self):
        sys.stdout.write("\033[H\033[J")# 使用 ANSI 轉義序列來清除螢幕
        sys.stdout.flush()


    def _cache_key(self):
        # GIF 內容或轉換參數有變動時，快取就會失效
        st = os.stat(self.gif_path)
        return (os.path.abspath(self.gif_path), st.st_mtime_ns, st.st_size,
                self.WIDTH, self.HEIGHT, self.ascii_char)


    def _frame_to_ascii(self, gray):
        small = cv2.resize(gray, (self.WIDTH, self.HEIGHT)) # 將灰階圖縮小成指定大小
        # 等同 int(gray_value / (256 / len))，但一次算完整張圖
        idx = (small.astype(np.int32) * len(self._lut)) >> 8
        chars = self._lut[idx]
        return ''.join(''.join(row) + '\n' for row in chars)


    def transform_imgtotxt(self):       #直接在記憶體中把 GIF 每一幀轉成 ASCII，並存成 pkl 快取
        print(f"transform {self.frame_count} frames into pkl...")
        frames = [self._frame_to_ascii(np.asarray(frame.convert('L')))
                  for frame in ImageSequence.Iterator(self.gif)]

        os.makedirs(os.path.dirname(self.file_name) or '.', exist_ok=True)
        with open(self.file_name, 'wb') as file:
            pickle.dump({'key': self._cache_key(), 'frames': frames}, file,
                        protocol=pickle.HIGHEST_PROTOCOL)
        self.frames = frames
        return frames


    def load_frames(self):              #快取有效就直接讀取，回傳是否成功
        try:
            with open(self.file_name, 'rb') as file:
                data = pickle.load(file)
        except Exception:
            return False
        if isinstance(data, dict) and data.get('key') == self._cache_key():
            self.frames = data['frames']
            return True
        return False


    def prepare(self):
        if self.load_frames():
            print(f"使用快取 {self.file_name}（{len(self.frames)} 幀）")
        else:
            self.transform_imgtotxt()


    def dancing(self, stop_event=None):
        """播放 ASCII 動畫；有給 stop_event 時，event 被 set 就停止，否則無限循環。"""
        if self.frames is None:
            self.prepare()
        out = sys.stdout
        out.write("\033[2J\033[?25l")       # 清畫面並隱藏游標
        next_t = time.perf_counter()
        try:
            while True:
                for frame in self.frames:
                    if stop_event is not None and stop_event.is_set():
                        return
                    out.write("\033[H" + frame)   # 游標移回左上角，整幀一次寫出
                    out.flush()
                    # 依絕對時間排程，扣掉輸出花的時間，幀率才會穩定
                    next_t += self.frame_delay
                    delay = next_t - time.perf_counter()
                    if delay > 0:
                        if stop_event is not None:
                            stop_event.wait(delay)
                        else:
                            time.sleep(delay)
                    else:
                        next_t = time.perf_counter()
        finally:
            out.write("\033[?25h")          # 恢復游標
            out.flush()


    def clear_save_path(self):
        if os.path.exists(self.save_path):
            for f in os.listdir(self.save_path):
                os.remove(os.path.join(self.save_path, f))
        else:
            os.makedirs(self.save_path)

    def save_frames(self):              #除錯用：把 GIF 每一幀存成 PNG（播放流程已不需要）
        self.clear_save_path()
        for i, frame in enumerate(ImageSequence.Iterator(self.gif)):
            frame.save(os.path.join(self.save_path, f'frame_{i}.png'))
        print(f"Saved {self.frame_count} frames.")


if __name__=="__main__":
    g=GTA()
    g.prepare()     # 轉換或讀取快取
    g.dancing()     # 顯示動畫（Ctrl+C 結束）
