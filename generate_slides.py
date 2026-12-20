import os
import pptx
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

def build_presentation(output_path="Bao_Cao_Do_An_He_Dieu_Hanh_AI_Vision.pptx"):
    prs = pptx.Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Bảng màu Dark Cyber / Modern OS Theme
    C_BG = RGBColor(10, 17, 32)         # #0A1120 Nền chính xanh đen thẫm
    C_CARD = RGBColor(16, 26, 48)       # #101A30 Thẻ khối nội dung
    C_CARD_BORDER = RGBColor(30, 48, 80) # #1E3050 Viền thẻ
    C_CYAN = RGBColor(34, 211, 238)     # #22D3EE Xanh Cyan điểm nhấn
    C_VIOLET = RGBColor(139, 92, 246)   # #8B5CF6 Tím công nghệ
    C_WHITE = RGBColor(248, 250, 252)   # #F8FAFC Chữ trắng sáng
    C_MUTED = RGBColor(148, 163, 184)   # #94A3B8 Chữ phụ ghi chú
    C_RED = RGBColor(239, 68, 68)       # #EF4444 Đỏ cảnh báo
    C_AMBER = RGBColor(245, 158, 11)    # #F59E0B Vàng cam trung bình
    C_GREEN = RGBColor(52, 211, 153)    # #34D399 Xanh lục thành công

    def set_bg(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        bg.fill.solid()
        bg.fill.fore_color.rgb = C_BG
        bg.line.fill.background()
        return bg

    def add_header(slide, title_text, category="ĐỒ ÁN MÔN HỆ ĐIỀU HÀNH · AI-VISION"):
        # Tag chuyên mục nhỏ phía trên
        tag_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.7), Inches(0.4))
        tf_tag = tag_box.text_frame
        tf_tag.word_wrap = True
        tf_tag.margin_left = tf_tag.margin_top = tf_tag.margin_right = tf_tag.margin_bottom = 0
        p_tag = tf_tag.paragraphs[0]
        p_tag.text = category.upper()
        p_tag.font.name = "Arial"
        p_tag.font.size = Pt(11)
        p_tag.font.bold = True
        p_tag.font.color.rgb = C_CYAN

        # Tiêu đề slide
        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.75), Inches(11.7), Inches(0.8))
        tf_t = title_box.text_frame
        tf_t.word_wrap = True
        tf_t.margin_left = tf_t.margin_top = tf_t.margin_right = tf_t.margin_bottom = 0
        p_t = tf_t.paragraphs[0]
        p_t.text = title_text
        p_t.font.name = "Arial"
        p_t.font.size = Pt(24)
        p_t.font.bold = True
        p_t.font.color.rgb = C_WHITE

        # Đường gạch chân gradient tinh tế
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.5), Inches(11.733), Inches(0.03))
        line.fill.solid()
        line.fill.fore_color.rgb = C_CARD_BORDER
        line.line.fill.background()

    def add_card(slide, left, top, width, height, bg=C_CARD, border=C_CARD_BORDER):
        card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        card.fill.solid()
        card.fill.fore_color.rgb = bg
        card.line.color.rgb = border
        card.line.width = Pt(1.2)
        return card

    def add_notes(slide, notes_text):
        notes_slide = slide.notes_slide
        tf = notes_slide.notes_text_frame
        tf.text = notes_text

    # =========================================================================
    # SLIDE 1: TRANG TIÊU ĐỀ (Title Slide)
    # =========================================================================
    s1 = prs.slides.add_slide(blank_layout)
    set_bg(s1)

    # Thẻ trung tâm nổi bật
    add_card(s1, Inches(1.2), Inches(1.1), Inches(10.933), Inches(5.3), bg=RGBColor(14, 23, 42), border=C_CYAN)

    t_box = s1.shapes.add_textbox(Inches(1.8), Inches(1.5), Inches(9.7), Inches(4.5))
    tf1 = t_box.text_frame
    tf1.word_wrap = True

    p0 = tf1.paragraphs[0]
    p0.text = "BÁO CÁO ĐỒ ÁN MÔN HỆ ĐIỀU HÀNH"
    p0.font.name = "Arial"
    p0.font.size = Pt(14)
    p0.font.bold = True
    p0.font.color.rgb = C_CYAN
    p0.space_after = Pt(12)

    p1 = tf1.add_paragraph()
    p1.text = "HỆ THỐNG GIÁM SÁT AN NINH &\nNHẬN DIỆN HÀNH VI NGUY HIỂM THỜI GIAN THỰC"
    p1.font.name = "Arial"
    p1.font.size = Pt(28)
    p1.font.bold = True
    p1.font.color.rgb = C_WHITE
    p1.space_after = Pt(14)

    p2 = tf1.add_paragraph()
    p2.text = "Tối ưu hóa kiến trúc đa luồng Producer–Consumer, Lập lịch ưu tiên có độ tuổi (Priority Scheduling with Aging) và Ghi đĩa bất đồng bộ (Async I/O)"
    p2.font.name = "Arial"
    p2.font.size = Pt(13)
    p2.font.color.rgb = C_MUTED
    p2.space_after = Pt(24)

    p3 = tf1.add_paragraph()
    p3.text = "🛡️ AI-VISION SYSTEM  |  Đa luồng · Đồng bộ hóa · Lập lịch OS · Phân tích Video & Webcam"
    p3.font.name = "Arial"
    p3.font.size = Pt(12)
    p3.font.bold = True
    p3.font.color.rgb = C_VIOLET

    add_notes(s1, "Kính chào thầy cô và các bạn! Hôm nay nhóm em xin trình bày đồ án môn Hệ điều hành: Hệ thống giám sát an ninh và phát hiện hành vi nguy hiểm thời gian thực. Đồ án lấy AI làm công cụ nhận diện nhưng trọng tâm cốt lõi là giải quyết các bài toán kinh điển của Hệ điều hành: Đa luồng, Đồng bộ hóa, Lập lịch ưu tiên chống đói tiến trình và Quản lý I/O bất đồng bộ.")

    # =========================================================================
    # SLIDE 2: ĐẶT VẤN ĐỀ & THÁCH THỨC HỆ THỐNG (Problem & Challenges)
    # =========================================================================
    s2 = prs.slides.add_slide(blank_layout)
    set_bg(s2)
    add_header(s2, "1. Đặt Vấn Đề & Thách Thức Kỹ Thuật Hệ Thống")

    # Cột 1: Vấn đề thực tế
    add_card(s2, Inches(0.8), Inches(1.8), Inches(5.6), Inches(5.0))
    b1 = s2.shapes.add_textbox(Inches(1.1), Inches(2.0), Inches(5.0), Inches(4.5))
    tf2_1 = b1.text_frame
    tf2_1.word_wrap = True

    p = tf2_1.paragraphs[0]
    p.text = "📌 THỰC TRẠNG GIÁM SÁT CAMERA"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    p.space_after = Pt(12)

    bullets1 = [
        "Camera an ninh thông thường chỉ mang tính 'xem lại' sau khi vụ việc đã xảy ra, không thể chủ động ngăn chặn.",
        "Con người không thể quan sát tập trung hàng chục màn hình giám sát liên tục 24/7 mà không bỏ sót sự cố.",
        "Cần một hệ thống tự động cảnh báo tức thì các hành vi: Đánh nhau, vũ khí, cháy nổ, té ngã, đập phá..."
    ]
    for b in bullets1:
        p = tf2_1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(10)

    # Cột 2: Thách thức góc độ Hệ điều hành
    add_card(s2, Inches(6.9), Inches(1.8), Inches(5.6), Inches(5.0))
    b2 = s2.shapes.add_textbox(Inches(7.2), Inches(2.0), Inches(5.0), Inches(4.5))
    tf2_2 = b2.text_frame
    tf2_2.word_wrap = True

    p = tf2_2.paragraphs[0]
    p.text = "⚡ THÁCH THỨC VỀ MẶT HỆ ĐIỀU HÀNH"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = C_AMBER
    p.space_after = Pt(12)

    bullets2 = [
        "Nghẽn cổ chai tốc độ: Camera quay 25-30 FPS, trong khi mô hình AI phân tích mất từ 1-2 giây. Nếu chạy đơn luồng, camera sẽ bị khựng (lag) nghiêm trọng.",
        "Tràn bộ đệm (Queue Overflow): Luồng video gửi dữ liệu liên tục, nếu tích lũy khung hình sẽ làm phình RAM và gây trễ tích lũy hàng chục giây.",
        "I/O Chậm: Ghi ảnh bằng chứng xuống ổ cứng trong lúc đang phát video dễ làm đứng luồng chính (Main UI Thread).",
        "Đói tiến trình (Starvation): Làm sao để sự kiện quan trọng được xử lý trước mà các đoạn khác không bị bỏ quên vĩnh viễn?"
    ]
    for b in bullets2:
        p = tf2_2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(12)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    add_notes(s2, "Slide này nêu rõ lý do tại sao đề tài lại gắn liền với môn Hệ điều hành: Video stream yêu cầu thời gian thực rất cao, trong khi AI xử lý nặng và có độ trễ mạng. Nếu không có các thuật toán quản lý luồng, lập lịch và bộ đệm của Hệ điều hành, hệ thống sẽ chết đứng chỉ sau vài giây hoạt động.")

    # =========================================================================
    # SLIDE 3: KIẾN TRÚC TỔNG THỂ HỆ THỐNG (System Architecture)
    # =========================================================================
    s3 = prs.slides.add_slide(blank_layout)
    set_bg(s3)
    add_header(s3, "2. Kiến Trúc Đa Tầng Của Hệ Thống (Architecture Flow)")

    # 4 khối ngang quy trình
    steps = [
        ("BƯỚC 1: TIẾP NHẬN", "Camera / Video File", "Luồng riêng đọc webcam/RTSP, đệm 1 khung hình duy nhất để triệt tiêu độ trễ.", C_CYAN),
        ("BƯỚC 2: TIỀN XỬ LÝ", "Lọc Cảnh Tĩnh Grid Motion", "Chia khung lưới 8×6, chỉ khi có chuyển động thực sự mới kích hoạt AI để tiết kiệm tài nguyên.", C_VIOLET),
        ("BƯỚC 3: ĐIỀU PHỐI OS", "Priority Queue + Aging", "Lập lịch ưu tiên đoạn có biến động mạnh; tự động tăng độ ưu tiên cho việc chờ lâu.", C_AMBER),
        ("BƯỚC 4: THỰC THI & I/O", "Worker Pool & Async I/O", "Các luồng thợ gọi AI; luồng Daemon I/O ghi ảnh đĩa cứng ngầm không lag giao diện.", C_GREEN)
    ]

    for i, (tag, title, desc, color) in enumerate(steps):
        left = Inches(0.8 + i * 2.98)
        add_card(s3, left, Inches(1.8), Inches(2.8), Inches(5.0))
        box = s3.shapes.add_textbox(left + Inches(0.15), Inches(2.0), Inches(2.5), Inches(4.5))
        tf = box.text_frame
        tf.word_wrap = True

        p = tf.paragraphs[0]
        p.text = tag
        p.font.size = Pt(10)
        p.font.bold = True
        p.font.color.rgb = color
        p.space_after = Pt(6)

        p = tf.add_paragraph()
        p.text = title
        p.font.size = Pt(14)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(12)

        p = tf.add_paragraph()
        p.text = desc
        p.font.size = Pt(11)
        p.font.color.rgb = C_MUTED
        p.space_after = Pt(8)

    add_notes(s3, "Đây là sơ đồ kiến trúc 4 tầng của đồ án. Dữ liệu đi từ tầng phần cứng (Camera) qua bộ lọc chuyển động cục bộ, sau đó được đưa vào Hàng đợi ưu tiên Hệ điều hành, chia việc cho nhóm luồng công nhân, và kết quả được lưu qua cơ chế I/O bất đồng bộ.")

    # =========================================================================
    # SLIDE 4: TRỌNG TÂM HĐH 1 - ĐA LUỒNG & PRODUCER-CONSUMER
    # =========================================================================
    s4 = prs.slides.add_slide(blank_layout)
    set_bg(s4)
    add_header(s4, "3. Trọng Tâm HĐH: Đa Luồng & Mô Hình Producer – Consumer")

    # Cột Trái: Các thành phần luồng
    add_card(s4, Inches(0.8), Inches(1.8), Inches(5.6), Inches(5.0))
    b4_1 = s4.shapes.add_textbox(Inches(1.1), Inches(2.0), Inches(5.0), Inches(4.5))
    tf4_1 = b4_1.text_frame
    tf4_1.word_wrap = True

    p = tf4_1.paragraphs[0]
    p.text = "🧵 PHÂN TÁCH LUỒNG (THREAD DECOUPLING)"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    p.space_after = Pt(12)

    threads = [
        ("Main Thread (Giao diện Streamlit):", "Chỉ làm nhiệm vụ hiển thị preview 60 FPS và vẽ giao diện web; hoàn toàn không bị block bởi AI hay I/O đĩa."),
        ("CameraStream Thread (Producer):", "Luồng chuyên trách đọc thiết bị DirectShow/RTSP. Cơ chế Drop-Oldest: luôn ghi đè và chỉ giữ 1 khung hình MỚI NHẤT."),
        ("AI Worker Pool (Consumers):", "Tập hợp các luồng daemon độc lập, nhận các đoạn video từ hàng đợi và gửi API song song."),
        ("AsyncAlertWriter (I/O Thread):", "Luồng nền phụ trách ghi file ảnh cảnh báo xuống ổ đĩa.")
    ]
    for name, desc in threads:
        p = tf4_1.add_paragraph()
        p.text = "• " + name + " "
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p_desc = tf4_1.add_paragraph()
        p_desc.text = "   " + desc
        p_desc.font.size = Pt(10)
        p_desc.font.color.rgb = C_MUTED
        p_desc.space_after = Pt(6)

    # Cột Phải: Lợi ích kiến trúc
    add_card(s4, Inches(6.9), Inches(1.8), Inches(5.6), Inches(5.0))
    b4_2 = s4.shapes.add_textbox(Inches(7.2), Inches(2.0), Inches(5.0), Inches(4.5))
    tf4_2 = b4_2.text_frame
    tf4_2.word_wrap = True

    p = tf4_2.paragraphs[0]
    p.text = "🎯 HIỆU QUẢ ĐẠT ĐƯỢC"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    p.space_after = Pt(12)

    benefits = [
        "Triệt tiêu hoàn toàn hiện tượng 'đứng hình' (Lag-Free Camera): Dù AI có mất 2 hay 5 giây thì hình ảnh camera người dùng xem vẫn mượt mà.",
        "Tận dụng tối đa đa nhân CPU: Máy tính có 4 hay 8 nhân thì các luồng sẽ được Hệ điều hành phân phối chạy song song thực sự trên các Core khác nhau.",
        "Tự động thu hồi tài nguyên (Clean Teardown): Mở, đọc và giải phóng (release) thiết bị camera trên đúng 1 luồng duy nhất để tương thích với DirectShow COM Apartment trên Windows."
    ]
    for b in benefits:
        p = tf4_2.add_paragraph()
        p.text = "✔ " + b
        p.font.size = Pt(12)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(12)

    add_notes(s4, "Phần này chứng minh rõ việc ứng dụng mô hình kinh điển Producer - Consumer trong môn Hệ điều hành. Luồng đọc camera là Producer liên tục sản xuất khung hình; hàng đợi là vùng đệm chia sẻ; các Worker là Consumer tiêu thụ công việc. Nhờ tách luồng, giao diện người dùng không bao giờ bị khựng.")

    # =========================================================================
    # SLIDE 5: TRỌNG TÂM HĐH 2 - LẬP LỊCH ƯU TIÊN & AGING
    # =========================================================================
    s5 = prs.slides.add_slide(blank_layout)
    set_bg(s5)
    add_header(s5, "4. Trọng Tâm HĐH: Lập Lịch Ưu Tiên Kết Hợp Lão Hóa (Aging)")

    # Khối trên: Công thức lập lịch
    add_card(s5, Inches(0.8), Inches(1.8), Inches(11.733), Inches(1.8), bg=RGBColor(18, 30, 56), border=C_CYAN)
    b5_top = s5.shapes.add_textbox(Inches(1.1), Inches(1.9), Inches(11.1), Inches(1.5))
    tf5_top = b5_top.text_frame
    tf5_top.word_wrap = True

    p = tf5_top.paragraphs[0]
    p.text = "📐 CÔNG THỨC ĐỘ ƯU TIÊN ĐỘNG THEO THỜI GIAN:"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    p.space_after = Pt(4)

    p_f = tf5_top.add_paragraph()
    p_f.text = "P(t) = MotionScore + 1.5 × (t_now - t_enqueue)"
    p_f.font.size = Pt(20)
    p_f.font.bold = True
    p_f.font.color.rgb = C_WHITE
    p_f.space_after = Pt(4)

    p_desc = tf5_top.add_paragraph()
    p_desc.text = "Trong đó: MotionScore là điểm chênh lệch chuyển động của đoạn video; (t_now - t_enqueue) là thời gian đoạn đã nằm chờ trong hàng đợi; hệ số 1.5 là tốc độ lão hóa (Aging Rate)."
    p_desc.font.size = Pt(11)
    p_desc.font.color.rgb = C_MUTED

    # 2 cột dưới: 2 mặt của thuật toán
    add_card(s5, Inches(0.8), Inches(3.8), Inches(5.6), Inches(3.0))
    b5_l = s5.shapes.add_textbox(Inches(1.1), Inches(4.0), Inches(5.0), Inches(2.5))
    tf5_l = b5_l.text_frame
    tf5_l.word_wrap = True
    p = tf5_l.paragraphs[0]
    p.text = "🔥 HIGHEST PRIORITY FIRST (HPF)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_RED
    p.space_after = Pt(8)
    bullets_hpf = [
        "Khi luồng thợ rảnh, hệ thống duyệt hàng đợi và chọn đoạn có P(t) CAO NHẤT ra phân tích.",
        "Giúp những khoảnh khắc bùng nổ xung đột, vung hung khí, té ngã được đẩy lên xử lý ngay lập tức."
    ]
    for b in bullets_hpf:
        p = tf5_l.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(6)

    add_card(s5, Inches(6.9), Inches(3.8), Inches(5.6), Inches(3.0))
    b5_r = s5.shapes.add_textbox(Inches(7.2), Inches(4.0), Inches(5.0), Inches(2.5))
    tf5_r = b5_r.text_frame
    tf5_r.word_wrap = True
    p = tf5_r.paragraphs[0]
    p.text = "⏳ CƠ CHẾ LÃO HÓA (AGING - CHỐNG ĐÓI TIẾN TRÌNH)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_AMBER
    p.space_after = Pt(8)
    bullets_aging = [
        "Trong lý thuyết HĐH, nếu chỉ ưu tiên việc gấp thì công việc bình thường sẽ bị 'đói' (Starvation).",
        "Nhờ cộng thêm 1.5 điểm cho mỗi giây chờ, đoạn nằm đợi lâu sẽ tự động tăng điểm và chắc chắn được phục vụ."
    ]
    for b in bullets_aging:
        p = tf5_r.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(6)

    add_notes(s5, "Thầy cô rất thích câu hỏi về lập lịch và Starvation. Bạn hãy nhấn mạnh: Đây là thuật toán Priority Scheduling có bổ sung kỹ thuật Aging kinh điển trong sách giáo trình Hệ điều hành để đảm bảo tính công bằng (Fairness) và không bỏ sót sự kiện.")

    # =========================================================================
    # SLIDE 6: TRỌNG TÂM HĐH 3 - THAY THẾ NẠN NHÂN & ĐỒNG BỘ HÓA
    # =========================================================================
    s6 = prs.slides.add_slide(blank_layout)
    set_bg(s6)
    add_header(s6, "5. Trọng Tâm HĐH: Thay Thế Nạn Nhân & Cơ Chế Đồng Bộ")

    # Cột Trái: Victim Replacement
    add_card(s6, Inches(0.8), Inches(1.8), Inches(5.6), Inches(5.0))
    b6_1 = s6.shapes.add_textbox(Inches(1.1), Inches(2.0), Inches(5.0), Inches(4.5))
    tf6_1 = b6_1.text_frame
    tf6_1.word_wrap = True

    p = tf6_1.paragraphs[0]
    p.text = "🎯 THUẬT TOÁN THAY THẾ NẠN NHÂN\n(MIN-PRIORITY VICTIM REPLACEMENT)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_AMBER
    p.space_after = Pt(10)

    bullets_vic = [
        "Hàng đợi có giới hạn dung lượng cứng (maxsize = 3) để bảo vệ bộ nhớ RAM không bị phình to.",
        "Khi hàng đợi đầy: Hệ thống KHÔNG loại bỏ mù quáng theo FIFO, mà tìm phần tử có P(t) THẤP NHẤT (Nạn nhân - Victim) để loại bỏ.",
        "Nếu đoạn mới đến còn yếu hơn cả nạn nhân thấp nhất $\\rightarrow$ hủy bỏ đoạn mới, bảo toàn công việc quan trọng đang chờ.",
        "Áp lực ngược thích ứng (Adaptive Backpressure): Khi hàng đợi đầy, tự động giãn nhịp lấy mẫu khung hình (nhân 1.5x khoảng cách) để hạ tải."
    ]
    for b in bullets_vic:
        p = tf6_1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    # Cột Phải: Các cấu trúc đồng bộ
    add_card(s6, Inches(6.9), Inches(1.8), Inches(5.6), Inches(5.0))
    b6_2 = s6.shapes.add_textbox(Inches(7.2), Inches(2.0), Inches(5.0), Inches(4.5))
    tf6_2 = b6_2.text_frame
    tf6_2.word_wrap = True

    p = tf6_2.paragraphs[0]
    p.text = "🔒 CÔNG CỤ ĐỒNG BỘ HÓA ĐÃ SỬ DỤNG\n(SYNCHRONIZATION PRIMITIVES)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    p.space_after = Pt(10)

    syncs = [
        ("threading.Lock (Mutex):", "Bảo vệ vùng tài nguyên tranh chấp: biến đếm token, Round-robin key, sinh tên file ảnh."),
        ("threading.Condition (Biến điều kiện):", "Dùng cv.wait() và cv.notify(). Luồng ngủ thật sự khi hết việc (0% CPU, zero busy-waiting), được đánh thức ngay khi có việc mới."),
        ("threading.BoundedSemaphore:", "Giới hạn tối đa số yêu cầu HTTP song song ra Internet, chống nghẽn đường truyền mạng."),
        ("Thread-Local Storage (TLS):", "Mỗi luồng có 1 Session riêng, tái sử dụng kết nối HTTPS mà không sợ xung đột dữ liệu giữa các luồng.")
    ]
    for name, desc in syncs:
        p = tf6_2.add_paragraph()
        p.text = "✔ " + name + " "
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.color.rgb = C_WHITE
        p_desc = tf6_2.add_paragraph()
        p_desc.text = "   " + desc
        p_desc.font.size = Pt(10)
        p_desc.font.color.rgb = C_MUTED
        p_desc.space_after = Pt(6)

    add_notes(s6, "Điểm sáng ở slide này là thuật toán tìm Nạn nhân (Victim Replacement) - tương tự thuật toán thay thế trang trong quản lý bộ nhớ ảo của HĐH. Đồng thời nêu bật việc dùng Condition Variable để triệt tiêu Busy-Waiting lãng phí CPU.")

    # =========================================================================
    # SLIDE 7: TRỌNG TÂM HĐH 4 - GHI ĐĨA BẤT ĐỒNG BỘ & QUẢN LÝ TÀI NGUYÊN
    # =========================================================================
    s7 = prs.slides.add_slide(blank_layout)
    set_bg(s7)
    add_header(s7, "6. Trọng Tâm HĐH: Ghi Đĩa Bất Đồng Bộ & Giám Sát Tài Nguyên")

    add_card(s7, Inches(0.8), Inches(1.8), Inches(5.6), Inches(5.0))
    b7_1 = s7.shapes.add_textbox(Inches(1.1), Inches(2.0), Inches(5.0), Inches(4.5))
    tf7_1 = b7_1.text_frame
    tf7_1.word_wrap = True

    p = tf7_1.paragraphs[0]
    p.text = "💾 GHI ĐĨA BẤT ĐỒNG BỘ (ASYNC I/O WRITER)"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_VIOLET
    p.space_after = Pt(10)

    bullets_io = [
        "Vấn đề: Ghi ảnh JPEG xuống đĩa cứng (SSD/HDD) là thao tác I/O đồng bộ rất chậm; nếu gọi trong luồng live camera sẽ làm tụt FPS.",
        "Giải pháp: Xây dựng class AsyncAlertWriter chạy luồng Daemon nền riêng biệt.",
        "Luồng chính chỉ cần submit ảnh vào hàng đợi trong 0.0001s rồi tiếp tục chạy.",
        "Atomic File Reservation: Tạo file rỗng giữ chỗ ngay lập tức trên filesystem dưới sự bảo vệ của Mutex Lock để tránh race condition khi nhiều luồng cùng ghi đĩa trong cùng 1 giây."
    ]
    for b in bullets_io:
        p = tf7_1.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    add_card(s7, Inches(6.9), Inches(1.8), Inches(5.6), Inches(5.0))
    b7_2 = s7.shapes.add_textbox(Inches(7.2), Inches(2.0), Inches(5.0), Inches(4.5))
    tf7_2 = b7_2.text_frame
    tf7_2.word_wrap = True

    p = tf7_2.paragraphs[0]
    p.text = "📊 GIÁM SÁT TÀI NGUYÊN MÁY & LINUX CGROUP"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    p.space_after = Pt(10)

    bullets_res = [
        "Đo đạc trực tiếp trạng thái phần cứng theo thời gian thực (real-time system metrics) thông qua thư viện psutil.",
        "Theo dõi: % CPU sử dụng, tổng số luồng vật lý, tỷ lệ dùng RAM, dung lượng phân vùng ổ cứng (ổ C: trên Windows / root trên Linux).",
        "Hỗ trợ môi trường Container hóa (Docker): Đọc trực tiếp cgroup v1/v2 (/sys/fs/cgroup/memory và cpu.stat).",
        "Xử lý bóc tách bộ nhớ ảo thông minh: Tự động trừ đi inactive_file (page cache) để tính đúng dung lượng RAM thực sự của container."
    ]
    for b in bullets_res:
        p = tf7_2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    add_notes(s7, "Slide này trình bày giải pháp giải quyết thắt nút cổ chai I/O đĩa và cách ứng dụng giao tiếp trực tiếp với nhân Hệ điều hành / Container cgroup để quản lý tài nguyên phần cứng.")

    # =========================================================================
    # SLIDE 8: THUẬT TOÁN THỊ GIÁC & TOÁN HỌC TỐI ƯU
    # =========================================================================
    s8 = prs.slides.add_slide(blank_layout)
    set_bg(s8)
    add_header(s8, "7. Thuật Toán Thị Giác & Xử Lý Tín Hiệu")

    cards_algo = [
        ("Lưới Cục Bộ 8×6 (Grid Motion)", "Chia khung hình 160×96 thành 48 ô nhỏ. Lấy 70% biến động của Top-4 ô mạnh nhất + 30% toàn cảnh để bắt nhạy cả hành vi ở góc xa camera.", C_CYAN),
        ("Khử Trôi Sáng Toàn Cục", "Trừ độ lệch sáng trung bình toàn khung (Zero-Mean Illumination Compensation), chống báo động giả khi bật/tắt đèn hoặc camera tự chỉnh phơi sáng.", C_VIOLET),
        ("Cân Bằng Sáng Thích Ứng CLAHE", "Tự động áp dụng cân bằng histogram cục bộ (CLAHE) trên kênh độ chói Y khi ánh sáng yếu (8 <= luma < 45) giúp AI nhận diện rõ ban đêm.", C_AMBER),
        ("Làm Mượt Điểm Nguy Cơ (EMA)", "Thuật toán Asymmetric EMA & Hysteresis: Nguy cơ tăng thì phản ứng cực nhanh (beta=0.75), nguy cơ giảm thì hạ nhiệt từ từ (beta=0.35) chống nhấp nháy còi.", C_RED)
    ]

    for i, (title, desc, color) in enumerate(cards_algo):
        row = i // 2
        col = i % 2
        left = Inches(0.8 + col * 6.1)
        top = Inches(1.8 + row * 2.6)
        add_card(s8, left, top, Inches(5.6), Inches(2.3))

        b = s8.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), Inches(5.2), Inches(2.0))
        tf = b.text_frame
        tf.word_wrap = True

        p = tf.paragraphs[0]
        p.text = title
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = color
        p.space_after = Pt(6)

        p = tf.add_paragraph()
        p.text = desc
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE

    add_notes(s8, "Slide này nhấn mạnh tính hoàn thiện về mặt thuật toán: Trước khi gọi AI, dữ liệu đã được lọc bằng toán học và xử lý ảnh (Lưới 8x6, CLAHE, Khử trôi sáng), giúp giảm tải tới hơn 70% số lần gọi AI không cần thiết.")

    # =========================================================================
    # SLIDE 9: TÍNH NĂNG ỨNG DỤNG & NHẬN DIỆN 18 HÀNH VI
    # =========================================================================
    s9 = prs.slides.add_slide(blank_layout)
    set_bg(s9)
    add_header(s9, "8. Tính Năng Thông Minh: Nhận Diện 18 Nhóm Nguy Hiểm")

    add_card(s9, Inches(0.8), Inches(1.8), Inches(5.6), Inches(5.0))
    b9_1 = s9.shapes.add_textbox(Inches(1.1), Inches(2.0), Inches(5.0), Inches(4.5))
    tf9_1 = b9_1.text_frame
    tf9_1.word_wrap = True

    p = tf9_1.paragraphs[0]
    p.text = "🚨 18 LOẠI HÀNH VI NGUY HIỂM PHÂN LOẠI"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_RED
    p.space_after = Pt(10)

    cats = [
        "Bạo lực, xô xát, đánh nhau có/không hung khí",
        "Cầm vũ khí nguy hiểm (dao, súng, gậy vung chĩa)",
        "Cháy nổ, khói bất thường, hút thuốc gần nơi dễ cháy",
        "Té ngã, bất tỉnh, người nằm bất động trên sàn",
        "Đột nhập, trộm cắp, phá hoại tài sản công cộng",
        "Trẻ em / người yếu thế gặp tình huống nguy hiểm",
        "Đám đông hoảng loạn, tai nạn giao thông, đuối nước..."
    ]
    for c in cats:
        p = tf9_1.add_paragraph()
        p.text = "• " + c
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(6)

    add_card(s9, Inches(6.9), Inches(1.8), Inches(5.6), Inches(5.0))
    b9_2 = s9.shapes.add_textbox(Inches(7.2), Inches(2.0), Inches(5.0), Inches(4.5))
    tf9_2 = b9_2.text_frame
    tf9_2.word_wrap = True

    p = tf9_2.paragraphs[0]
    p.text = "😀 BIỂU CẢM KHUÔN MẶT & KHỬ TRÙNG LẶP IoU"
    p.font.size = Pt(13)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    p.space_after = Pt(10)

    bullets_feat = [
        "Phân tích biểu cảm nét mặt: Nhận diện cảm xúc (Giận dữ, Sợ hãi, Đau đớn, Vui vẻ...) kèm cường độ và độ tin cậy.",
        "Cơ chế nâng mức nguy hiểm: Nếu hành vi đang ở mức Thấp nhưng đối tượng có biểu cảm giận dữ hung hãn $\\rightarrow$ hệ thống tự động nâng lên mức Trung bình.",
        "Khử trùng lặp không gian - thời gian (IoU Deduplication): Tính chỉ số Intersection over Union giữa các Bounding Box trong cửa sổ thời gian gần để không lưu nhiều ảnh trùng của cùng một sự việc.",
        "Vẽ khung đánh dấu thời gian thực: Hộp màu đỏ (Cao), cam (Trung bình), vàng (Thấp) kèm nhãn thời gian và độ tin cậy."
    ]
    for b in bullets_feat:
        p = tf9_2.add_paragraph()
        p.text = "• " + b
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    add_notes(s9, "Hệ thống hỗ trợ 18 nhóm sự cố nguy hiểm từ an ninh trật tự đến an toàn lao động và y tế. Đặc biệt có tính năng phân tích biểu cảm nét mặt để trợ lực cho nhận diện hành vi.")

    # =========================================================================
    # SLIDE 10: DEMO HÌNH ẢNH THỰC TẾ & BẰNG CHỨNG CẢNH BÁO
    # =========================================================================
    s10 = prs.slides.add_slide(blank_layout)
    set_bg(s10)
    add_header(s10, "9. Kết Quả Thực Nghiệm & Ảnh Cảnh Báo Thực Tế")

    # Kiểm tra xem có ảnh trong alerts/ không để nhúng vào
    alerts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alerts")
    sample_imgs = []
    if os.path.exists(alerts_dir):
        files = [os.path.join(alerts_dir, f) for f in os.listdir(alerts_dir) if f.endswith(".jpg")]
        sample_imgs = files[:3]

    if sample_imgs and len(sample_imgs) >= 2:
        # Nhúng 2 hoặc 3 ảnh thực tế
        n = min(3, len(sample_imgs))
        w = Inches(3.6)
        h = Inches(4.5)
        for idx, img_path in enumerate(sample_imgs[:3]):
            left = Inches(0.8 + idx * 3.9)
            add_card(s10, left, Inches(1.8), Inches(3.7), Inches(5.0))
            try:
                s10.shapes.add_picture(img_path, left + Inches(0.15), Inches(2.0), width=Inches(3.4))
            except Exception:
                pass
            lbl = s10.shapes.add_textbox(left + Inches(0.15), Inches(5.8), Inches(3.4), Inches(0.9))
            lbl_tf = lbl.text_frame
            lbl_tf.word_wrap = True
            p = lbl_tf.paragraphs[0]
            p.text = f"Ảnh cảnh báo #{idx+1}\n" + os.path.basename(img_path)[:32] + "..."
            p.font.size = Pt(9)
            p.font.color.rgb = C_CYAN
    else:
        # Nếu chưa có ảnh, vẽ 3 card mô phỏng demo
        demo_cols = [
            ("📁 Phân Tích Video Upload", "Video được chia đoạn tự động, xử lý song song đa luồng. Hiển thị dòng thời gian sự kiện, xuất báo cáo CSV và JSON.", C_CYAN),
            ("💬 Hỏi Đáp AI Thông Minh", "Chatbot trả lời dựa trên nhật ký hành vi. Hỏi: 'Có đánh nhau không?', AI đối chiếu thời gian và trả lời chuẩn xác mm:ss.", C_VIOLET),
            ("📷 Camera Trực Tiếp Thời Gian Thực", "Giao diện xem trước mượt mà 60 FPS, còi hú viền đỏ khi có biến, tự động lưu ảnh đánh dấu vào thư mục alerts/.", C_GREEN)
        ]
        for idx, (title, desc, color) in enumerate(demo_cols):
            left = Inches(0.8 + idx * 3.9)
            add_card(s10, left, Inches(1.8), Inches(3.7), Inches(5.0))
            b = s10.shapes.add_textbox(left + Inches(0.2), Inches(2.1), Inches(3.3), Inches(4.3))
            tf = b.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = title
            p.font.size = Pt(14)
            p.font.bold = True
            p.font.color.rgb = color
            p.space_after = Pt(12)
            p = tf.add_paragraph()
            p.text = desc
            p.font.size = Pt(11)
            p.font.color.rgb = C_WHITE

    add_notes(s10, "Slide này trình diễn kết quả thực nghiệm với những hình ảnh hệ thống đã tự động phát hiện, đóng khung Bounding Box và lưu lại vào thư mục alerts.")

    # =========================================================================
    # SLIDE 11: 4 TAB CHỨC NĂNG TRÊN GIAO DIỆN
    # =========================================================================
    s11 = prs.slides.add_slide(blank_layout)
    set_bg(s11)
    add_header(s11, "10. Chi Tiết Giao Diện Ứng Dụng (User Interface)")

    tabs_info = [
        ("TAB 1: PHÂN TÍCH VIDEO", "Cho phép tải lên video ngắn. Chạy ThreadPoolExecutor phân tích song song nhiều đoạn. Đoạn cảnh tĩnh được lọc bỏ để tiết kiệm API.", C_CYAN),
        ("TAB 2: THỐNG KÊ & BÁO CÁO", "Biểu đồ phân bố 18 loại hành vi, biểu đồ cảm xúc nét mặt, đồ thị điểm rủi ro Asymmetric EMA. Hỗ trợ tải dữ liệu ra file CSV và JSON.", C_VIOLET),
        ("TAB 3: HỎI ĐÁP AI NHỚ NGỮ CẢNH", "Chatbot cho phép người quản trị hỏi đáp tự nhiên về video. AI tra cứu nhật ký và gửi kèm 4 khung hình bằng chứng gần nhất để trả lời.", C_AMBER),
        ("TAB 4: CAMERA TRỰC TIẾP", "Giám sát webcam/RTSP với độ trễ tối thiểu (zero latency). Tự động kích hoạt hàng đợi ưu tiên OS và còi báo động đỏ khi có sự cố.", C_RED)
    ]

    for i, (tab_name, tab_desc, color) in enumerate(tabs_info):
        left = Inches(0.8 + (i % 2) * 6.1)
        top = Inches(1.8 + (i // 2) * 2.6)
        add_card(s11, left, top, Inches(5.6), Inches(2.3))

        b = s11.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), Inches(5.2), Inches(2.0))
        tf = b.text_frame
        tf.word_wrap = True

        p = tf.paragraphs[0]
        p.text = tab_name
        p.font.size = Pt(13)
        p.font.bold = True
        p.font.color.rgb = color
        p.space_after = Pt(6)

        p = tf.add_paragraph()
        p.text = tab_desc
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE

    add_notes(s11, "Giới thiệu 4 tab trên giao diện Streamlit: Phân tích Video, Thống kê, Hỏi đáp và Camera trực tiếp. Thiết kế theo phong cách Neon Dark Cyber hiện đại.")

    # =========================================================================
    # SLIDE 12: KẾT LUẬN & HƯỚNG PHÁT TRIỂN (Conclusion & Q&A)
    # =========================================================================
    s12 = prs.slides.add_slide(blank_layout)
    set_bg(s12)
    add_header(s12, "11. Kết Luận & Sẵn Sàng Trả Lời Câu Hỏi")

    add_card(s12, Inches(0.8), Inches(1.8), Inches(5.6), Inches(5.0))
    b12_1 = s12.shapes.add_textbox(Inches(1.1), Inches(2.0), Inches(5.0), Inches(4.5))
    tf12_1 = b12_1.text_frame
    tf12_1.word_wrap = True

    p = tf12_1.paragraphs[0]
    p.text = "🏆 KẾT QUẢ ĐẠT ĐƯỢC"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = C_GREEN
    p.space_after = Pt(12)

    concls = [
        "Ứng dụng thành công các nguyên lý Hệ điều hành (Đa luồng, Đồng bộ, Lập lịch, I/O) vào bài toán xử lý video thời gian thực.",
        "Hệ thống chạy mượt mà, triệt tiêu độ trễ tích lũy và không gây nghẽn giao diện người dùng.",
        "Tiết kiệm hơn 70% chi phí gọi mô hình AI nhờ bộ lọc chuyển động lưới cục bộ 8×6.",
        "Giao diện trực quan, hỗ trợ đầy đủ thống kê, hỏi đáp và xuất dữ liệu."
    ]
    for c in concls:
        p = tf12_1.add_paragraph()
        p.text = "✔ " + c
        p.font.size = Pt(11)
        p.font.color.rgb = C_WHITE
        p.space_after = Pt(8)

    # Khối Cảm ơn & Q&A
    add_card(s12, Inches(6.9), Inches(1.8), Inches(5.6), Inches(5.0), bg=RGBColor(18, 30, 56), border=C_CYAN)
    b12_2 = s12.shapes.add_textbox(Inches(7.2), Inches(2.2), Inches(5.0), Inches(4.2))
    tf12_2 = b12_2.text_frame
    tf12_2.word_wrap = True

    p = tf12_2.paragraphs[0]
    p.text = "XIN CHÂN THÀNH CẢM ƠN THẦY CÔ VÀ CÁC BẠN ĐÃ LẮNG NGHE!"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = C_WHITE
    p.space_after = Pt(16)

    p = tf12_2.add_paragraph()
    p.text = "❓ HỘI ĐỒNG ĐẶT CÂU HỎI (Q&A)"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = C_CYAN
    p.space_after = Pt(12)

    qa_hints = [
        "Sẵn sàng demo trực tiếp webcam và video thực nghiệm.",
        "Sẵn sàng giải trình chi tiết mã nguồn về Đa luồng, Condition Variable, Mutex Lock và Lập lịch Priority Aging."
    ]
    for q in qa_hints:
        p = tf12_2.add_paragraph()
        p.text = "👉 " + q
        p.font.size = Pt(11)
        p.font.color.rgb = C_MUTED
        p.space_after = Pt(8)

    add_notes(s12, "Em xin kết thúc bài thuyết trình ở đây. Nhóm em rất mong nhận được những đóng góp quý báu và câu hỏi từ quý Thầy Cô trong Hội đồng!")

    prs.save(output_path)
    print(f"Presentation saved successfully to {output_path}")

if __name__ == "__main__":
    build_presentation()
