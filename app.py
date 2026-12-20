"""
Nhận diện hành vi nguy hiểm trong video / camera trực tiếp bằng Gemini (vision) - PHIÊN BẢN NÂNG CẤP.

Điểm mới so với bản cũ:
  1. Lọc chuyển động (OpenCV): bỏ qua đoạn cảnh tĩnh -> tiết kiệm tiền và thời gian gọi API.
  2. Phân tích nhiều đoạn video song song (ThreadPoolExecutor) -> nhanh hơn 2-4 lần.
  3. AI trả thêm "độ tin cậy" (0-100); ngưỡng cảnh báo và độ tin cậy tối thiểu chỉnh được.
  4. Giảm báo động giả: prompt phân biệt đánh nhau thật / thể thao / đùa giỡn, đọc JSON có thử lại.
  5. Lưu đúng khung hình gần thời điểm nguy hiểm nhất (không chỉ khung giữa đoạn).
  6. Hỏi đáp AI nhớ ngữ cảnh các câu hỏi trước.
  7. Xuất CSV + JSON; thống kê thêm mức nguy hiểm cao nhất, lọc chỉ hành vi nguy hiểm.
  8. Ảnh cảnh báo có KHUNG ĐÁNH DẤU vùng nguy hiểm, tự lưu ra thư mục.
  9. Dùng Gemini (có gói miễn phí) làm nhà cung cấp AI.

Chạy:  streamlit run app.py
"""

import base64
import json
import os
import re
import tempfile
import threading
import time
import unicodedata
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

import cv2
import numpy as np
import pandas as pd
import requests
import streamlit as st

# ==========================================================================
# 1. CẤU HÌNH CHUNG
# ==========================================================================
CATEGORIES = ["Nguy hiểm", "Thể thao", "Làm việc", "Sinh hoạt", "Khác"]  # nhóm hành vi
DANGER_LEVELS = ["Không", "Thấp", "Trung bình", "Cao"]  # thứ tự tăng dần (dùng để so sánh)
# Gemini: ưu tiên các mô hình ổn định trên gói miễn phí lên đầu; có thể gõ tên mô hình tùy chỉnh ở thanh bên.
GEMINI_MODELS = [
    "gemini-3.1-flash-lite",
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.5-flash",
    "gemini-3.8-flash",
]

MAX_KEY_FRAMES = 30  # số khung hình cảnh báo tối đa giữ trong bộ nhớ
DARK_MEAN = 8.0  # khung có độ sáng trung bình thấp hơn mức này coi như màn hình đen -> không gửi AI
HEARTBEAT = 4  # dù cảnh tĩnh, cứ 4 đoạn liên tiếp bị bỏ qua thì vẫn phân tích 1 lần (tránh bỏ sót)

DANGER_TYPES = [
    "Không", "Bạo lực / đánh nhau", "Vũ khí", "Cháy nổ / khói", "Té ngã / bất tỉnh", "Cấp cứu y tế",
    "Tai nạn giao thông", "Đột nhập / trộm cắp", "Đe dọa / quấy rối", "Tự làm hại",
    "Trẻ em / người yếu thế gặp nguy", "Đám đông hoảng loạn", "Điện / hóa chất / máy móc",
    "An toàn lao động", "Đuối nước", "Vật khả nghi / bỏ quên", "Phá hoại tài sản", "Khác",
]
EMOTIONS = ["Bình thường", "Vui vẻ", "Giận dữ", "Sợ hãi", "Buồn bã", "Ngạc nhiên", "Ghê tởm",
            "Đau đớn", "Căng thẳng", "Không rõ"]
EMO_ICON = {"Bình thường": "😐", "Vui vẻ": "😄", "Giận dữ": "😠", "Sợ hãi": "😨", "Buồn bã": "😢",
            "Ngạc nhiên": "😮", "Ghê tởm": "🤢", "Đau đớn": "😣", "Căng thẳng": "😬", "Không rõ": "❔"}
EMO_ASCII = {"Bình thường": "NEUTRAL", "Vui vẻ": "HAPPY", "Giận dữ": "ANGRY", "Sợ hãi": "FEAR", "Buồn bã": "SAD",
             "Ngạc nhiên": "SURPRISE", "Ghê tởm": "DISGUST", "Đau đớn": "PAIN", "Căng thẳng": "TENSE", "Không rõ": "?"}
NEG_EMOTIONS = {"Giận dữ", "Sợ hãi", "Đau đớn"}  # biểu cảm mạnh loại này đi kèm hành vi nguy hiểm -> nâng mức


def build_analyze_system(emotion: bool = True) -> str:
    """Prompt phân tích; bật `emotion` thì thêm phần nhận diện biểu cảm khuôn mặt."""
    emo_schema = f''',
  "bieu_cam": [
    {{
      "doi_tuong": "chỉ mô tả theo TRANG PHỤC + VỊ TRÍ (vd: 'người áo sơ mi xanh bên trái', 'người vest đen đeo kính ở giữa') - KHÔNG đoán giới tính, tuổi hay danh tính",
      "khung_so": số thứ tự khung hình thấy rõ mặt nhất,
      "thoi_diem_giay": số giây,
      "cam_xuc": một trong {EMOTIONS},
      "cuong_do": số nguyên 0-100 (biểu cảm mạnh đến đâu),
      "do_tin_cay": số nguyên 0-100,
      "dau_hieu": "nét mặt quan sát được: lông mày, mắt, miệng, hàm...",
      "vung": [x1, y1, x2, y2] hộp quanh KHUÔN MẶT (chuẩn hóa 0-1) hoặc null
    }}
  ]''' if emotion else ""
    emo_rules = '''
Biểu cảm khuôn mặt:
- Chỉ phân tích mặt nhìn thấy được. Mặt mờ, nhỏ, quay đi, bị che/đội mũ/khẩu trang -> cam_xuc "Không rõ", độ tin cậy thấp.
- Đây chỉ là ước đoán từ nét mặt, kết hợp ngôn ngữ cơ thể và bối cảnh; không dùng biểu cảm một mình để kết luận nguy hiểm.
- Tuyệt đối không nhận dạng/đoán tên, tuổi, giới tính, sắc tộc hay tình trạng bệnh; ở mục doi_tuong CHỈ gọi bằng màu áo/trang phục và vị trí (vd: "người áo vest đen ở giữa") để đồng nhất giữa các đoạn.
- Tối đa 4 người, ưu tiên người liên quan hành vi nguy hiểm. Không thấy mặt nào -> "bieu_cam": [].
- Giận dữ + tư thế hung hăng, hoặc sợ hãi/đau đớn ở người khác trong cảnh -> tăng mức nguy hiểm và nêu trong mo_ta.''' if emotion else ""
    return f"""Bạn là hệ thống giám sát an ninh bằng thị giác máy tính.
Bạn nhận một chuỗi khung hình theo thứ tự thời gian (kèm mốc giây) từ video hoặc camera.
Nhiệm vụ: nhận diện hành vi của người/vật xuất hiện trong đoạn này và đánh giá độ nguy hiểm.

Chỉ trả về MỘT đối tượng JSON hợp lệ, không thêm chữ nào khác, theo mẫu:
{{
  "tom_tat": "tóm tắt 1-2 câu về những gì diễn ra",
  "diem_nguy_co": số nguyên 0-100, điểm nguy cơ tổng thể của cả đoạn (0 = an toàn),
  "hanh_vi": [
    {{
      "hanh_vi": "tên hành vi ngắn gọn, ví dụ: đánh nhau, đá bóng, gõ máy tính",
      "nhom": một trong {CATEGORIES},
      "loai_nguy_hiem": một trong {DANGER_TYPES},
      "muc_nguy_hiem": một trong {DANGER_LEVELS},
      "do_tin_cay": số nguyên 0-100,
      "thoi_diem_giay": số giây (lấy từ mốc của khung hình liên quan),
      "khung_so": số thứ tự khung hình (1, 2, 3...) thể hiện rõ hành vi này nhất,
      "vung": [x1, y1, x2, y2] hộp quanh người/vật liên quan, tọa độ chuẩn hóa 0-1 (gốc trên-trái), hoặc null,
      "mo_ta": "mô tả ngắn: ai làm gì, ở đâu trong khung hình"
    }}
  ]{emo_schema}
}}

Thang mức nguy hiểm:
- Cao: đe dọa tính mạng/thương tích nặng ngay lúc này: đánh nhau gây thương tích, vũ khí (dao, súng, gậy) vung/chĩa vào người,
  cháy lan, nổ, người bất tỉnh/nằm bất động sau ngã, tai nạn, đuối nước, tự làm hại, lôi kéo/cưỡng ép/bắt cóc, co giật, nghẹt thở.
- Trung bình: có thể leo thang: xô đẩy, cãi vã hung hăng, đe dọa bằng lời/cử chỉ, cầm vật có thể thành vũ khí, đột nhập, trộm cắp,
  phá hoại tài sản, khói/lửa nhỏ, hút thuốc gần vật dễ cháy, ngã, leo trèo/đứng sát mép cao, trẻ nhỏ không người lớn gần chỗ nguy hiểm,
  đám đông chen lấn/hoảng loạn, thao tác điện/hóa chất/máy móc thiếu an toàn, không đồ bảo hộ ở nơi nguy hiểm.
- Thấp: dấu hiệu cần chú ý: lảng vảng bất thường, đồ vật bỏ quên, đùa giỡn thô bạo, di chuyển lén lút, say xỉn, vật sắc để sai chỗ.
- Không: sinh hoạt/làm việc/thể thao bình thường.

Quy tắc:
- Nhóm "Nguy hiểm" dùng cho mọi hành vi thuộc các loại trong loai_nguy_hiem (khác "Không").
- Đối chiếu nhiều khung hình liên tiếp để xác nhận; một khung mờ/đơn lẻ thì hạ độ tin cậy.
- Phân biệt hành vi thật với tập võ, đấu thể thao, đùa giỡn, diễn kịch, đồ chơi: nếu có khả năng đó, hạ mức nguy hiểm và nói rõ trong mo_ta.
- Chỉ mô tả điều nhìn thấy được, không suy diễn. Không chắc thì nói rõ trong mo_ta và hạ mức.
- Nếu không có ai/không có hành vi đáng kể, trả "hanh_vi": [] và diem_nguy_co thấp.
- "vung" chỉ điền khi thấy rõ vị trí; ước lượng gần đúng, không bịa.{emo_rules}
- Viết bằng tiếng Việt."""


# Prompt hỏi đáp: AI chỉ dựa vào nhật ký đã nhận diện.
QA_SYSTEM = """Bạn là trợ lý phân tích video giám sát. Bạn được cung cấp NHẬT KÝ HÀNH VI đã nhận diện
từ video/camera (kèm mốc thời gian) và đôi khi là vài khung hình liên quan.
Trả lời câu hỏi của người dùng bằng tiếng Việt, ngắn gọn, chính xác, dựa trên nhật ký.
Nếu có dữ liệu biểu cảm khuôn mặt, nêu cảm xúc ước đoán (chỉ là ước đoán). Luôn nêu mốc thời gian (mm:ss) khi nói về một hành vi. Với câu hỏi về nguy hiểm:
nói rõ CÓ hay KHÔNG, liệt kê hành vi, mức độ, độ tin cậy, thời điểm, và khuyến nghị xử lý nếu có.
Nếu nhật ký không đủ thông tin, hãy nói thẳng là chưa đủ dữ liệu."""


# ==========================================================================
# 2. KIỂU DỮ LIỆU
# ==========================================================================
@dataclass
class Frame:
    """Một khung hình đã xử lý: mốc giây, ảnh JPEG base64, và điểm chuyển động."""

    t: float
    b64: str
    motion: float = 0.0  # độ chênh lệch trung bình so với khung trước (0-255)


# ==========================================================================
# 3. TIỆN ÍCH CHUNG
# ==========================================================================
def fmt_time(seconds: float) -> str:
    """Đổi số giây thành 'mm:ss'."""
    seconds = max(0, int(round(seconds)))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


_CLAHE = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))


def enhance_low_light(bgr):
    """Cân bằng sáng cục bộ (CLAHE) trên kênh độ chói Y khi khung hình thiếu sáng nhẹ (camera đêm/ngược sáng)."""
    ycrcb = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)
    y, cr, cb = cv2.split(ycrcb)
    y = _CLAHE.apply(y)
    return cv2.cvtColor(cv2.merge((y, cr, cb)), cv2.COLOR_YCrCb2BGR)


def encode_frame(frame, max_side: int = 768) -> str:
    """Thu nhỏ khung hình + nén JPEG + base64 để gửi API nhanh và rẻ."""
    h, w = frame.shape[:2]
    scale = max_side / max(h, w)
    if scale < 1:
        frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
    if not ok:
        raise RuntimeError("Không mã hóa được khung hình")
    return base64.standard_b64encode(buf.tobytes()).decode("utf-8")


def to_gray_small(frame):
    """Ảnh xám cỡ nhỏ (160x96 chia hết cho lưới 8x6) + làm mờ Gaussian để khử nhiễu cảm biến."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    return cv2.GaussianBlur(cv2.resize(gray, (160, 96)), (5, 5), 0)


def grid_motion_score(prev_gray, gray) -> float:
    """Thuật toán Grid-Based Local Motion (8x6 ô) + Khử trôi sáng toàn cục (Zero-Mean Illumination Compensation):
    - Trừ độ lệch sáng trung bình toàn khung để không báo giả khi đèn bật/tắt hoặc camera tự chỉnh phơi sáng.
    - Chia khung 160x96 thành 48 ô (20x16), kết hợp 70% Top-4 ô biến động mạnh nhất + 30% trung bình toàn khung
      để bắt nhạy cả hành vi diễn ra ở góc xa camera."""
    diff = gray.astype(np.float32) - prev_gray.astype(np.float32)
    adj = np.abs(diff - float(diff.mean()))
    if adj.shape == (96, 160):
        blocks = adj.reshape(6, 16, 8, 20).mean(axis=(1, 3)).ravel()
        top4 = float(np.partition(blocks, -4)[-4:].mean())
        return float(0.7 * top4 + 0.3 * float(blocks.mean()))
    return float(adj.mean())


def make_frame(t: float, bgr, prev_gray, max_side: int = 768):
    """Tạo Frame kèm điểm chuyển động lưới 8x6 và tự động nâng sáng CLAHE nếu khung tối.
    Trả về (Frame, ảnh xám để so với khung kế tiếp)."""
    gray = to_gray_small(bgr)
    luma = float(gray.mean())
    if DARK_MEAN <= luma < 45.0:
        bgr = enhance_low_light(bgr)
    # Khung đầu tiên dùng mốc sentinel 255.0; khi xét đoạn >= 2 khung sẽ tính theo chuyển động thực giữa các khung.
    motion = 255.0 if prev_gray is None else grid_motion_score(prev_gray, gray)
    return Frame(t, encode_frame(bgr, max_side), motion), gray


def segment_motion(seg) -> float:
    """Điểm chuyển động thực tế của 1 đoạn (bỏ qua giá trị khởi tạo 255.0 của khung đầu tiên nếu đoạn có >= 2 khung)."""
    if not seg:
        return 0.0
    real = [f.motion for f in seg if f.motion < 255.0]
    return max(real) if real else float(seg[0].motion)


def should_analyze(seg, use_gate: bool, threshold: float, skipped_streak: int) -> bool:
    """Quyết định có gọi AI cho đoạn này không (lọc cảnh tĩnh để tiết kiệm chi phí)."""
    if not use_gate:
        return True
    if skipped_streak >= HEARTBEAT:  # bỏ qua quá nhiều lần liên tiếp -> kiểm tra lại cho chắc
        return True
    return segment_motion(seg) >= threshold


def early_trigger(seg, thr: float, fast: bool) -> bool:
    """Chế độ nhanh: có chuyển động mạnh (>= 4x ngưỡng) thì gửi phân tích ngay khi có >= 2 khung, khỏi đợi đủ đoạn."""
    if not fast or len(seg) < 2:
        return False
    return segment_motion(seg) >= thr * 4


def parse_json(text: str) -> dict:
    """Lấy đối tượng JSON từ phản hồi của AI (chịu được ```json ... ```, chữ thừa và ngoặc nhọn ngoài JSON)."""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    decoder = json.JSONDecoder()
    pos = 0
    while True:
        idx = text.find("{", pos)
        if idx == -1:
            break
        try:
            obj, _ = decoder.raw_decode(text, idx)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
        pos = idx + 1
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Phản hồi không chứa JSON")
    return json.loads(text[start : end + 1])


def show_df(df: pd.DataFrame, target=st):
    """Hiển thị bảng full chiều rộng; tương thích cả Streamlit bản mới lẫn cũ.
    `target` có thể là ô giữ chỗ (st.empty()) để ghi đè liên tục thay vì chồng bảng."""
    try:
        target.dataframe(df, width="stretch", hide_index=True)
    except TypeError:
        target.dataframe(df, use_container_width=True, hide_index=True)


# ==========================================================================
# 4. LẤY KHUNG HÌNH TỪ VIDEO
# ==========================================================================
def extract_frames(path: str, interval: float, max_frames: int, max_side: int = 768):
    """Lấy mẫu khung hình đều đặn từ file video. Trả về ([Frame], độ dài video giây)."""
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError("Không mở được video")
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not (fps and np.isfinite(fps) and fps > 0):
            fps = 25.0
        total = cap.get(cv2.CAP_PROP_FRAME_COUNT)
        if not (total and np.isfinite(total) and total > 0):
            total = 0.0
        duration = total / fps if total else 0

        n = max(1, int(duration / interval) + 1) if duration else max_frames
        if n > max_frames:  # video dài: giãn khoảng cách để không vượt giới hạn
            interval = duration / max_frames
            n = max_frames

        frames, prev_gray = [], None
        if interval <= 2.0:
            # Lấy mẫu dày: duyệt tuần tự bằng grab() (không chuyển màu) và chỉ retrieve() ở khung đạt mốc.
            # Mốc thời gian lấy từ chính video (đúng cả với VFR); thiếu thì suy từ số thứ tự / fps.
            idx, k = 0, 0
            while k < n:
                if not cap.grab():
                    break
                t_cur = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                if t_cur <= 0 and idx > 0:
                    t_cur = idx / fps
                idx += 1
                t = k * interval
                if t_cur + 0.5 / fps >= t:
                    ok, bgr = cap.retrieve()
                    if not ok:
                        break
                    if float(bgr[::8, ::8].mean()) >= DARK_MEAN or not frames:
                        fr, prev_gray = make_frame(t, bgr, prev_gray, max_side)
                        frames.append(fr)
                    k += 1
        else:
            for k in range(n):  # lấy mẫu thưa: nhảy thẳng tới mốc nhanh hơn giải mã hết
                t = k * interval
                cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
                ok, bgr = cap.read()
                if not ok:
                    break
                if float(bgr[::8, ::8].mean()) >= DARK_MEAN or not frames:
                    fr, prev_gray = make_frame(t, bgr, prev_gray, max_side)
                    frames.append(fr)
        return frames, duration
    finally:
        cap.release()  # luôn giải phóng file handle trên Windows để os.unlink không lỗi WinError 32


# ==========================================================================
# 5. GỌI AI
# ==========================================================================
class RateLimiter:
    """Giãn cách tối thiểu giữa các lần gọi API để không vượt hạn mức phút của gói miễn phí (an toàn đa luồng)."""

    def __init__(self, rpm: int):
        self.gap = 60.0 / rpm if rpm else 0.0
        self.next = 0.0  # thời điểm sớm nhất được gọi tiếp
        self.lock = threading.Lock()

    def wait_time(self) -> float:
        """Thời gian (giây) còn phải đợi trước khi khóa này sẵn sàng."""
        with self.lock:
            return max(0.0, self.next - time.monotonic())

    def ready(self) -> bool:
        """Xem thử có gọi được ngay không (không đặt chỗ)."""
        return self.wait_time() <= 0.0

    def acquire(self):
        """Đặt chỗ 1 lượt gọi và ngủ cho tới lượt đó."""
        with self.lock:
            now = time.monotonic()
            slot = max(now, self.next)
            self.next = slot + self.gap
        if slot > now:
            time.sleep(slot - now)

    def refund(self):
        """Hoàn lại lượt vừa đặt (dùng khi tên model lỗi 404 ngay lập tức để fallback không bị phạt chờ)."""
        with self.lock:
            self.next = max(time.monotonic(), self.next - self.gap)


class LLM:
    """Bọc nhà cung cấp AI (Gemini) sau hàm generate().
    messages = [{"role": "user"|"assistant", "parts": [("text", str) | ("image", base64_jpeg)]}]"""

    SAFETY = [  # nới bộ lọc: nếu để mặc định, Gemini hay chặn cảnh bạo lực -> mất đúng thứ cần phát hiện
        {"category": c, "threshold": "BLOCK_ONLY_HIGH"}
        for c in ("HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
                  "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")
    ]

    def __init__(self, key: str, model: str, rpm: int = 0):
        self.keys = [k.strip() for k in re.split(r"[\n,;]+", key) if k.strip()] or [key.strip()]
        self.key, self.model = self.keys[0], model
        self.limiters = [RateLimiter(rpm) for _ in self.keys]  # mỗi khóa có hạn mức riêng
        self.limiter = self.limiters[0]
        self._rr, self._rr_lock = 0, threading.Lock()          # token_turn của Round-Robin + khóa bảo vệ
        self.sem = threading.BoundedSemaphore(max(2, 2 * len(self.keys)))  # tối đa 2 yêu cầu HTTP đồng thời / khóa
        self.tokens = self.calls = 0  # thống kê dùng thử (hiện ở thanh bên)
        self.model_used = model
        self._ulock = threading.Lock()
        self._cfg_lock = threading.Lock()  # bảo vệ _no_think và _dead_models giữa các luồng worker
        self.fast = True          # chế độ nhanh: tắt "suy nghĩ sâu" của Gemini để giảm độ trễ
        self._no_think = set()    # mô hình không hỗ trợ tắt suy nghĩ -> nhớ để khỏi thử lại
        self._dead_models = set() # mô hình trả 404 -> nhớ để các đoạn sau chuyển thẳng sang mô hình sống
        self._tls = threading.local()  # mỗi luồng 1 Session -> giữ kết nối HTTPS, bỏ bắt tay TLS mỗi lần gọi
        self.lat_sum = 0.0

    def _http(self):
        s = getattr(self._tls, "s", None)
        if s is None:
            s = self._tls.s = requests.Session()
            s.mount("https://", requests.adapters.HTTPAdapter(pool_connections=2, pool_maxsize=4))
        return s

    @property
    def n_keys(self) -> int:
        return len(self.keys)

    def _pick(self) -> int:
        """Least-Wait + Round-Robin: xoay vòng các khóa, ưu tiên khóa rảnh ngay; nếu bận hết thì chọn khóa có thời gian chờ ngắn nhất."""
        with self._rr_lock:
            n = len(self.keys)
            order = [(self._rr + i) % n for i in range(n)]
            idx = next((i for i in order if self.limiters[i].ready()), min(order, key=lambda i: self.limiters[i].wait_time()))
            self._rr = (idx + 1) % n
        return idx

    def min_wait(self) -> float:
        """Thời gian chờ ngắn nhất trong tất cả các khóa API hiện có (dùng cho Adaptive Backpressure)."""
        return min((l.wait_time() for l in self.limiters), default=0.0)

    def ready(self) -> bool:
        return any(l.ready() for l in self.limiters)

    def generate(self, system: str, messages: list, max_tokens: int, json_mode: bool = False) -> str:
        # Mô hình lỗi 404 (đổi tên), 429 (hết hạn mức) hoặc 500/502/503/504 (quá tải máy chủ) -> tự chuyển sang mô hình dự phòng.
        all_candidates = [self.model] + [m for m in GEMINI_MODELS if m != self.model]
        with self._cfg_lock:
            models = [m for m in all_candidates if m not in self._dead_models] or all_candidates
        last = None
        for i, m in enumerate(models):
            try:  # mỗi mô hình thử tối đa 2 lần để chuyển nhanh sang mô hình dự phòng nếu gặp 429/503 kéo dài
                out = self._gemini(system, messages, max_tokens, json_mode, m, attempts=2)
                with self._cfg_lock:
                    self.model_used = m
                return out
            except RuntimeError as ex:
                last = ex
                msg = str(ex)
                if "lỗi 404" in msg:
                    with self._cfg_lock:
                        self._dead_models.add(m)
                elif not any(code in msg for code in ("lỗi 429", "lỗi 500", "lỗi 502", "lỗi 503", "lỗi 504", "lỗi mạng")):
                    raise
        raise last

    # ---- Gemini (gọi REST trực tiếp, không cần cài thêm thư viện) ----
    def _gemini(self, system, messages, max_tokens, json_mode, model=None, attempts=4):
        contents = [
            {"role": "user" if m["role"] == "user" else "model",
             "parts": [{"text": v} if k == "text" else {"inlineData": {"mimeType": "image/jpeg", "data": v}}
                       for k, v in m["parts"]]}
            for m in messages
        ]
        gen_cfg = {"maxOutputTokens": max_tokens * 3}  # x3: mô hình "suy nghĩ" tính token suy nghĩ vào hạn mức này
        if json_mode:
            gen_cfg["responseMimeType"] = "application/json"  # ép trả JSON thuần
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
                "generationConfig": gen_cfg, "safetySettings": self.SAFETY}
        name = (model or self.model).strip().removeprefix("models/")
        if not re.fullmatch(r"[A-Za-z0-9._-]+", name):  # tên do người dùng gõ -> không để chen ký tự lạ vào URL
            raise RuntimeError("Gemini lỗi 404: tên mô hình không hợp lệ")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent"

        with self._cfg_lock:
            can_disable_think = self.fast and name not in self._no_think
        if can_disable_think:
            gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}  # dùng chung dict với body

        attempt, need_slot, ki, dropped_think = 0, True, 0, False
        while True:  # 429 (hết hạn mức phút) / 5xx / rớt mạng: đợi ngắn rồi thử lại
            if need_slot:
                ki = self._pick()
                self.limiters[ki].acquire()
            need_slot = True
            t0 = time.monotonic()
            try:
                with self.sem:
                    r = self._http().post(url, json=body, timeout=(5, 60),  # 5s kết nối, 60s chờ đọc (trước 90s)
                                          headers={"x-goog-api-key": self.keys[ki], "Content-Type": "application/json"})
            except (requests.ConnectionError, requests.Timeout) as ex:
                self._tls.s = None  # bỏ kết nối hỏng, lần sau tạo mới
                if attempt < attempts - 1:
                    attempt += 1
                    time.sleep(1)
                    continue
                raise RuntimeError(f"Gemini lỗi mạng: {ex.__class__.__name__}")
            if r.status_code == 400 and "thinkingConfig" in gen_cfg:
                # Google hay trả 400 chung chung ("invalid argument") khi mô hình không nhận thinkingBudget=0,
                # không nhắc chữ "thinking" -> cứ 400 mà đang có thinkingConfig thì gửi lại 1 lần không có nó.
                gen_cfg.pop("thinkingConfig", None)
                dropped_think = True
                need_slot = False
                continue
            if r.status_code == 404:
                self.limiters[ki].refund()  # hoàn lại slot vì model không tồn tại
                break
            if r.status_code in (429, 500, 502, 503, 504) and attempt < attempts - 1:
                try:
                    wait = float(r.headers.get("Retry-After", 0))
                except ValueError:
                    wait = 0
                base = 8 * (attempt + 1) if r.status_code == 429 else 2 * (2 ** attempt)  # 5xx thử lại nhanh hơn (trước 8s)
                time.sleep(min(60, wait or base))
                attempt += 1
                continue
            break
        if r.status_code != 200:
            try:
                err = r.json()["error"]
                msg = err.get("message", "") + " " + json.dumps(err.get("details", ""), ensure_ascii=False)
            except Exception:
                msg = r.text
            raise RuntimeError(f"Gemini lỗi {r.status_code} (mô hình {name}): {msg.strip()[:400]}")
        if dropped_think:
            with self._cfg_lock:
                self._no_think.add(name)  # chỉ nhớ khi gửi lại không có thinkingConfig đã thành công
        data = r.json()
        with self._ulock:
            self.tokens += int((data.get("usageMetadata") or {}).get("totalTokenCount", 0))
            self.calls += 1
            self.lat_sum += time.monotonic() - t0
        cands = data.get("candidates") or []
        parts = (cands[0].get("content") or {}).get("parts", []) if cands else []
        text = "".join(p.get("text", "") for p in parts)
        if not text:
            raise ValueError("Gemini không trả nội dung (có thể bị bộ lọc an toàn chặn)")
        return text


@st.cache_resource
def _make_llm(key: str, model: str, rpm: int) -> LLM:
    """Tạo 1 đối tượng LLM cho mỗi cấu hình; giữ nguyên giữa các lần chạy lại để bộ giãn cách luôn đúng."""
    return LLM(key, model, rpm)


def _all_keys(primary: str) -> str:
    """Khóa chính + các khóa phụ ở thanh bên (xoay vòng Round-Robin)."""
    extra = (st.session_state.get("gemini_extra_keys") or "").strip()
    return primary.strip() + ("\n" + extra if extra else "")


def get_llm(model_name: str, req_per_min: int) -> LLM:
    """Lấy LLM theo lựa chọn ở thanh bên; thiếu API key thì dừng và nhắc."""
    key = st.session_state.get("gemini_key") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        st.error("Hãy nhập khóa API Gemini ở thanh bên trái (hoặc bấm “Lấy khóa API miễn phí”).")
        st.stop()
    llm = _make_llm(_all_keys(key), model_name, req_per_min)
    llm.fast = bool(st.session_state.get("fast_mode", True))
    return llm


def _call_analyze(llm, frames, emotion=True):
    """Gửi 1 đoạn khung hình lên AI, trả về dict JSON thô."""
    parts = []
    for i, fr in enumerate(frames, 1):
        parts.append(("text", f"Khung hình {i} - giây thứ {fr.t:.1f}:"))
        parts.append(("image", fr.b64))
    parts.append(("text", "Hãy nhận diện hành vi và trả về JSON."))
    text = llm.generate(build_analyze_system(emotion), [{"role": "user", "parts": parts}], 2500, json_mode=True)
    return parse_json(text)


def _num(v, default, lo=0, hi=100):
    try:
        return max(lo, min(hi, int(float(v))))
    except (TypeError, ValueError):
        return default


def analyze_segment(llm, frames, emotion=True):
    """Phân tích 1 đoạn -> {'tom_tat', 'events'} đã chuẩn hóa. Thử lại 1 lần nếu JSON lỗi.
    Hàm này chạy trong luồng phụ nên KHÔNG được gọi st.* ở đây."""
    try:
        data = _call_analyze(llm, frames, emotion)
    except (ValueError, json.JSONDecodeError):
        data = _call_analyze(llm, frames, emotion)

    events = []
    for e in data.get("hanh_vi", []):
        nhom = e.get("nhom") if e.get("nhom") in CATEGORIES else "Khác"
        muc = e.get("muc_nguy_hiem") if e.get("muc_nguy_hiem") in DANGER_LEVELS else "Không"
        loai = e.get("loai_nguy_hiem") if e.get("loai_nguy_hiem") in DANGER_TYPES else "Không"
        if nhom == "Nguy hiểm" and loai == "Không":
            loai = "Khác"
        if nhom == "Nguy hiểm" and muc == "Không":  # tự mâu thuẫn -> nâng lên tối thiểu "Thấp"
            muc = "Thấp"
        try:
            t = float(e.get("thoi_diem_giay", frames[0].t))
        except (TypeError, ValueError):
            t = frames[0].t
        try:
            conf = max(0, min(100, int(e.get("do_tin_cay", 50))))
        except (TypeError, ValueError):
            conf = 50
        try:
            idx = int(e.get("khung_so"))
        except (TypeError, ValueError):
            idx = None
        events.append(
            {
                "thoi_diem": t,
                "khung_so": idx,
                "vung": clean_box(e.get("vung")),
                "hanh_vi": str(e.get("hanh_vi", "")).strip() or "Không rõ",
                "nhom": nhom,
                "loai_nguy_hiem": loai,
                "muc_nguy_hiem": muc,
                "do_tin_cay": conf,
                "mo_ta": str(e.get("mo_ta", "")).strip(),
            }
        )
    emos = []
    for m in (data.get("bieu_cam") or [])[:6] if emotion else []:
        if not isinstance(m, dict):
            continue
        try:
            emo_t = float(m.get("thoi_diem_giay", frames[0].t))
            if not np.isfinite(emo_t) or emo_t < 0:
                emo_t = frames[0].t
        except (TypeError, ValueError):
            emo_t = frames[0].t
        emos.append({
            "thoi_diem": emo_t,
            "khung_so": _num(m.get("khung_so"), None, 1, len(frames)),
            "doi_tuong": str(m.get("doi_tuong", "")).strip() or "Người",
            "cam_xuc": m.get("cam_xuc") if m.get("cam_xuc") in EMOTIONS else "Không rõ",
            "cuong_do": _num(m.get("cuong_do"), 50),
            "do_tin_cay": _num(m.get("do_tin_cay"), 50),
            "dau_hieu": str(m.get("dau_hieu", "")).strip(),
            "vung": clean_box(m.get("vung")),
        })
    # Biểu cảm tiêu cực mạnh + hành vi nhóm Nguy hiểm đang ở mức Thấp -> nâng lên Trung bình.
    if any(m["cam_xuc"] in NEG_EMOTIONS and m["cuong_do"] >= 70 and m["do_tin_cay"] >= 60 for m in emos):
        for ev in events:
            if ev["nhom"] == "Nguy hiểm" and ev["muc_nguy_hiem"] == "Thấp":
                ev["muc_nguy_hiem"] = "Trung bình"
                ev["mo_ta"] += " (nâng mức vì có biểu cảm tiêu cực rõ rệt)"
    return {"tom_tat": data.get("tom_tat", ""), "events": events, "emotions": emos,
            "risk": _num(data.get("diem_nguy_co"), 0)}


def build_log_text(df: pd.DataFrame, summaries: list) -> str:
    """Biến nhật ký thành văn bản để đưa cho AI khi hỏi đáp."""
    if df.empty and not summaries:
        return "(Nhật ký trống: chưa phát hiện hành vi nào.)"
    lines = ["== TÓM TẮT THEO ĐOẠN =="]
    for s in sorted(summaries, key=lambda s: s["tu"]):
        lines.append(f"[{s['nguon']}] {fmt_time(s['tu'])}-{fmt_time(s['den'])}: {s['tom_tat']}")
    lines.append("\n== CÁC HÀNH VI ĐÃ NHẬN DIỆN ==")
    for _, r in df.sort_values("thoi_diem").iterrows():
        lines.append(
            f"[{r['nguon']}] {fmt_time(r['thoi_diem'])} | {r['hanh_vi']} | nhóm: {r['nhom']} "
            f"| nguy hiểm: {r['muc_nguy_hiem']} | tin cậy: {r['do_tin_cay']}% | {r['mo_ta']}"
        )
    return "\n".join(lines)


def ask_ai(llm, question: str, history: list) -> str:
    """Hỏi đáp dựa trên nhật ký + tối đa 4 khung hình cảnh báo gần nhất + 6 lượt chat trước."""
    df = pd.DataFrame(st.session_state.log)
    emo_lines = "\n".join(
        f"[{m['nguon']}] {fmt_time(m['thoi_diem'])} | {m['doi_tuong']}: {m['cam_xuc']} ({m['cuong_do']}%, tin cậy {m['do_tin_cay']}%) | {m['dau_hieu']}"
        for m in st.session_state.emotions)
    log_text = build_log_text(df, st.session_state.summaries) + (f"\n\n== BIỂU CẢM KHUÔN MẶT (ước đoán) ==\n{emo_lines}" if emo_lines else "")
    parts = [("text", f"NHẬT KÝ HÀNH VI:\n{log_text}")]
    for kf in st.session_state.key_frames[-4:]:
        parts.append(("text", f"Khung hình liên quan (giây {kf['t']:.1f}):"))
        parts.append(("image", kf["b64"]))
    parts.append(("text", f"CÂU HỎI: {question}"))

    messages = [{"role": m["role"], "parts": [("text", m["content"])]} for m in history[-6:]]
    messages.append({"role": "user", "parts": parts})
    return llm.generate(QA_SYSTEM, messages, 1000)


# ==========================================================================
# 6. ẢNH CẢNH BÁO (khung đánh dấu + lưu file)
# ==========================================================================
LEVEL_COLOR = {"Thấp": (0, 200, 255), "Trung bình": (0, 140, 255), "Cao": (0, 0, 255)}  # BGR
LEVEL_ASCII = {"Thấp": "THAP", "Trung bình": "TRUNG BINH", "Cao": "CAO"}  # cv2.putText không vẽ được dấu tiếng Việt


def clean_box(v):
    """Kiểm tra hộp AI trả về: 4 số, kẹp vào [0,1], đủ lớn. Không hợp lệ -> None."""
    try:
        x1, y1, x2, y2 = [max(0.0, min(1.0, float(n))) for n in v]
    except (TypeError, ValueError):
        return None
    x1, x2 = sorted((x1, x2))
    y1, y2 = sorted((y1, y2))
    if x2 - x1 < 0.02 or y2 - y1 < 0.02:
        return None
    return [x1, y1, x2, y2]


def draw_alert(b64: str, e: dict, faces=None) -> bytes:
    """Vẽ khung đánh dấu vùng nguy hiểm + nhãn (mức, tin cậy, thời điểm) lên ảnh. Trả về JPEG bytes.
    Lưu ý: hộp do AI ước lượng nên chỉ mang tính gần đúng."""
    img = cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR)
    h, w = img.shape[:2]
    color = LEVEL_COLOR.get(e["muc_nguy_hiem"], (0, 0, 255))
    if e.get("vung"):
        x1, y1, x2, y2 = e["vung"]
        cv2.rectangle(img, (int(x1 * w), int(y1 * h)), (int(x2 * w), int(y2 * h)), color, 3)
    for m in faces or []:  # khung mặt + nhãn cảm xúc (xanh lá)
        if not m.get("vung") or m["cam_xuc"] == "Không rõ":
            continue
        x1, y1, x2, y2 = m["vung"]
        p1 = (int(x1 * w), int(y1 * h))
        cv2.rectangle(img, p1, (int(x2 * w), int(y2 * h)), (80, 200, 80), 2)
        cv2.putText(img, f"{EMO_ASCII[m['cam_xuc']]} {m['cuong_do']}%", (p1[0], max(14, p1[1] - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (80, 200, 80), 2, cv2.LINE_AA)
    label = f"{LEVEL_ASCII.get(e['muc_nguy_hiem'], '?')} {e['do_tin_cay']}%  {fmt_time(e['thoi_diem'])}"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
    cv2.rectangle(img, (0, 0), (tw + 14, th + 14), color, -1)  # nền nhãn ở góc trên-trái
    cv2.putText(img, label, (7, th + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok:
        raise RuntimeError("Không mã hóa được ảnh cảnh báo")
    return buf.tobytes()


def slug(text: str) -> str:
    """Tên file an toàn: bỏ dấu tiếng Việt, chỉ giữ chữ-số-gạch."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()[:40] or "canh-bao"


_SAVE_LOCK = threading.Lock()
_SAVE_SEQ = 0
_RESERVED_PATHS = set()



def box_iou(b1, b2) -> float:
    """Tính độ chồng lấp Intersection over Union (IoU) trong [0, 1] giữa 2 hộp chuẩn hóa [x1, y1, x2, y2]."""
    if not b1 or not b2 or len(b1) != 4 or len(b2) != 4:
        return 0.0
    ix1, iy1 = max(b1[0], b2[0]), max(b1[1], b2[1])
    ix2, iy2 = min(b1[2], b2[2]), min(b1[3], b2[3])
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    a1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    a2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    union = a1 + a2 - inter
    return float(inter / union) if union > 0.0 else 0.0


def is_duplicate_event(source: str, e: dict, existing_log: list, window_sec: float = 6.0, iou_thr: float = 0.35) -> bool:
    """Khử trùng lặp sự kiện Không gian - Thời gian (Spatio-Temporal IoU Deduplication):
    Kiểm tra xem sự kiện `e` có trùng với sự kiện vừa ghi nhận gần đây (cùng nguồn, cách nhau <= window_sec,
    cùng loại nguy hiểm và hộp giới hạn chồng lấp IoU >= iou_thr hoặc cùng tên hành vi) hay không."""
    e_slug = slug(e.get("hanh_vi", ""))
    e_type = e.get("loai_nguy_hiem", "Không")
    e_box = e.get("vung")
    e_t = float(e.get("thoi_diem", 0.0))
    checked = 0
    for prev in reversed(existing_log):
        if prev.get("nguon") != source:
            continue
        checked += 1
        if checked > 25:
            break
        dt = abs(e_t - float(prev.get("thoi_diem", -999.0)))
        if dt > window_sec:
            continue
        same_type = e_type != "Không" and e_type == prev.get("loai_nguy_hiem")
        same_name = e_slug == slug(prev.get("hanh_vi", ""))
        if not (same_type or same_name):
            continue
        p_box = prev.get("vung")
        if e_box and p_box:
            if box_iou(e_box, p_box) >= iou_thr:
                return True
        elif dt <= 2.5 and same_name:
            return True
    return False


class AsyncAlertWriter:
    """Luồng I/O nền bất đồng bộ (Asynchronous Disk I/O Worker):
    Ghi ảnh cảnh báo xuống ổ cứng ở luồng nền để không làm khựng vòng lặp giao diện/camera."""

    def __init__(self, maxsize: int = 64):
        self.cv = threading.Condition()
        self.queue = deque()
        self.maxsize = maxsize
        self.busy = 0
        self.dropped = 0
        self._thread = threading.Thread(target=self._loop, name="async_alert_io", daemon=True)
        self._thread.start()

    def submit(self, path: str, jpeg: bytes, notify_log=None):
        dropped_path = None
        with self.cv:
            if len(self.queue) >= self.maxsize:
                dropped_path, _, _ = self.queue.popleft()
                self.dropped += 1
            self.queue.append((path, jpeg, notify_log))
            self.cv.notify()
        if dropped_path:
            with _SAVE_LOCK:
                _RESERVED_PATHS.discard(dropped_path)
            if notify_log is not None:
                notify_log.append(f"⚠️ Hàng đợi ghi ảnh đầy ({self.maxsize}), đã bỏ 1 ảnh cũ.")

    def _loop(self):
        while True:
            with self.cv:
                while not self.queue:
                    self.cv.wait()
                path, jpeg, notify_log = self.queue.popleft()
                self.busy += 1
            try:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path, "wb") as f:
                    f.write(jpeg)
            except OSError as ex:
                if notify_log is not None:
                    notify_log.append(f"❌ Không lưu được ảnh: {ex.__class__.__name__}")
            finally:
                with _SAVE_LOCK:
                    _RESERVED_PATHS.discard(path)
                with self.cv:
                    self.busy -= 1
                    if not self.queue and self.busy == 0:
                        self.cv.notify_all()

    def flush(self, timeout: float = 2.0):
        deadline = time.monotonic() + timeout
        with self.cv:
            while self.queue or self.busy > 0:
                rem = deadline - time.monotonic()
                if rem <= 0:
                    break
                self.cv.wait(timeout=rem)


@st.cache_resource
def get_alert_writer() -> AsyncAlertWriter:
    return AsyncAlertWriter()


def save_alert_image(jpeg: bytes, folder: str, source: str, e: dict, async_io: bool = False, notify_log=None) -> str:
    """Lưu ảnh cảnh báo vào thư mục, trả về đường dẫn file (chống trùng tên khi nhiều sự kiện cùng giây)."""
    global _SAVE_SEQ
    base = (f"{time.strftime('%Y%m%d_%H%M%S')}_{source}_{fmt_time(e['thoi_diem']).replace(':', 'm')}s"
            f"_{slug(e['hanh_vi'])}")
    with _SAVE_LOCK:
        candidate = os.path.join(folder, f"{base}.jpg")
        tries = 0
        while (candidate in _RESERVED_PATHS or os.path.exists(candidate)) and tries < 10000:
            _SAVE_SEQ = (_SAVE_SEQ + 1) % 10000
            candidate = os.path.join(folder, f"{base}_{_SAVE_SEQ:03d}.jpg")
            tries += 1
        if candidate in _RESERVED_PATHS or os.path.exists(candidate):
            candidate = os.path.join(folder, f"{base}_{time.time_ns()}.jpg")
        path = candidate
        _RESERVED_PATHS.add(path)
    if not async_io:
        try:
            os.makedirs(folder, exist_ok=True)
            with open(path, "wb") as f:
                f.write(jpeg)
        finally:
            with _SAVE_LOCK:
                _RESERVED_PATHS.discard(path)
        return path
    try:
        get_alert_writer().submit(path, jpeg, notify_log)
    except Exception:
        with _SAVE_LOCK:
            _RESERVED_PATHS.discard(path)
        raise
    return path



@st.cache_resource
def get_notify_log() -> deque:
    """Hàng đợi thông điệp trạng thái (vd. lỗi lưu ảnh) để hiện lên giao diện."""
    return deque(maxlen=30)


def pop_notify_log() -> list:
    """Lấy và xóa các thông điệp trạng thái mới."""
    log, out = get_notify_log(), []
    while log:
        out.append(log.popleft())
    return out


# ==========================================================================
# 7. LOGIC CẢNH BÁO & LƯU KẾT QUẢ
# ==========================================================================
def is_alert(e: dict, level: str, min_conf: int) -> bool:
    """Sự kiện có đủ nghiêm trọng để cảnh báo không (theo ngưỡng người dùng chọn)."""
    return (
        DANGER_LEVELS.index(e["muc_nguy_hiem"]) >= DANGER_LEVELS.index(level)
        and e["do_tin_cay"] >= min_conf
    )


def compute_asymmetric_ema(prev_ema: float | None, raw_risk: float, beta_up: float = 0.75, beta_down: float = 0.35) -> int:
    """Thuật toán Asymmetric EMA + Hysteresis làm mượt điểm nguy cơ theo thời gian:
    - Khi nguy cơ tăng (raw >= prev): phản ứng nhanh với beta_up = 0.75 để cảnh báo kịp thời.
    - Khi nguy cơ giảm (raw < prev): hạ nhiệt từ từ với beta_down = 0.35 để chống nhấp nháy cảnh báo."""
    raw = float(max(0, min(100, raw_risk)))
    if prev_ema is None:
        return int(round(raw))
    beta = beta_up if raw >= prev_ema else beta_down
    return int(round(beta * raw + (1.0 - beta) * prev_ema))


def record_result(source, frames, result, cfg):
    """Lưu kết quả 1 đoạn. Với mỗi sự kiện đủ ngưỡng: khử trùng lặp IoU, vẽ khung và lưu ảnh.
    Trả về (danh sách sự kiện cảnh báo, danh sách file ảnh đã lưu)."""
    raw_risk = result.get("risk", 0)
    prev_sums = [s for s in st.session_state.summaries if s.get("nguon") == source]
    prev_ema = prev_sums[-1].get("diem_ema", prev_sums[-1].get("diem")) if prev_sums else None
    ema_risk = compute_asymmetric_ema(prev_ema, raw_risk)
    result["risk_ema"] = ema_risk

    st.session_state.summaries.append(
        {"nguon": source, "tu": frames[0].t, "den": frames[-1].t, "tom_tat": result["tom_tat"],
         "diem": raw_risk, "diem_ema": ema_risk}
    )
    for m in result.get("emotions", []):
        st.session_state.emotions.append({"nguon": source, **{k: v for k, v in m.items() if k != "vung"}})
    alerts, saved = [], []
    for e in result["events"]:
        dup = is_duplicate_event(source, e, st.session_state.log)
        st.session_state.log.append({"nguon": source, **e})
        if not is_alert(e, cfg["level"], cfg["min_conf"]):
            continue
        alerts.append(e)
        if dup:
            continue  # sự kiện trùng lặp không gian-thời gian (IoU) với đoạn ngay trước -> không lưu trùng ảnh

        # Chọn đúng khung hình AI chỉ ra; nếu không hợp lệ thì lấy khung gần thời điểm nhất.
        idx = e.get("khung_so")
        if isinstance(idx, int) and 1 <= idx <= len(frames):
            fr = frames[idx - 1]
        else:
            fr = min(frames, key=lambda f: abs(f.t - e["thoi_diem"]))
        fidx = next(i for i, f in enumerate(frames, 1) if f is fr)
        faces = [m for m in result.get("emotions", []) if m.get("khung_so") == fidx]
        try:
            jpeg = draw_alert(fr.b64, e, faces)
        except Exception:  # vẽ lỗi thì dùng ảnh gốc, không làm hỏng luồng chính
            jpeg = base64.b64decode(fr.b64)

        # Giữ ảnh ĐÃ ĐÁNH DẤU để hiển thị ở tab Thống kê và gửi kèm khi hỏi đáp.
        kfs = st.session_state.key_frames
        if not any(k["nguon"] == source and abs(k["t"] - fr.t) < 0.01 and k.get("hanh_vi") == e["hanh_vi"] for k in kfs):
            kfs.append({"nguon": source, "t": fr.t, "hanh_vi": e["hanh_vi"],
                        "b64": base64.standard_b64encode(jpeg).decode()})
            del kfs[:-MAX_KEY_FRAMES]  # giới hạn bộ nhớ

        if cfg["save_on"]:
            try:
                saved.append(save_alert_image(
                    jpeg, cfg["save_dir"], source, e,
                    async_io=(source == "live"), notify_log=cfg["notify_log"]
                ))
            except OSError as ex:
                cfg["notify_log"].append(f"❌ Không lưu được ảnh: {ex.__class__.__name__}")
    for k, cap in (("log", 5000), ("summaries", 2000), ("emotions", 5000)):  # live chạy lâu không phình RAM
        if len(st.session_state[k]) > cap:
            del st.session_state[k][:-cap]
    return alerts, saved


def danger_mask(df: pd.DataFrame):
    """Dòng nào trong bảng được xem là nguy hiểm (dùng cho thống kê)."""
    return (df["nhom"] == "Nguy hiểm") | (df["muc_nguy_hiem"].isin(["Trung bình", "Cao"]))


# ==========================================================================
# 7b. LIVE CAMERA KHÔNG LAG & BỘ LẬP LỊCH ƯU TIÊN HỆ ĐIỀU HÀNH
# ==========================================================================
_CAPTURE_LOCK = threading.Lock()


def open_capture(source: str):
    """Mở webcam/RTSP với thiết lập giảm độ trễ (đệm 1 khung, MJPG, RTSP qua TCP không đệm, có fallback driver)."""
    src = source.strip()
    if not (src.isdigit() or re.match(r"(?i)^(rtsps?|rtmp|https?)://", src)):
        return cv2.VideoCapture()  # chặn đường dẫn tệp cục bộ / scheme lạ (tránh đọc tệp tùy ý hoặc SSRF)
    if src.isdigit():
        idx = int(src)
        if os.name == "nt":
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
            if not cap.isOpened():  # fallback sang Media Foundation / Auto nếu driver không hỗ trợ DirectShow
                cap.release()
                cap = cv2.VideoCapture(idx)
        else:
            cap = cv2.VideoCapture(idx)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))  # YUY2 thường chỉ ~10fps ở 720p
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    else:
        with _CAPTURE_LOCK:
            old = os.environ.get("OPENCV_FFMPEG_CAPTURE_OPTIONS")
            os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay"
            try:
                cap = cv2.VideoCapture(src, cv2.CAP_FFMPEG)
            finally:  # trả lại để không ảnh hưởng việc đọc file video upload
                if old is None:
                    os.environ.pop("OPENCV_FFMPEG_CAPTURE_OPTIONS", None)
                else:
                    os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = old
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap


def get_streamlit_session_id() -> str | None:
    """Lấy session_id của tab trình duyệt hiện tại (None nếu chạy ở chế độ test/bare)."""
    try:
        from streamlit.runtime.scriptrunner_utils.script_run_context import get_script_run_ctx
        ctx = get_script_run_ctx(suppress_warning=True)
        return ctx.session_id if ctx else None
    except Exception:
        return None


def is_streamlit_session_alive(session_id: str | None) -> bool:
    """Kiểm tra tab trình duyệt của phiên này còn đang mở kết nối WebSocket hay đã đóng."""
    if not session_id:
        return True
    try:
        from streamlit.runtime import exists, get_instance
        if exists():
            return bool(get_instance().is_active_session(session_id))
    except Exception:
        pass
    return True


class CameraStream:
    """Luồng nền đọc camera liên tục và chỉ giữ KHUNG MỚI NHẤT -> không bao giờ xem lại khung cũ (hết trễ tích lũy).
    Mở (open_capture), đọc (read) và đóng (release) được thực hiện trên CÙNG MỘT LUỒNG HỆ ĐIỀU HÀNH để tương thích
    tuyệt đối với DirectShow COM Apartment trên Windows, đồng thời tự động ngắt ngay khi tab trình duyệt đóng."""

    def __init__(self, source: str, session_id: str | None = None):
        self.source = source.strip()
        self.session_id = session_id
        self.lock = threading.Lock()
        self.frame, self.stamp = None, 0.0
        self.alive = False
        self.stop_evt = threading.Event()
        self.ready_evt = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="camera_capture", daemon=True)
        self._thread.start()
        self.ready_evt.wait(timeout=5.0)

    def _loop(self):
        cap = open_capture(self.source)
        self.alive = bool(cap is not None and cap.isOpened())
        self.ready_evt.set()
        if not self.alive:
            if cap is not None:
                cap.release()
            return
        fails = 0
        try:
            while not self.stop_evt.is_set():
                if not is_streamlit_session_alive(self.session_id):
                    break  # người dùng đã đóng tab trình duyệt -> thoát ngay để tắt đèn camera
                ok, f = cap.read()
                if not ok:
                    fails += 1
                    if fails > 60:
                        break
                    time.sleep(0.05)
                    continue
                fails = 0
                with self.lock:
                    self.frame, self.stamp = f, time.time()
        finally:
            self.alive = False
            try:
                cap.release()  # giải phóng thiết bị trên đúng luồng đã mở DirectShow
            except Exception:
                pass
            del cap

    def read(self):
        with self.lock:
            return self.frame, self.stamp

    def stop(self):
        self.stop_evt.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=3.0)  # đợi cap.release() hoàn tất trên luồng đọc camera


class AnalysisPipeline:
    """Producer–Consumer kết hợp Lập lịch Hàng đợi Ưu tiên + Aging (OS Priority Scheduling with Aging & Victim Replacement):
    - Mỗi đoạn có điểm ưu tiên động P(t) = MotionScore + AGING_RATE * (now - t_enqueue).
    - Khi luồng thợ (consumer) rảnh: lấy đoạn có P(t) CAO NHẤT ra phân tích trước (Highest Priority First).
    - Khi hàng đợi đầy (len >= maxsize): loại bỏ đoạn có P(t) THẤP NHẤT (Min-Priority Victim Replacement) thay vì
      bỏ mù quáng theo FIFO, đảm bảo đoạn có biến động/hành vi mạnh không bao giờ bị rơi mất."""

    AGING_RATE = 1.5  # cộng thêm 1.5 điểm ưu tiên cho mỗi giây chờ để chống đói tiến trình (Starvation)

    def __init__(self, llm, workers: int = 1, maxsize: int = 3):
        self.llm, self.workers, self.maxsize = llm, workers, maxsize
        self.cv = threading.Condition()
        self.jobs = []  # danh sách [seg, face_on, t_enqueue, motion_score]
        self.done = deque()
        self.active, self.dropped, self._stop = 0, 0, False
        self.threads = [threading.Thread(target=self._worker, name=f"ai_worker-W{i + 1}", daemon=True) for i in range(workers)]
        for t in self.threads:
            t.start()

    @classmethod
    def _priority(cls, item, now: float) -> float:
        return float(item[3]) + cls.AGING_RATE * max(0.0, now - item[2])

    def put(self, seg, face_on: bool) -> bool:
        now = time.time()
        m_score = segment_motion(seg)
        if m_score >= 255.0:
            m_score = 10.0  # chuẩn hóa nếu đoạn chỉ có 1 khung khởi tạo
        new_item = [seg, face_on, now, m_score]
        with self.cv:
            if len(self.jobs) >= self.maxsize:
                # Tìm nạn nhân có độ ưu tiên P(now) thấp nhất trong hàng đợi
                victim_idx = min(range(len(self.jobs)), key=lambda i: self._priority(self.jobs[i], now))
                if m_score < self._priority(self.jobs[victim_idx], now):
                    # Đoạn mới yếu hơn mọi đoạn đang chờ -> bỏ đoạn mới để bảo toàn đoạn quan trọng hơn
                    self.dropped += 1
                    return False
                self.jobs.pop(victim_idx)
                self.dropped += 1
            self.jobs.append(new_item)
            self.cv.notify()
            return True

    def _worker(self):
        while True:
            with self.cv:
                while not self.jobs and not self._stop:
                    self.cv.wait()  # ngủ tới khi có việc, không tốn CPU
                if self._stop:
                    return
                now = time.time()
                # Chọn công việc có độ ưu tiên P(now) cao nhất (Priority Scheduling + Aging)
                best_idx = max(range(len(self.jobs)), key=lambda i: self._priority(self.jobs[i], now))
                seg, face_on, t0, _ = self.jobs.pop(best_idx)
                self.active += 1
            try:
                out = analyze_segment(self.llm, seg, face_on)
            except Exception as ex:  # lỗi trả về luồng chính xử lý, thợ không chết
                out = ex
            with self.cv:
                self.active -= 1
                self.done.append((seg, out, t0))

    def poll(self):
        with self.cv:
            items = list(self.done)
            self.done.clear()
        return items

    def load(self) -> int:
        with self.cv:
            return len(self.jobs) + self.active

    def stats(self) -> dict:
        with self.cv:
            return {"queued": len(self.jobs), "active": self.active, "dropped": self.dropped, "maxsize": self.maxsize}

    def stop(self):
        with self.cv:
            self._stop = True
            self.jobs.clear()
            self.cv.notify_all()
        for t in self.threads:
            if t.is_alive():
                t.join(timeout=0.4)


def make_preview(frame, width: int = 640, alarm: bool = False):
    """Thu nhỏ khung xem trước (giữ tỉ lệ) để đẩy lên trình duyệt nhẹ; viền đỏ khi đang có cảnh báo."""
    h, w = frame.shape[:2]
    img = cv2.resize(frame, (width, max(1, int(h * width / w))), interpolation=cv2.INTER_AREA) if w > width else frame.copy()
    if alarm:
        cv2.rectangle(img, (0, 0), (img.shape[1] - 1, img.shape[0] - 1), (0, 0, 255), 6)
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


# ==========================================================================
# 8. GIAO DIỆN
# ==========================================================================
st.set_page_config(page_title="Nhận diện hành vi nguy hiểm", page_icon="🛡️", layout="wide",
                   initial_sidebar_state="expanded")  # mở sẵn thanh bên để thấy ô nhập API key
from theme import CSS, HERO, BRAND, usage_html, status_css, sys_html
st.markdown(CSS, unsafe_allow_html=True)
status_slot = st.empty()  # chỗ giữ CSS trạng thái linh vật; cập nhật được cả khi đang chạy camera


def refresh_mascot():
    """Tính lại số cảnh báo và cập nhật linh vật (gọi sau mỗi lần ghi nhận kết quả mới)."""
    df_cur = pd.DataFrame(st.session_state.log)
    status_slot.markdown(status_css(0 if df_cur.empty else int(danger_mask(df_cur).sum())), unsafe_allow_html=True)

# Khởi tạo bộ nhớ phiên làm việc.
for key, default in [("log", []), ("summaries", []), ("key_frames", []), ("chat", []), ("emotions", [])]:
    st.session_state.setdefault(key, default)

# ----- Khóa API: tự nạp từ biến môi trường / secrets.toml / tệp đã lưu (Google cấp khóa, app không thể tự sinh) -----
_KEY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gemini_key")


def _auto_key():
    names = ("GEMINI_API_KEY", "GOOGLE_API_KEY")
    for n in names:
        if os.getenv(n):
            return os.getenv(n).strip(), "biến môi trường"
    try:
        for n in names:
            if st.secrets.get(n):
                return str(st.secrets[n]).strip(), "secrets.toml"
    except Exception:
        pass
    try:
        with open(_KEY_FILE, encoding="utf-8") as f:
            v = f.read().strip()
        if v:
            return v, "khóa đã ghi nhớ"
    except OSError:
        pass
    return "", ""


_auto, _auto_src = _auto_key()

# ----- Thanh bên: cấu hình -----
with st.sidebar:
    st.markdown(BRAND, unsafe_allow_html=True)
    st.header("⚙️ Cấu hình")
    st.text_input(
        "🔑 Khóa API Gemini",
        type="password",
        key="gemini_key",
        value=_auto,
        help="Lấy miễn phí ở Google AI Studio (aistudio.google.com) → Lấy khóa API. Hoặc đặt biến môi trường GEMINI_API_KEY.",
    )
    _typed = (st.session_state.get("gemini_key") or "").strip()
    if _typed and _typed == _auto:
        st.caption(f"✅ Đã tự nạp khóa từ {_auto_src}")
    elif not _typed:
        st.link_button("🔑 Lấy khóa API miễn phí", "https://aistudio.google.com/apikey", use_container_width=True)
    _remember = st.checkbox("💾 Ghi nhớ khóa trên máy này", value=bool(_auto_src == "khóa đã ghi nhớ"),
                   help="Lưu khóa vào tệp .gemini_key cạnh app.py để lần sau mở web tự nạp. Chỉ bật trên máy cá nhân.")
    if _remember:
        if _typed and _typed != _auto:
            try:
                with open(_KEY_FILE, "w", encoding="utf-8") as f:
                    f.write(_typed)
                os.chmod(_KEY_FILE, 0o600)
            except OSError:
                st.caption("⚠️ Không ghi được tệp khóa.")
    elif os.path.exists(_KEY_FILE):
        try:
            os.remove(_KEY_FILE)  # bỏ chọn = quên khóa đã lưu
        except OSError:
            pass
    preset = st.selectbox("Mô hình Gemini", GEMINI_MODELS, index=0)
    custom_model = st.text_input("Hoặc gõ tên mô hình khác", "", placeholder="vd: gemini-3.5-flash-lite",
                                 help="Nếu mô hình mặc định báo lỗi 404 hoặc hết hạn mức, nhập tên mô hình trong Google AI Studio vào đây.")
    model = custom_model.strip() or preset
    rpm = st.slider("Giới hạn yêu cầu / phút", 2, 30, 5,
                    help="Gói miễn phí thường chỉ khoảng 5-15 yêu cầu/phút. App tự giãn cách để không vượt.")

    st.text_input("🔁 Khóa API phụ (Round-Robin)", type="password", key="gemini_extra_keys",
                  help="Dán thêm khóa, cách nhau dấu phẩy. Mỗi khóa có hạn mức riêng nên tổng yêu cầu/phút nhân lên, ít bị lỗi 429 và có thêm luồng thợ cho camera trực tiếp.")
    st.subheader("🎞️ Lấy khung hình")
    interval = st.slider("Lấy 1 khung hình mỗi (giây)", 0.5, 5.0, 1.0, 0.5)
    per_call = st.slider("Số khung hình mỗi lần phân tích", 2, 8, 4)
    max_frames = st.slider("Tối đa khung hình / video", 8, 120, 40)

    face_on = st.checkbox("😀 Phân tích biểu cảm khuôn mặt", value=True,
                          help="AI ước đoán cảm xúc từ nét mặt (không nhận dạng danh tính). Tốn thêm token; "
                               "mặt nhỏ/mờ sẽ được báo 'Không rõ'.")
    fast_on = st.checkbox("⚡ Chế độ nhanh", value=True, key="fast_mode",
                          help="Tắt 'suy nghĩ sâu' của Gemini và gửi sớm khi camera có chuyển động mạnh -> phản hồi nhanh hơn, "
                               "đổi lại có thể kém chính xác một chút ở cảnh phức tạp.")
    max_side = 960 if face_on else 768  # cạnh dài ảnh gửi AI: lớn hơn để thấy mặt rõ hơn

    st.subheader("💡 Tiết kiệm chi phí")
    use_gate = st.checkbox("Bỏ qua đoạn cảnh tĩnh", value=True,
                           help="So sánh chuyển động bằng OpenCV, đoạn không thay đổi sẽ không gọi AI.")
    motion_thr = st.slider("Ngưỡng chuyển động", 0.5, 15.0, 2.0, 0.5,
                           help="Càng thấp càng nhạy (ít bỏ sót nhưng tốn hơn).")
    workers = st.slider("Số luồng phân tích song song (video)", 1, 5, 3)

    st.subheader("🚨 Cảnh báo")
    alert_level = st.select_slider("Cảnh báo từ mức", DANGER_LEVELS[1:], value="Trung bình")
    min_conf = st.slider("Độ tin cậy tối thiểu (%)", 0, 100, 50, 5)

    st.subheader("💾 Lưu ảnh cảnh báo")
    save_on = st.checkbox("Lưu ảnh cảnh báo (có khung đánh dấu)", value=True)
    save_dir = st.text_input("Thư mục lưu ảnh", "alerts")
    st.caption("🔒 Khung hình được gửi tới Google Gemini để phân tích. Chỉ dùng với video bạn có quyền xử lý.")
    if st.button("🗑️ Xóa toàn bộ dữ liệu"):
        for k in ("log", "summaries", "key_frames", "chat", "emotions"):
            st.session_state[k] = []
        st.rerun()

with st.sidebar:
    _k = (st.session_state.get("gemini_key") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    usage_slot = st.empty()
    if _k:
        usage_slot.markdown(usage_html(_make_llm(_all_keys(_k), model, rpm)), unsafe_allow_html=True)


def _sys_panel():
    st.markdown(sys_html(), unsafe_allow_html=True)


if hasattr(st, "fragment"):  # Streamlit >= 1.37: tự làm mới bảng mỗi 3 giây, không chạy lại cả trang
    _sys_panel = st.fragment(run_every=3)(_sys_panel)
with st.sidebar:
    sys_slot = st.empty()
    with sys_slot.container():
        _sys_panel()

# Gom toàn bộ cấu hình vào 1 dict để truyền cho record_result.
cfg = {
    "level": alert_level, "min_conf": min_conf,
    "save_on": save_on, "save_dir": save_dir.strip() or "alerts",
    "notify_log": get_notify_log(),
}

st.markdown(HERO, unsafe_allow_html=True)
tab_video, tab_stats, tab_qa, tab_live = st.tabs(
    ["📁 Phân tích video", "📊 Thống kê", "💬 Hỏi đáp AI", "📷 Camera trực tiếp"]
)

# ------------------------- Tab 1: phân tích video -------------------------
with tab_video:
    up = st.file_uploader("Tải lên video ngắn", type=["mp4", "mov", "avi", "mkv", "webm"])
    if up:
        vcol, icol = st.columns([3, 2])
        vcol.video(up)
        icol.caption(f"📄 {up.name} · {up.size / 1e6:.1f} MB")
        if icol.button("▶️ Bắt đầu phân tích", type="primary"):
            llm = get_llm(model, rpm)
            # Xóa kết quả video cũ (giữ nguyên dữ liệu live).
            for k in ("log", "summaries", "key_frames", "emotions"):
                st.session_state[k] = [r for r in st.session_state[k] if r["nguon"] != "video"]

            # Ghi video tạm ra đĩa vì OpenCV cần đường dẫn file.
            suffix = os.path.splitext(up.name)[1] or ".mp4"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(up.getbuffer())
                path = tmp.name
            try:
                try:
                    with st.spinner("Đang trích xuất khung hình..."):
                        frames, duration = extract_frames(path, interval, max_frames, max_side)
                except RuntimeError as ex:
                    st.error(f"Không đọc được video: {ex}")
                    st.stop()
                if not frames:
                    st.error("Không đọc được khung hình nào từ video.")
                    st.stop()

                # Chia thành các đoạn, rồi lọc bỏ đoạn cảnh tĩnh (vẫn ghi nhận mốc tĩnh để hiển thị đầy đủ dòng thời gian).
                segments = [frames[i : i + per_call] for i in range(0, len(frames), per_call)]
                todo, streak = [], 0
                for seg in segments:
                    if should_analyze(seg, use_gate, motion_thr, streak):
                        todo.append(seg)
                        streak = 0
                    else:
                        streak += 1
                        st.session_state.summaries.append(
                            {"nguon": "video", "tu": seg[0].t, "den": seg[-1].t,
                             "tom_tat": "Cảnh tĩnh (bỏ qua để tiết kiệm lượt gọi AI).", "trang_thai": "tinh"}
                        )
                skipped = len(segments) - len(todo)
                st.info(
                    f"Video dài ~{fmt_time(duration)}, lấy {len(frames)} khung hình, "
                    f"{len(segments)} đoạn (bỏ qua {skipped} đoạn tĩnh)."
                )

                # Phân tích song song; ghi kết quả ở luồng chính (an toàn với Streamlit).
                n_alerts, n_saved, n_err, last_err = 0, 0, 0, ""
                vcfg = dict(cfg)
                if not todo:
                    st.info("Toàn bộ video đều là cảnh tĩnh dưới ngưỡng chuyển động nên không cần gọi AI.")
                else:
                    bar = st.progress(0.0, text="Đang phân tích...")
                    with ThreadPoolExecutor(max_workers=workers) as pool:
                        futs = {pool.submit(analyze_segment, llm, s, face_on): s for s in todo}
                        for i, fut in enumerate(as_completed(futs), 1):
                            seg_cur = futs[fut]
                            try:
                                al, sv = record_result("video", seg_cur, fut.result(), vcfg)
                                n_alerts += len(al)
                                n_saved += len(sv)
                            except Exception as ex:  # một đoạn lỗi không làm hỏng cả video; ghi nhận vào diễn biến
                                n_err, last_err = n_err + 1, str(ex)
                                st.session_state.summaries.append(
                                    {"nguon": "video", "tu": seg_cur[0].t, "den": seg_cur[-1].t,
                                     "tom_tat": f"Lỗi gọi AI ở đoạn này: {ex}", "trang_thai": "loi"}
                                )
                                st.warning(f"Một đoạn lỗi ({fmt_time(seg_cur[0].t)}–{fmt_time(seg_cur[-1].t)}): {ex}")
                            bar.progress(i / len(todo), text=f"Đã phân tích {i}/{len(todo)} đoạn")
                            usage_slot.markdown(usage_html(llm), unsafe_allow_html=True)
                # Tính lại chuỗi EMA theo đúng thứ tự thời gian của các đoạn video thành công
                v_sums = sorted(
                    (s for s in st.session_state.summaries if s["nguon"] == "video" and s.get("trang_thai", "ok") == "ok"),
                    key=lambda s: s["tu"],
                )
                ema_cur = None
                for s in v_sums:
                    ema_cur = compute_asymmetric_ema(ema_cur, s.get("diem", 0))
                    s["diem_ema"] = ema_cur
                if not todo:
                    pass
                elif todo and n_err == len(todo):
                    st.error(f"❌ Phân tích thất bại ở cả {n_err} đoạn nên CHƯA có kết quả đáng tin cậy "
                             f"(không có nghĩa là video an toàn). Lỗi cuối: {last_err}")
                elif n_alerts:
                    if n_err:
                        st.warning(f"⚠️ {n_err}/{len(todo)} đoạn bị lỗi nên kết quả có thể thiếu.")
                    st.error(f"🚨 Phát hiện {n_alerts} cảnh báo (đã lưu {n_saved} ảnh vào '{cfg['save_dir']}'). "
                             "Xem tab 📊 Thống kê.")
                    for msg in pop_notify_log():
                        st.caption(msg)
                elif n_err:
                    st.warning(f"⚠️ {n_err}/{len(todo)} đoạn bị lỗi, các đoạn còn lại không có cảnh báo. Có thể thử lại.")
                else:
                    st.success("Xong! Không có cảnh báo nào. Xem tab 📊 Thống kê và 💬 Hỏi đáp AI.")
            finally:
                try:
                    os.unlink(path)  # luôn xóa file tạm an toàn
                except OSError:
                    pass

    # Diễn biến từng đoạn (sắp theo thời gian vì các đoạn hoàn thành không theo thứ tự).
    vids = sorted((s for s in st.session_state.summaries if s["nguon"] == "video"), key=lambda s: s["tu"])
    if vids:
        st.subheader("Diễn biến theo đoạn")
        for s in vids:
            st_flag = s.get("trang_thai", "ok")
            if st_flag == "tinh":
                st.markdown(f"**{fmt_time(s['tu'])} – {fmt_time(s['den'])}** · 😴 *Cảnh tĩnh*: {s['tom_tat']}")
            elif st_flag == "loi":
                st.markdown(f"**{fmt_time(s['tu'])} – {fmt_time(s['den'])}** · ❌ *Thất bại*: {s['tom_tat']}")
            else:
                ema_txt = f" (EMA: {s['diem_ema']})" if "diem_ema" in s and s["diem_ema"] != s.get("diem", 0) else ""
                st.markdown(f"**{fmt_time(s['tu'])} – {fmt_time(s['den'])}** · ⚠️ {s.get('diem', 0)}/100{ema_txt}: {s['tom_tat']}")

# ------------------------- Tab 2: thống kê -------------------------
with tab_stats:
    df = pd.DataFrame(st.session_state.log)
    if df.empty:
        st.info("Chưa có dữ liệu. Hãy phân tích video hoặc bật camera trực tiếp trước.")
    else:
        mask = danger_mask(df)
        top = max(df["muc_nguy_hiem"], key=DANGER_LEVELS.index)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Tổng số hành vi", len(df))
        c2.metric("Số hành vi nguy hiểm", int(mask.sum()))
        c3.metric("Mức nguy hiểm cao nhất", top)
        c4.metric("Số loại hành vi", df["hanh_vi"].nunique())

        left, right = st.columns(2)
        with left:
            st.subheader("Theo nhóm")
            st.bar_chart(df["nhom"].value_counts())
        with right:
            st.subheader("Theo hành vi")
            st.bar_chart(df["hanh_vi"].value_counts().head(10))

        st.subheader("Mức độ nguy hiểm")
        st.bar_chart(df["muc_nguy_hiem"].value_counts().reindex(DANGER_LEVELS).fillna(0))

        st.subheader("Dòng thời gian")
        only_danger = st.checkbox("Chỉ hiện hành vi nguy hiểm")
        view = (df[mask] if only_danger else df).sort_values("thoi_diem").copy()
        view["thời điểm"] = view["thoi_diem"].map(fmt_time)
        show_df(
            view[["nguon", "thời điểm", "hanh_vi", "nhom", "loai_nguy_hiem", "muc_nguy_hiem", "do_tin_cay", "mo_ta"]].rename(
                columns={"nguon": "nguồn", "hanh_vi": "hành vi", "nhom": "nhóm", "loai_nguy_hiem": "loại nguy hiểm",
                         "muc_nguy_hiem": "mức nguy hiểm", "do_tin_cay": "tin cậy %", "mo_ta": "mô tả"}
            )
        )
        d1, d2 = st.columns(2)
        d1.download_button("⬇️ Tải CSV", df.to_csv(index=False).encode("utf-8-sig"), "hanh_vi.csv", "text/csv")
        d2.download_button(
            "⬇️ Tải JSON (kèm tóm tắt)",
            json.dumps({"summaries": st.session_state.summaries, "events": st.session_state.log,
                        "emotions": st.session_state.emotions},
                       ensure_ascii=False, indent=2).encode("utf-8"),
            "hanh_vi.json",
            "application/json",
        )

        edf = pd.DataFrame(st.session_state.emotions)
        sdf = pd.DataFrame([s for s in st.session_state.summaries if s.get("trang_thai", "ok") == "ok" and "diem" in s])
        if not sdf.empty:
            st.subheader("Điểm nguy cơ theo thời gian (Thô & Làm mượt Asymmetric EMA)")
            for src_name, sdf_grp in sdf.groupby("nguon"):
                if sdf["nguon"].nunique() > 1:
                    st.caption(f"Nguồn: **{src_name}**")
                chart_df = sdf_grp.sort_values("tu").copy()
                if "diem_ema" not in chart_df.columns:
                    chart_df["diem_ema"] = chart_df["diem"]
                chart_df = chart_df.groupby("tu", as_index=True)[["diem", "diem_ema"]].max().rename(
                    columns={"diem": "Điểm tức thời", "diem_ema": "Điểm EMA (Hysteresis)"}
                )
                st.line_chart(chart_df)
        if not edf.empty:
            st.subheader("😀 Biểu cảm khuôn mặt (ước đoán)")
            known = edf[edf["cam_xuc"] != "Không rõ"]
            e1, e2 = st.columns(2)
            e1.bar_chart(known["cam_xuc"].value_counts() if not known.empty else edf["cam_xuc"].value_counts())
            e2.metric("Lượt nhận diện mặt rõ", f"{len(known)}/{len(edf)}")
            if not known.empty:
                e2.metric("Biểu cảm nổi bật", f"{EMO_ICON[known['cam_xuc'].mode()[0]]} {known['cam_xuc'].mode()[0]}")
            ev = edf.sort_values("thoi_diem").copy()
            ev["thời điểm"] = ev["thoi_diem"].map(fmt_time)
            show_df(ev[["nguon", "thời điểm", "doi_tuong", "cam_xuc", "cuong_do", "do_tin_cay", "dau_hieu"]].rename(
                columns={"nguon": "nguồn", "doi_tuong": "đối tượng", "cam_xuc": "cảm xúc",
                         "cuong_do": "cường độ %", "do_tin_cay": "tin cậy %", "dau_hieu": "dấu hiệu nét mặt"}))
            st.download_button("⬇️ Tải CSV biểu cảm", edf.to_csv(index=False).encode("utf-8-sig"), "bieu_cam.csv", "text/csv")
            st.caption("Cảm xúc suy ra từ nét mặt chỉ là ước đoán, dễ sai khi mặt mờ/nhỏ; không dùng làm căn cứ duy nhất.")

        if st.session_state.key_frames:
            st.subheader("⚠️ Khung hình cảnh báo")
            cols = st.columns(4)
            for i, kf in enumerate(st.session_state.key_frames[-8:]):
                cols[i % 4].image(
                    base64.b64decode(kf["b64"]),
                    caption=f"{kf['nguon']} – {fmt_time(kf['t'])} – {kf.get('hanh_vi', '')}",
                )

# ------------------------- Tab 3: hỏi đáp AI -------------------------
with tab_qa:
    st.caption("AI trả lời dựa trên nhật ký hành vi đã nhận diện (và khung hình cảnh báo nếu có).")
    q1, q2, q3, q4 = st.columns(4)
    quick = None  # câu hỏi mẫu được bấm
    if q1.button("Có hành vi nguy hiểm nào không?"):
        quick = "Video/live này có hành vi nguy hiểm nào không?"
    if q2.button("Có dấu hiệu nguy hiểm nào không?"):
        quick = "Có dấu hiệu nguy hiểm nào xảy ra trong đoạn video này không?"
    if q3.button("Tóm tắt toàn bộ"):
        quick = "Hãy tóm tắt những gì xảy ra trong video/live này."

    if q4.button("Biểu cảm mọi người ra sao?"):
        quick = "Biểu cảm khuôn mặt của những người trong video/live này như thế nào? Có ai sợ hãi, giận dữ hay đau đớn không?"

    for m in st.session_state.chat:  # hiển thị lịch sử chat
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    question = st.chat_input("Đặt câu hỏi về video...") or quick
    if question:
        if not st.session_state.log and not st.session_state.summaries:
            st.warning("Chưa có dữ liệu để hỏi. Hãy phân tích video hoặc bật camera trực tiếp trước.")
        else:
            history = list(st.session_state.chat)  # lịch sử TRƯỚC câu hỏi hiện tại
            st.session_state.chat.append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.markdown(question)
            with st.chat_message("assistant"):
                with st.spinner("Đang suy nghĩ..."):
                    try:
                        llm_qa = get_llm(model, rpm)
                        answer = ask_ai(llm_qa, question, history)
                        usage_slot.markdown(usage_html(llm_qa), unsafe_allow_html=True)
                    except Exception as ex:
                        answer = f"Lỗi: {ex}"
                st.markdown(answer)
            st.session_state.chat.append({"role": "assistant", "content": answer})

# ------------------------- Tab 4: live camera (đặt cuối vì có vòng lặp vô hạn) -------------------------
with tab_live:
    st.caption(
        "Chạy trên máy của bạn (webcam hoặc link RTSP/IP camera). "
        "Bỏ tick để dừng, rồi sang tab Thống kê / Hỏi đáp để xem kết quả."
    )
    c1, c2, c3 = st.columns(3)
    source_txt = c1.text_input("Nguồn camera", "0", help="0 = webcam mặc định, hoặc rtsp://... / http://...")
    gap = c2.slider("Khoảng cách giữa các khung hình (giây)", 0.5, 3.0, 1.0, 0.5)
    fps_prev = c3.slider("FPS xem trước", 4, 20, 10, help="Thấp hơn = nhẹ hơn cho trình duyệt. 8-12 là mượt mà không lag.")
    run = st.checkbox("🔴 Bật camera trực tiếp")

    col_v, col_i = st.columns([3, 2])
    view = col_v.empty()
    with col_i:
        risk_box, alert, status, emo_box, notes = st.empty(), st.empty(), st.empty(), st.empty(), st.empty()
    recent = st.empty()

    # Đảm bảo dừng luồng camera cũ (nếu có từ lượt rerun trước) trước khi mở thiết bị mới
    prev_stream = st.session_state.pop("_active_stream", None)
    if prev_stream is not None:
        prev_stream.stop()

    if run:
        llm = get_llm(model, rpm)
        if not st.session_state.get("live_active"):  # phiên mới -> làm sạch; rerun giữa chừng -> giữ nguyên dữ liệu
            for k in ("log", "summaries", "key_frames", "emotions"):
                st.session_state[k] = [r for r in st.session_state[k] if r["nguon"] != "live"]
        st.session_state.live_active = True

        session_id = get_streamlit_session_id()
        stream = CameraStream(source_txt, session_id=session_id)
        st.session_state["_active_stream"] = stream
        t0 = time.time()
        while stream.alive and stream.frame is None and time.time() - t0 < 6:
            if not is_streamlit_session_alive(session_id):
                break
            time.sleep(0.05)  # đợi khung đầu tiên
        if stream.frame is None:
            st.error("Không mở được camera. Kiểm tra nguồn hoặc quyền truy cập camera.")
            st.session_state.live_active = False
            st.session_state.pop("_active_stream", None)
            stream.stop()
        else:
            pipe = AnalysisPipeline(llm, workers=max(1, min(3, llm.n_keys)))  # phân tích nền: vòng lặp xem trước không bao giờ bị chặn
            t_start, recent_events = time.time(), []
            prev_gray, streak = None, 0
            seg, seg_dirty = [], False
            last_sample, last_preview, last_sys, alarm_until, last_stamp = 0.0, 0.0, 0.0, 0.0, 0.0
            try:
                while True:
                    if not is_streamlit_session_alive(session_id):
                        break  # tự thoát ngay lập tức khi người dùng đóng tab trình duyệt
                    now = time.time()
                    frame, stamp = stream.read()
                    if frame is None or (not stream.alive and stamp == last_stamp):
                        status.error("Camera không trả về hình ảnh.")
                        break

                    # 1) Xem trước: chỉ khung mới nhất, giới hạn FPS, thu nhỏ -> mượt, không dồn hàng đợi.
                    if stamp != last_stamp and now - last_preview >= 1.0 / fps_prev:
                        view.image(make_preview(frame, alarm=now < alarm_until), channels="RGB", output_format="JPEG")
                        last_preview, last_stamp = now, stamp

                    # 1b) Cập nhật bảng trạng thái hệ thống & token ở Sidebar mỗi 3 giây ngay trong vòng lặp live.
                    if now - last_sys >= 3.0:
                        last_sys = now
                        sys_slot.markdown(sys_html(pipe.stats()), unsafe_allow_html=True)
                        usage_slot.markdown(usage_html(llm), unsafe_allow_html=True)

                    # 2) Lấy mẫu 1 khung mỗi `eff_gap` giây (có Adaptive Backpressure khi hàng đợi đầy).
                    eff_gap = gap * (1.5 if pipe.load() >= pipe.workers + pipe.maxsize else 1.0)
                    if now - last_sample >= eff_gap:
                        last_sample = now
                        if float(frame[::8, ::8].mean()) < DARK_MEAN:
                            status.caption("🌑 Khung quá tối, bỏ qua (tiết kiệm lượt gọi AI).")
                        else:
                            fr, prev_gray = make_frame(now - t_start, frame, prev_gray, max_side)
                            seg.append(fr)
                            seg = seg[-per_call:]  # cửa sổ trượt: luôn giữ các khung MỚI nhất
                            seg_dirty = True

                    # 3) Nhận kết quả phân tích nền (ghi st.session_state ở luồng chính).
                    for fut_seg, out, fut_t0 in pipe.poll():
                        try:
                            if isinstance(out, Exception):
                                raise out
                            res = out
                            alerts, saved = record_result("live", fut_seg, res, cfg)
                            refresh_mascot()
                            usage_slot.markdown(usage_html(llm), unsafe_allow_html=True)
                            recent_events = (res["events"] + recent_events)[:8]
                            ema_val = res.get("risk_ema", res["risk"])
                            risk_box.progress(
                                ema_val / 100,
                                text=f"Điểm nguy cơ: {res['risk']}/100 · Làm mượt EMA: {ema_val}/100"
                            )
                            if alerts:
                                alarm_until = time.time() + 6
                                alert.error("🚨 CẢNH BÁO: " + "; ".join(
                                    f"{e['hanh_vi']} [{e['muc_nguy_hiem']}, {e['do_tin_cay']}%] ({e['mo_ta']})" for e in alerts))
                            else:
                                alert.success("Bình thường")
                            seen = [m for m in res["emotions"] if m["cam_xuc"] != "Không rõ"]
                            emo_box.markdown("  \n".join(
                                f"{EMO_ICON[m['cam_xuc']]} {m['doi_tuong']}: **{m['cam_xuc']}** ({m['cuong_do']}%)" for m in seen)
                                if seen else ("😶 Chưa thấy rõ khuôn mặt" if face_on else ""))
                            status.caption(f"⏱ {time.time() - fut_t0:.1f}s · {res['tom_tat']}")
                            msgs = ([f"💾 Đã lưu {len(saved)} ảnh vào '{cfg['save_dir']}'"] if saved else []) + pop_notify_log()
                            if msgs:
                                notes.caption(" · ".join(msgs))
                            if recent_events:
                                show_df(pd.DataFrame(recent_events), recent)
                        except Exception as ex:
                            status.warning(f"Lỗi phân tích: {ex}")

                    # 4) Đủ khung mới -> lọc tĩnh bằng Grid Motion 8x6 và đẩy vào Hàng đợi Ưu tiên (Priority Queue + Aging).
                    if seg_dirty and (len(seg) >= per_call or early_trigger(seg, motion_thr, fast_on)):
                        if not should_analyze(seg, use_gate, motion_thr, streak):
                            streak += 1
                            seg, seg_dirty = [], False
                            status.caption("😴 Cảnh tĩnh (Grid Motion 8×6), bỏ qua đoạn này.")
                        else:
                            streak = 0
                            accepted = pipe.put(list(seg), face_on)
                            seg, seg_dirty = [], False
                            if not accepted:
                                status.caption("⏳ Hàng đợi đầy & ưu tiên thấp hơn các đoạn đang chờ, giữ lại đoạn mạnh hơn.")
                            elif llm.ready():
                                status.info("🔎 Đang phân tích (xem trước vẫn chạy bình thường)...")
                            else:
                                status.caption(f"📥 Đã xếp vào hàng đợi ưu tiên OS (chờ ~{llm.min_wait():.1f}s hạn mức phút)...")

                    time.sleep(0.01)
            finally:
                stream.stop()  # ưu tiên dừng và giải phóng phần cứng camera trước tiên
                pipe.stop()
                try:
                    st.session_state.pop("_active_stream", None)
                    get_alert_writer().flush(timeout=1.0)
                except BaseException:
                    pass
    else:
        st.session_state.live_active = False

# ----- Linh vật phản ứng theo số cảnh báo (chỉ đổi CSS, không ảnh hưởng logic) -----
refresh_mascot()
