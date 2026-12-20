# Nhận diện hành vi nguy hiểm trong video / camera trực tiếp (bản nâng cấp)

## Cài đặt (làm 1 lần)

Cần Python 3.9+ (khuyên dùng Python 3.12 trong môi trường ảo `.venv` trên Windows).

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

## Chạy

```powershell
.\.venv\Scripts\streamlit.exe run app.py
```

*(Hoặc kích hoạt `.venv\Scripts\Activate.ps1` rồi chạy `streamlit run app.py`.)*

### Cấu trúc thư mục
```text
AI-vision/
├── app.py                   # Ứng dụng chính (OpenCV, đa luồng OS, Gemini API, giao diện 4 tab)
├── theme.py                 # Giao diện tối & giám sát CPU/RAM/Ổ đĩa/Hàng đợi (psutil, cgroup)
├── requirements.txt         # Thư viện phụ thuộc
├── README.md                # Hướng dẫn cài đặt và sử dụng
└── .streamlit/config.toml   # Cấu hình nền tối Streamlit
```

> **Bảo mật:** Không bao giờ commit hoặc gửi kèm tệp `.gemini_key` (đã được chặn trong `.gitignore`).

Mở app rồi dán Gemini API key vào thanh bên trái (hoặc đặt biến môi trường `GEMINI_API_KEY`).

## Cách dùng

1. **📁 Phân tích video**: tải video ngắn (30 giây – 2 phút là hợp lý) → bấm *Bắt đầu phân tích*.
2. **📊 Thống kê**: xem số lượng hành vi theo nhóm (Nguy hiểm / Thể thao / Làm việc / Sinh hoạt / Khác),
   mức nguy hiểm, dòng thời gian, khung hình cảnh báo; tải CSV.
3. **💬 Hỏi đáp AI**: bấm câu hỏi mẫu hoặc tự hỏi, ví dụ
   *"Video này có hành vi nguy hiểm nào không?"*. AI trả lời kèm mốc thời gian.
4. **📷 Camera trực tiếp**: nhập `0` (webcam) hoặc link RTSP → tick *Bật camera trực tiếp*.
   Cứ vài giây app phân tích một lần và hiện cảnh báo đỏ khi thấy hành vi nguy hiểm.
   Bỏ tick để dừng, rồi xem Thống kê / Hỏi đáp cho phần live.

## Mẹo

- Muốn nhẹ và nhanh (nhất là live): chọn mô hình Flash-Lite, giảm số khung hình mỗi lần.
- Muốn chính xác hơn: chọn mô hình lớn hơn, lấy khung hình dày hơn (0.5 giây).
- Video dài sẽ tự giãn khoảng cách lấy khung hình để không vượt "Tối đa khung hình / video".
- Camera trực tiếp chỉ chạy khi bạn chạy app trên máy có camera (không dùng được trên server từ xa).

## Tính năng nâng cấp

- **Lọc cảnh tĩnh** (OpenCV): đoạn không chuyển động sẽ không gọi AI, tiết kiệm chi phí. Cứ 4 đoạn tĩnh liên tiếp vẫn kiểm tra lại 1 lần để không bỏ sót (vd. người ngã nằm yên, khói).
- **Phân tích song song** nhiều đoạn video (chỉnh số luồng ở thanh bên).
- **Độ tin cậy** cho từng hành vi; chỉnh *ngưỡng cảnh báo* và *độ tin cậy tối thiểu* để giảm báo động giả.
- **Khung hình bằng chứng** lấy đúng thời điểm nguy hiểm; **hỏi đáp nhớ ngữ cảnh**; xuất **CSV + JSON**.

## Gemini miễn phí (không cần thẻ)

1. Vào Google AI Studio (aistudio.google.com), đăng nhập Google, bấm **Get API key** để tạo key.
2. Chạy app, ở thanh bên dán key (hoặc đặt biến môi trường `GEMINI_API_KEY`).
3. Chọn mô hình. Dòng đầu là Flash-Lite (nhẹ nhất, hợp gói miễn phí). Nếu báo lỗi 404 hoặc hết hạn mức, gõ tên mô hình khác vào ô "Hoặc gõ tên mô hình khác" (xem tên đúng trong AI Studio).
4. Gói miễn phí chỉ cho vài yêu cầu mỗi phút và vài trăm đến ~1.000 yêu cầu mỗi ngày (con số thay đổi theo thời gian/tài khoản). App tự giãn cách theo ô "Giới hạn yêu cầu / phút". Camera trực tiếp sẽ đưa đoạn vào **hàng đợi ưu tiên (Priority Queue + Aging)** và tự thay thế đoạn ít chuyển động hơn khi hàng đợi đầy; để tiết kiệm và giảm dồn hàng đợi, hãy tăng "Giới hạn yêu cầu / phút", tăng "Khoảng cách giữa các khung hình" và bật "Bỏ qua đoạn cảnh tĩnh".
5. Gói miễn phí: Google có thể dùng dữ liệu bạn gửi để cải thiện sản phẩm, đừng gửi hình riêng tư/nhạy cảm.
6. Bộ lọc an toàn của Gemini đã được nới (BLOCK_ONLY_HIGH) để không chặn cảnh bạo lực cần phát hiện; vẫn có thể có đoạn bị chặn và bị báo lỗi.

## Lưu ảnh và khung đánh dấu

- **Khung đánh dấu**: AI trả thêm vùng (`vung`) quanh người/vật nguy hiểm; app vẽ khung màu theo mức (vàng/cam/đỏ) kèm nhãn mức - độ tin cậy - thời điểm. Hộp chỉ là ước lượng gần đúng.
- **Lưu ảnh**: mỗi cảnh báo được lưu vào thư mục `alerts/` (đổi ở thanh bên), tên file dạng `20260930_125716_live_01m15s_danh-nhau.jpg`.

## Lưu ý

- Khung hình được gửi tới Google Gemini API; chỉ dùng với video bạn có quyền xử lý.
- Kết quả AI chỉ mang tính hỗ trợ, cần người xác nhận trước khi hành động (đặc biệt với cảnh báo bạo lực).
- Ngưỡng chuyển động mặc định 2.0; camera nhiễu nhiều thì tăng lên, muốn nhạy hơn thì giảm xuống.

## Cập nhật mới

- **Tỉ lệ khung hình**: video tải lên hiển thị cạnh bảng điều khiển (cột 3:2), tối đa cao 460px, giữ đúng tỉ lệ; camera trực tiếp xem trước 640px.
- **18 loại nguy hiểm** (bạo lực, vũ khí, cháy nổ, té ngã/bất tỉnh, cấp cứu y tế, tai nạn, đột nhập/trộm, đe dọa, tự làm hại, trẻ em gặp nguy, hoảng loạn, điện/hóa chất, an toàn lao động, đuối nước, vật khả nghi, phá hoại...), thang mức Thấp/Trung bình/Cao có tiêu chí rõ và **điểm nguy cơ 0-100** cho từng đoạn.
- **Biểu cảm khuôn mặt** (tick ở thanh bên): cảm xúc, cường độ, dấu hiệu nét mặt; vẽ khung mặt trên ảnh cảnh báo; biểu cảm giận dữ/sợ hãi/đau đớn mạnh sẽ nâng mức hành vi nguy hiểm. Chỉ là ước đoán, không nhận dạng danh tính.
- **Camera trực tiếp hết lag**: luồng nền chỉ giữ khung mới nhất, xem trước giới hạn FPS và thu nhỏ, phân tích chạy nền nên hình không bị đứng khi chờ AI. RTSP dùng TCP + không đệm.

## Các Thuật toán Hệ điều hành & Thị giác máy tính đã tích hợp

1. **Lập lịch Hàng đợi Ưu tiên kết hợp Aging & Thay thế Nạn nhân (`Priority Scheduling with Aging & Victim Replacement`)**:
   - Trong `AnalysisPipeline`, mỗi đoạn khung hình có độ ưu tiên động `P(t) = MotionScore + 1.5 * (t_now - t_enqueue)`.
   - Luồng worker luôn chọn đoạn có `P(t)` cao nhất để xử lý trước (Highest Priority First + Aging chống đói tiến trình / Starvation).
   - Khi hàng đợi đầy (`maxsize`), hệ thống chỉ loại bỏ đoạn có `P(t)` thấp nhất (Min-Priority Victim) thay vì bỏ mù quáng theo FIFO.
2. **Điều phối Đa khóa Thời gian Chờ Ngắn nhất & Điều tiết Áp lực ngược (`Least-Wait Key Scheduling & Adaptive Backpressure`)**:
   - Xoay vòng các khóa API kết hợp chọn khóa có thời gian chờ ngắn nhất (`wait_time()`), tự động hoàn lượt (`refund()`) nếu model trả `404` và ghi nhớ `_dead_models`.
   - Tự động giãn nhịp lấy mẫu (`eff_gap`) khi hàng đợi đầy để chống nghẽn cổ chai.
3. **Ghi đĩa Bất đồng bộ (`AsyncAlertWriter`)**:
   - Luồng daemon I/O nền ghi ảnh cảnh báo xuống ổ cứng qua hàng đợi đồng bộ `Condition`, kèm cơ chế chống ghi đè tên file khi có nhiều sự kiện nguy hiểm trong cùng 1 giây.
4. **Phát hiện Chuyển động Lưới Cục bộ 8×6 + Khử Trôi Sáng Toàn Cục + Cân bằng sáng CLAHE (`Grid-Based Local Motion & CLAHE`)**:
   - Khử độ lệch sáng trung bình toàn khung (`Zero-Mean Illumination Compensation`) để không báo giả khi đèn bật/tắt hoặc camera tự chỉnh phơi sáng.
   - Chia khung `160×96` thành 48 ô (`8×6`), lấy `70% Top-4 ô biến động mạnh nhất + 30% trung bình toàn khung` để bắt nhạy cả hành vi ở góc xa.
   - Tự động áp dụng `CLAHE` trên kênh độ chói `Y` cho các khung thiếu sáng nhẹ (`8 <= luma < 45`).
5. **Làm mượt Điểm Nguy Cơ Bất Đối Xứng (`Asymmetric EMA & Hysteresis`)**:
   - Phản ứng nhanh khi nguy cơ tăng (`beta_up = 0.75`) và hạ nhiệt từ từ khi nguy cơ giảm (`beta_down = 0.35`), chống nhấp nháy cảnh báo.
6. **Khử Trùng Lặp Sự Kiện Không Gian – Thời Gian bằng IoU (`Spatio-Temporal Bounding Box IoU Deduplication`)**:
   - Tính `IoU` giữa các hộp giới hạn trong cửa sổ thời gian lân cận để tránh lưu trùng lặp nhiều ảnh cảnh báo của cùng một sự kiện.
