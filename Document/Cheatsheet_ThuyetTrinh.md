# Cheatsheet Thuyết Trình & Phản Biện: Talking Pictures for the Blind

> **Mục tiêu:** Nắm chắc 100% logic từng slide, hiểu sâu bản chất kỹ thuật (từ dữ liệu, mô hình đến độ đo) và trả lời gọn, chắc mọi câu hỏi phản biện của giảng viên.

---

## 1. Kịch bản lời nói bám sát từng Slide (Đọc/nói tự nhiên khi trình bày)

### Slide 1 — Trang bìa
> *"Em chào cô và các bạn. Hôm nay nhóm em trình bày đề tài đồ án môn Xử lý Ngôn ngữ Tự nhiên mang tên **Talking Pictures for the Blind** — xây dựng hệ thống mô tả hình ảnh sách giáo khoa tiếng Việt và chuyển thành giọng nói hỗ trợ người khiếm thị."*

### Slide 2 — Nội dung trình bày
> *"Bài trình bày gồm 6 phần chính: (1) Động lực và bài toán, (2) Ví dụ thực tế từ sách giáo khoa, (3) Cơ sở khoa học quốc tế, (4) Dữ liệu và tiền xử lý, (5) Mô hình đề xuất, và cuối cùng là (6) Kế hoạch thực nghiệm cùng tài liệu tham khảo."*

### Slide 3 — 01. Động lực thực tế *(Chỉ sang biểu đồ `[01]` bên phải)*
> *"Về động lực, theo thống kê của Tổ chức Y tế Thế giới WHO, toàn cầu hiện có ít nhất **2,2 tỷ** người suy giảm thị lực, trong đó hơn **1 tỷ** ca chưa được điều trị và tỷ lệ ở các nước thu nhập thấp đến trung bình cao gấp **4 lần**. Như biểu đồ `[01]` bên phải thể hiện, phần lớn đến từ lão thị (826 triệu), đục thủy tinh thể (94 triệu) và tật khúc xạ (88,4 triệu). Trong học tập, trình đọc màn hình truyền thống chỉ đọc được chữ thuần, nên hoàn toàn bỏ sót tranh minh họa và bài tập trực quan trong sách giáo khoa."*

### Slide 4 — 02. Bài toán và Phạm vi *(Chỉ theo luồng Trái → Giữa → Phải)*
> *"Từ đó, nhóm phát biểu bài toán như sơ đồ: **Đầu vào** là ảnh trang sách giáo khoa tiếng Việt. Hệ thống sinh ra **hai mức mô tả**: mức 1 là bản tóm tắt ngắn khoảng 30 đến 43 từ để người dùng nghe lướt nhanh; mức 2 là bản mô tả chi tiết cả bố cục lẫn chữ viết bên trong, rồi chuyển thành **giọng nói tiếng Việt**. **Phạm vi** đồ án tập trung vào sách giáo khoa in ấn, chưa xét chữ viết tay tự do hay video."*

### Slide 5 — 03. Ví dụ từ sách giáo khoa *(Chỉ sang hình `[02]` bên trái, rồi 2 thẻ bên phải)*
> *"Để thấy rõ độ khó thực tế, hình `[02]` trích 2 trang thật từ bộ Cánh Diều trong dữ liệu. Ở trên là **Toán lớp 1 trang 15**: mô hình phải đếm đúng số lượng rau củ, đồ vật trong bếp và bỏ qua logo chìm của nhà xuất bản. Ở dưới là **Tự nhiên và Xã hội lớp 3 trang 12**: mô hình phải đọc đúng trình tự khung tranh và lời thoại tiếng Việt của nhân vật."*

### Slide 6 — 04. Cơ sở khoa học *(Chỉ từng mốc 2020 → 2023 → 2024 và bảng `[03]`)*
> *"Về cơ sở khoa học, bảng `[03]` đối chiếu sự khác biệt cốt lõi: bộ dữ liệu phổ thông như MS-COCO chỉ dùng ảnh đẹp và không cần đọc chữ. Trong khi đó, **VizWiz tại ECCV 2020** với hơn 39.000 ảnh do người khiếm thị chụp đã chứng minh nhu cầu bắt buộc là đọc chữ thực tế trên ảnh. Về mô hình, **BLIP-2 tại ICML 2023** mạnh về mô tả tổng quát nhưng thu phóng ảnh cố định làm mờ chữ nhỏ; còn **Qwen2-VL (2024)** xử lý độ phân giải linh hoạt nên giữ nguyên được nét chữ và bố cục trang sách."*

### Slide 7 — 05. Quy mô dữ liệu tiếng Việt *(Chỉ 4 ô số ở trên → biểu đồ `[04]` ở dưới)*
> *"Hiện nhóm sử dụng bộ dữ liệu tiếng Việt gồm **2.589 trang sách** từ 20 đầu sách: **1.237** trang Cánh Diều, **718** trang Chân Trời Sáng Tạo và **634** trang Kết Nối Tri Thức. Như biểu đồ `[04]` bên dưới, mỗi trang đều có 2 mức nhãn, nhưng độ dài chênh lệch rất lớn: bản chi tiết ở nhóm Chân Trời Sáng Tạo và Kết Nối Tri Thức trung bình tới **743 từ**, trong khi Cánh Diều là **272 từ**."*

### Slide 8 — 06. Xử lý dữ liệu trước huấn luyện *(Chỉ lần lượt 4 thẻ 01 → 04)*
> *"Trước khi huấn luyện, nhóm thực hiện 4 bước tiền xử lý:
> - **01 Lọc trang rỗng:** Loại bỏ **5 trang trắng** không có nội dung phát hiện trong bộ Cánh Diều.
> - **02 Cân bằng độ dài:** Xử lý sự chênh lệch mô tả chi tiết từ 272 từ đến hơn 740 từ.
> - **03 Giữ độ phân giải:** Đồng bộ định dạng PNG/JPG và giữ nguyên tỷ lệ khung hình gốc để không mất nét chữ.
> - **04 Chống rò rỉ:** Chia tập huấn luyện và kiểm thử tách biệt theo **20 đầu sách**, không chia ngẫu nhiên theo trang."*

### Slide 9 — 07. Mô hình đối chứng và Cải tiến *(Chỉ thẻ Mô hình gốc → Đề xuất → sơ đồ `[05]`)*
> *"Nhóm thiết kế thực nghiệm đối chứng rõ ràng: **Mô hình gốc** là BLIP-2 hoặc Qwen2-VL chưa tinh chỉnh, thu phóng ảnh cố định và chỉ sinh một mức mô tả. **Hướng đề xuất cải tiến** là tinh chỉnh **Qwen2-VL bằng LoRA** trên dữ liệu đã làm sạch, giữ độ phân giải gốc, sinh tách biệt hai mức mô tả và đưa qua bộ phát giọng nói tiếng Việt như sơ đồ `[05]`."*

### Slide 10 — 08. Kế hoạch thực nghiệm và Đánh giá *(Chỉ 3 cột)*
> *"Về đánh giá, nhóm kết hợp 3 lớp:
> - **Độ đo tự động:** Dùng BLEU, ROUGE-L, CIDEr và đặc biệt là **BERTScore** để đo đúng ngữ nghĩa tiếng Việt.
> - **Đánh giá tiếp cận:** Đối chiếu chuẩn **WCAG 2.1**, kiểm tra độ chính xác chữ đọc và đảm bảo không bịa chi tiết.
> - **Phân tích kết quả:** So sánh trực tiếp với mô hình gốc, đánh giá đóng góp từng thành phần và phân tích nhóm lỗi khó như bài đếm, truyện tranh hay logo chìm."*

### Slide 11 — 09. Hướng phát triển và Tài liệu tham khảo
> *"Sau đồ án, nhóm hướng tới 3 mở rộng: thử nghiệm trên ảnh chụp điện thoại bị mờ và nghiêng góc, nén mô hình để phản hồi giọng nói tức thời, và hỗ trợ hỏi đáp trực tiếp trên từng vùng trang sách. Bên dưới là các nguồn tham khảo chính thống từ WHO, ECCV 2020, ICML 2023, Qwen2-VL và chuẩn W3C WCAG 2.1."*

### Slide 12 — Xin cảm ơn
> *"Phần trình bày của nhóm em đến đây là kết thúc. Cảm ơn cô và các bạn đã lắng nghe, nhóm em rất mong nhận được góp ý và câu hỏi thảo luận ạ."*

---

## 2. Kiến thức cốt lõi cần nắm (Giải thích đơn giản, đúng bản chất)

### A. Các mô hình (Vision-Language Models — VLM)
- **BLIP-2 (Li et al., ICML 2023):**
  - *Cấu trúc:* Gồm **Image Encoder** (đông cứng) + **Q-Former** (bộ lọc/cầu nối nhẹ) + **LLM** (đông cứng).
  - *Điểm yếu trên SGK:* Thường resize ảnh đầu vào về kích thước vuông cố định (vd `224×224` hoặc `364×364`) → chữ nhỏ và số trên trang SGK bị mờ, dễ đọc sai.
- **Qwen2-VL (Wang et al., 2024):**
  - *Điểm mạnh quyết định:* Cơ chế **Naive Dynamic Resolution** cho phép đưa ảnh vào theo đúng tỷ lệ và độ phân giải gốc (tự chia thành số lượng visual token tương ứng), nên đọc chữ tiếng Việt nhỏ, bảng biểu và bố cục nhiều khung rất tốt.
- **LoRA (Low-Rank Adaptation):**
  - *Là gì:* Thay vì cập nhật toàn bộ hàng tỷ tham số của mô hình (rất tốn VRAM và dễ quên kiến thức gốc), LoRA đóng băng mô hình gốc và chỉ huấn luyện thêm các ma trận rank thấp nhỏ gọn chèn vào các lớp Attention.
  - *Lợi ích:* Chạy được trên GPU phổ thông (như Colab/T4/A100), huấn luyện nhanh trên 2.589 mẫu mà vẫn giữ khả năng đọc tiếng Việt của mô hình gốc.

### B. Các độ đo đánh giá (Metrics) — Mỗi độ đo đo cái gì?
1. **BLEU:** Đo độ trùng khớp *n-gram* (cụm 1–4 từ) giữa câu sinh ra và câu chuẩn. *Hạn chế:* Khắt khe với từ đồng nghĩa tiếng Việt.
2. **ROUGE-L:** Dựa trên chuỗi con chung dài nhất (LCS) — rất tốt để kiểm tra mô hình có **nhắc đủ từ khóa/đề bài OCR** theo đúng thứ tự hay không.
3. **CIDEr:** Trọng số hóa n-gram bằng **TF-IDF** (từ hiếm mang nhiều thông tin như *"cà tím"*, *"bong bóng thoại"* được cộng điểm cao hơn từ nối *"của"*, *"và"*). Đây là độ đo chuẩn của bài toán Image Captioning.
4. **BERTScore:** So sánh độ tương đồng ngữ nghĩa dựa trên vector embedding thay vì khớp mặt chữ — cực kỳ quan trọng cho tiếng Việt vì cùng 1 ý có thể diễn đạt nhiều cách.
5. **W3C WCAG 2.1 (SC 1.1.1 — Non-text Content):** Tiêu chuẩn quốc tế về khả năng tiếp cận: mô tả phải truyền tải đúng **mục đích và thông tin tương đương** của hình ảnh cho người không nhìn thấy.

---

## 3. Bộ câu hỏi phản biện thường gặp & Cách trả lời chắc chắn

**Câu 1: Tại sao không chia Train/Dev/Test ngẫu nhiên theo từng trang cho đều?**
> **Trả lời:** Các trang trong cùng một cuốn sách giáo khoa có phong cách vẽ, font chữ, bố cục bài tập và watermark giống hệt nhau. Nếu chia ngẫu nhiên theo trang, mô hình có thể "nhớ" phong cách trang bên cạnh (data leakage), làm điểm test cao ảo. Chia theo **20 đầu sách** đảm bảo tập test kiểm tra đúng khả năng tổng quát hóa sang sách mới.

**Câu 2: Tại sao phải tách làm 2 mức `caption_short` và `caption_detail`?**
> **Trả lời:** Vì nhu cầu nghe của người khiếm thị khác nhau theo ngữ cảnh: `caption_short` (~30–43 từ) giúp người dùng **lướt nhanh** xem trang này nói về gì trước khi quyết định có nghe tiếp hay không; `caption_detail` (~272–743 từ) cung cấp **đầy đủ nội dung học tập** (đề bài, số lượng, lời thoại).

**Câu 3: Bộ dữ liệu SGK chỉ là ảnh phẳng, vậy có thực tế cho người khiếm thị ngoài đời không?**
> **Trả lời:** Đây là lý do nhóm đặt **VizWiz-Captions (ECCV 2020)** làm cơ sở đối chứng và đưa việc mở rộng sang ảnh chụp điện thoại bị mờ/nghiêng vào **Hướng phát triển**. Trong phạm vi đồ án hiện tại, tập trung giải quyết bài toán **tiếp cận tài liệu học tập (SGK tiếng Việt)** — vốn là nhu cầu rất lớn và có sẵn bộ dữ liệu chuẩn 2.589 mẫu để huấn luyện bài bản.

**Câu 4: Làm sao kiểm soát việc VLM "bịa" chi tiết (Hallucination) khi mô tả cho người khiếm thị?**
> **Trả lời:** Thứ nhất, giữ độ phân giải gốc (Dynamic Resolution) để mô hình nhìn rõ chữ thay vì đoán mò. Thứ hai, ngoài độ đo tự động, nhóm bổ sung **đánh giá định tính / LLM-as-a-judge** chấm riêng tiêu chí *Không bịa chi tiết* và *Độ chính xác OCR* trên các nhóm khó (bài đếm số lượng, truyện tranh nhiều khung).

**Câu 5: Khi làm sạch dữ liệu, nhóm đã phát hiện lỗi gì cụ thể?**
> **Trả lời:** Khi kiểm toán trực tiếp 2.589 mẫu, nhóm phát hiện **5 trang trắng hoàn toàn** trong tập *Cánh Diều* (ví dụ `SGK_CanhDieu_DaoDuc_1_page_002` có nhãn `"Trang trắng, không có nội dung."`), sự chênh lệch lớn về độ dài nhãn (trung bình 743 từ ở CTST/KNTT so với 272 từ ở Cánh Diều), và việc trộn lẫn định dạng `.jpg`/`.png` kèm watermark nền.
