# Lời Thuyết Trình Đầy Đủ — Talking Pictures for the Blind

> **Hướng dẫn:** Đọc tự nhiên theo đúng thứ tự Slide 1 → Slide 12. Các phần trong ngoặc đơn là gợi ý chỉ tay vào biểu đồ/thẻ trên màn hình.

---

### Slide 1 — Trang bìa
> *" Hôm nay nhóm em xin trình bày đề tài đồ án môn Xử lý Ngôn ngữ Tự nhiên mang tên **Talking Pictures for the Blind** — xây dựng hệ thống mô tả hình ảnh sách giáo khoa tiếng Việt và chuyển thành giọng nói hỗ trợ người khiếm thị."*

### Slide 2 — Nội dung trình bày
> *"Bài trình bày của nhóm em gồm 6 phần chính: đầu tiên là động lực và phát biểu bài toán; thứ hai là ví dụ thực tế từ sách giáo khoa; thứ ba là cơ sở khoa học quốc tế; thứ tư là dữ liệu và tiền xử lý; thứ năm là mô hình đề xuất; và cuối cùng là kế hoạch thực nghiệm cùng tài liệu tham khảo."*

### Slide 3 — 01. Động lực thực tế *(Chỉ sang biểu đồ `01` bên phải)*
> *"Đi vào phần đầu tiên về động lực thực tế. Theo số liệu của Tổ chức Y tế Thế giới WHO, toàn cầu hiện có ít nhất **2,2 tỷ** người sống với suy giảm thị lực, trong đó hơn **1 tỷ** trường hợp có thể phòng ngừa hoặc chưa được điều trị, và tỷ lệ ở các nước thu nhập thấp đến trung bình cao gấp **4 lần**. Nhìn vào biểu đồ `01` bên phải, phần lớn các ca này đến từ lão thị (826 triệu), đục thủy tinh thể (94 triệu) và tật khúc xạ (88,4 triệu). Trong bối cảnh học tập, các trình đọc màn hình truyền thống chỉ đọc được văn bản thuần, nên hoàn toàn bỏ sót hình ảnh minh họa và bài tập trực quan trong sách giáo khoa."*

### Slide 4 — 02. Bài toán và Phạm vi *(Chỉ theo luồng Trái → Giữa → Phải)*
> *"Từ khoảng trống đó, nhóm phát biểu bài toán như sơ đồ trên slide. **Đầu vào** là ảnh trang sách giáo khoa tiếng Việt. Hệ thống sẽ sinh ra **hai mức mô tả**: mức 1 là bản tóm tắt ngắn khoảng 30 đến 43 từ giúp người dùng nghe lướt nhanh xem trang sách nói về gì; mức 2 là bản mô tả chi tiết cả bố cục lẫn chữ viết bên trong, sau đó đưa qua bộ **chuyển giọng nói tiếng Việt**. Về **phạm vi**, đồ án tập trung vào sách giáo khoa in ấn tiếng Việt, chưa xét chữ viết tay tự do hay video."*

### Slide 5 — 03. Ví dụ từ sách giáo khoa *(Chỉ sang hình `02` bên trái, rồi 2 thẻ bên phải)*
> *"Để thấy rõ độ khó của bài toán, hình `02` bên trái trích 2 trang thật từ bộ Cánh Diều trong dữ liệu. Ở trên là **Toán lớp 1 trang 15**: mô hình phải đếm chính xác số lượng rau củ, đồ vật trong nhà bếp và bỏ qua logo chìm của nhà xuất bản. Ở dưới là **Tự nhiên và Xã hội lớp 3 trang 12**: mô hình phải đọc đúng trình tự khung tranh và trích xuất chính xác lời thoại tiếng Việt của nhân vật."*

### Slide 6 — 04. Cơ sở khoa học *(Chỉ từng mốc 2020 → 2023 → 2024 và bảng `03`)*
> *"Tiếp theo là cơ sở khoa học quốc tế. Bảng `03` bên phải đối chiếu sự khác biệt cốt lõi: các bộ dữ liệu phổ thông như MS-COCO chủ yếu là ảnh đẹp và không yêu cầu đọc chữ. Trong khi đó, công trình **VizWiz tại ECCV 2020** với hơn 39.000 ảnh do người khiếm thị chụp đã chứng minh đọc chữ thực tế trên ảnh là nhu cầu bắt buộc. Về mô hình, **BLIP-2 tại ICML 2023** kết nối tốt với mô hình ngôn ngữ lớn nhưng thu phóng ảnh cố định làm mờ chữ nhỏ; còn **Qwen2-VL (2024)** xử lý độ phân giải linh hoạt nên giữ nguyên được chi tiết chữ và bố cục trang sách."*

### Slide 7 — 05. Quy mô dữ liệu tiếng Việt *(Chỉ 4 ô số ở trên → biểu đồ `04` ở dưới)*
> *"Về dữ liệu, nhóm sử dụng bộ dữ liệu tiếng Việt gồm **2.589 trang sách** từ 20 đầu sách: **1.237** trang Cánh Diều, **718** trang Chân Trời Sáng Tạo và **634** trang Kết Nối Tri Thức. Như biểu đồ `04` bên dưới thể hiện, dù mỗi trang đều có 2 mức nhãn, nhưng độ dài chênh lệch rất lớn: bản chi tiết ở nhóm Chân Trời Sáng Tạo và Kết Nối Tri Thức trung bình tới **743 từ**, trong khi Cánh Diều là **272 từ**."*

### Slide 8 — 06. Xử lý dữ liệu trước huấn luyện *(Chỉ lần lượt 4 thẻ từ 01 → 04)*
> *"Từ kết quả kiểm toán đó, nhóm thiết kế 4 bước tiền xử lý trước khi huấn luyện: thứ nhất là **lọc trang rỗng**, loại bỏ 5 trang trắng không có nội dung trong bộ Cánh Diều; thứ hai là **cân bằng độ dài** để xử lý chênh lệch từ 272 từ đến hơn 740 từ; thứ ba là **giữ độ phân giải**, đồng bộ định dạng ảnh và giữ nguyên tỷ lệ gốc để không mất nét chữ; và thứ tư là **chống rò rỉ dữ liệu**, chia tập huấn luyện và kiểm thử tách biệt theo 20 đầu sách chứ không chia ngẫu nhiên theo trang."*

### Slide 9 — 07. Mô hình đối chứng và Cải tiến *(Chỉ thẻ Mô hình gốc → Đề xuất → sơ đồ `05`)*
> *"Chuyển sang phần mô hình. Nhóm xây dựng hai nhánh đối chứng rõ ràng: **Mô hình gốc** là BLIP-2 hoặc Qwen2-VL chưa tinh chỉnh, thu phóng ảnh cố định và chỉ sinh một mức mô tả. **Hướng đề xuất cải tiến** là tinh chỉnh **Qwen2-VL bằng LoRA** trên tập dữ liệu đã làm sạch, giữ nguyên độ phân giải gốc, sinh tách biệt hai mức mô tả rồi đưa qua bộ phát giọng nói tiếng Việt như sơ đồ `05` bên phải."*

### Slide 10 — 08. Kế hoạch thực nghiệm và Đánh giá *(Chỉ 3 cột)*
> *"Để đánh giá toàn diện, nhóm kết hợp 3 lớp tiêu chí. Về **độ đo tự động**, nhóm dùng BLEU, ROUGE-L, CIDEr và **BERTScore** để đo đúng ngữ nghĩa tiếng Việt. Về **đánh giá tiếp cận**, nhóm đối chiếu chuẩn **WCAG 2.1**, kiểm tra độ chính xác chữ đọc và đảm bảo mô hình không bịa chi tiết. Cuối cùng trong phần **phân tích kết quả**, nhóm sẽ so sánh trực tiếp với mô hình gốc, đánh giá đóng góp của từng thành phần và phân tích sâu các ca lỗi khó như bài đếm số lượng, truyện tranh hay logo chìm."*

### Slide 11 — 09. Hướng phát triển và Tài liệu tham khảo
> *"Trong tương lai, nhóm hướng tới 3 mở rộng thực tế: thử nghiệm trên ảnh chụp điện thoại bị mờ và nghiêng góc, nén mô hình để phản hồi giọng nói tức thời, và hỗ trợ hỏi đáp trực tiếp trên từng vùng trang sách. Phía dưới là các tài liệu tham khảo chính thống từ WHO, ECCV 2020, ICML 2023, Qwen2-VL và chuẩn W3C WCAG 2.1."*

### Slide 12 — Xin cảm ơn
> *"Phần trình bày của nhóm em đến đây là kết thúc. Em xin cảm ơn cô và các bạn đã lắng nghe, nhóm em rất mong nhận được góp ý và câu hỏi thảo luận ạ."*
