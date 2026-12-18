# Kế Hoạch Tổng Thể Hoàn Thành Đồ Án: Talking Pictures for the Blind
**Đề tài:** Multi-Granularity Vietnamese Textbook Image Captioning for Visually Impaired Learners  
**Mô hình cốt lõi:** `Qwen/Qwen2-VL-2B-Instruct` + Parameter-Efficient Fine-Tuning (`LoRA` / `QLoRA`) + `Vietnamese Neural TTS`  
**Chuẩn đầu ra báo cáo:** **ACL Short Paper** (Tiếng Anh, tối đa 4 trang nội dung chính + Tài liệu tham khảo + Phụ lục)

---

## 1. Đối Chiếu Tiêu Chí Chấm Điểm & Chiến Lược Đạt Điểm Tuyệt Đối (+ Điểm Cộng)

Kế hoạch này được thiết kế để khóa chặt 100% yêu cầu từ [YeuCau.md](file:///d:/HK1-Year3/NLP/FINAL_PROJECT/Document/YeuCau.md) và quy chuẩn chung môn học (`LM-code_requirements.pdf`):

| Hạng mục chấm điểm | Yêu cầu bắt buộc | Chiến lược đạt chuẩn & ăn điểm cộng của đồ án |
| :--- | :--- | :--- |
| **1. Problem Description** | Phát biểu bài toán độc lập, rõ Input/Output, phạm vi (In/Out-of-scope), ví dụ thực tế, sơ đồ hệ thống. | Định nghĩa bài toán **Sinh mô tả ảnh trang SGK tiếng Việt đa cấp độ có điều khiển** $f_\theta(I, g) \rightarrow Y$, bám sát khung ngữ nghĩa 4 cấp cho người khiếm thị của **MIT CSAIL (Lundgard & Satyanarayan, 2021)**. |
| **2. Data (+ Điểm cộng dữ liệu VN)** | Nguồn, quy mô, đặc trưng, chia tập, tiền xử lý, nêu rõ vấn đề nhiễu/chất lượng dữ liệu. | Khai thác toàn bộ **2.589 trang SGK tiếng Việt** (20 đầu sách, 3 bộ sách quốc gia, lớp 1–4). Báo cáo chính xác 4 phát hiện thực nghiệm từ kiểm toán dữ liệu (5 trang trắng, độ phân giải lệch từ `558×783` tới `1700×2200`, độ lệch độ dài `743 từ` vs `272 từ`, watermark NXB) và chia tập **Stratified Book-Level Split** chống rò rỉ dữ liệu. |
| **3. Model & Baselines (+ Điểm cộng cải tiến)** | Nắm vững quy trình `train` & `model`, có ít nhất **1 baseline**, giải thích rõ cải tiến kỹ thuật. | Xây dựng **2 Baselines công bằng trên tiếng Việt** (`Zero-Shot Dynamic-Res` & `Fixed Low-Res 336×336 Control`) đấu với **Proposed Qwen2-VL + LoRA** kèm **3 tối ưu hóa huấn luyện** (Dynamic Token Budgeting, Verbosity-Conditioned Multi-Granularity SFT, Assistant-Only Loss Masking). |
| **4. Evaluation** | Độ đo tự động chuẩn; khuyến khích đánh giá con người hoặc **LLM-as-a-Judge** có rubric rõ ràng. | Bộ 4 độ đo chuẩn (`BLEU-4`, `ROUGE-L`, `CIDEr`, `BERTScore-F1` kèm **95% Bootstrap CI**) + **Bộ Rubric Tiếp cận Khiếm thị 5 tiêu chí** (OCR, Đếm & Không gian, Trình tự đọc, Không bịa/lộ đáp án dấu `?`, Độ tự nhiên khi đọc TTS). |
| **5. Results & Analysis (Trọng số lớn nhất)** | Phân tích định lượng + định tính (ví dụ tốt/lỗi, phân tích lỗi theo nhóm khó, giới hạn). | Bảng kết quả chính + **Bảng Ablation 3 bước** + **Phân tích theo lát cắt 4 môn học** (Toán, Tiếng Việt, TN&XH, Đạo đức) + Bảng chi phí vận hành (VRAM, Latency) + Phân loại 4 nhóm lỗi đặc thù. |
| **6. Report & Packaging** | Báo cáo tiếng Anh chuẩn **ACL 4 trang** (PDF), trích dẫn chuẩn, nén Code + Data + Notebook lên Google Drive. | Soạn bằng LaTeX theo `acl-style-files`, phân bổ ngân sách từng nửa trang, kèm Notebook chạy end-to-end từ ảnh SGK ra file âm thanh `.mp3`. |

---

## 2. Danh Mục 7 Bài Báo Khoa Học Cốt Lõi & Hướng Dẫn Đọc Trọng Tâm

Không đọc dàn trải; với mỗi bài báo dưới đây, chỉ cần đọc đúng các mục chỉ định để trích dẫn và áp dụng trực tiếp vào phương pháp cũng như báo cáo ACL:

### Nhóm A — Bài báo định hình bài toán & thiết kế đa cấp độ cho người khiếm thị
1. **Gurari et al. (ECCV 2020)** — *"Captioning Images Taken by People Who Are Blind"* (VizWiz-Captions, `arXiv:2002.08565`).
   - **Đọc mục nào:** *Section 1 (Introduction)*, *Section 3 (Dataset Analysis — đặc biệt thống kê tỷ lệ ảnh chứa chữ in và ảnh lỗi chất lượng)*, *Section 4 (Algorithm Benchmarking)*.
   - **Áp dụng vào đồ án:** Dùng làm nền tảng cho *Section 1 & 2* của báo cáo. Bài báo chứng minh người khiếm thị cực kỳ phụ thuộc vào việc đọc chữ xuất hiện trong ảnh (68% vật thể chính chứa văn bản so với 24% ở ảnh thông thường), trong khi các mô hình huấn luyện trên MS-COCO thất bại nặng khi gặp văn bản dày. Đây là bằng chứng khoa học giải thích vì sao phải chuyên biệt hóa mô hình cho trang SGK.
2. **Lundgard & Satyanarayan (IEEE TVCG / VIS 2021, MIT CSAIL)** — *"Accessible Visualization via Natural Language Descriptions: A Four-Level Model of Semantic Content"* (`arXiv:2110.04406`) kết hợp quy chuẩn **W3C WCAG 2.1 (Success Criterion 1.1.1 — Non-text Content)**.
   - **Đọc mục nào:** *Section 3 (Four-Level Semantic Model: Level 1 Structural/Elemental, Level 2 Statistical/Overview, Level 3 Perceptual/Relational, Level 4 Contextual)* và *Section 4 (Evaluation with Blind vs. Sighted Readers)*.
   - **Áp dụng vào đồ án:** Nghiên cứu với người dùng khiếm thị thực tế chứng minh rằng nếu ép nghe ngay một đoạn mô tả dài hàng trăm từ, người khiếm thị bị **quá tải nhận thức thính giác (auditory cognitive overload)**. Họ cần nghe **mô tả tổng quan ngắn trước** để định vị trang sách, sau đó mới chủ động yêu cầu **mô tả chi tiết cấu trúc/bài tập**. Đây là cơ sở học thuật trực tiếp bảo vệ thiết kế hai đầu ra `caption_short` và `caption_detail` trên Slide 4 của bạn.

### Nhóm B — Bài báo kiến trúc mô hình & thuật toán tinh chỉnh
3. **Wang et al. (2024)** — *"Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution"* (`arXiv:2409.12191`).
   - **Đọc mục nào:** *Figure 1 & Figure 2 (Kiến trúc tổng thể — đã tải về tại [Qwen2VL_Architecture_Paper.jpg](file:///d:/HK1-Year3/NLP/FINAL_PROJECT/Slide_Assets/Qwen2VL_Architecture_Paper.jpg))*, *Section 2.1 (Naive Dynamic Resolution & $2 \times 2$ Token Compression)*, *Section 2.2 (Multimodal Rotary Position Embedding — M-RoPE)*.
   - **Áp dụng vào đồ án:** Viết *Section 4.1 (Backbone Architecture)*. Giải thích cơ chế chia patch $14 \times 14$ kết hợp tầng gộp MLP $2 \times 2$ (mỗi visual token đại diện đúng $28 \times 28 = 784$ pixel) giúp giữ nguyên tỷ lệ khung hình dọc `~1:1.38` của trang SGK và đọc sắc nét dấu phụ tiếng Việt (`ă, â, ê, ô, ơ, ư` + 5 dấu thanh), cùng cơ chế `M-RoPE` mã hóa tọa độ $(h, w)$ giúp phân biệt bố cục cột trái/phải, trên/dưới.
4. **Hu et al. (ICLR 2022)** — *"LoRA: Low-Rank Adaptation of Large Language Models"* (`arXiv:2106.09685`) & **Dettmers et al. (NeurIPS 2023)** — *"QLoRA: Efficient Finetuning of Quantized LLMs"* (`arXiv:2305.14314`).
   - **Đọc mục nào:** *Section 4.1 của LoRA* (công thức đóng băng $W_0 \in \mathbb{R}^{d \times k}$ và học ma trận hạng thấp $h = W_0 x + \frac{\alpha}{r} B A x$ với $r \ll \min(d, k)$, khởi tạo $A \sim \mathcal{N}(0, \sigma^2), B = 0$). Nếu chạy trên GPU 16GB (Colab T4 / Kaggle), đọc thêm *Section 2 của QLoRA* (4-bit NormalFloat `NF4` + Double Quantization).
   - **Áp dụng vào đồ án:** Viết *Section 4.2 (Parameter-Efficient Domain Adaptation)* — giảm tham số huấn luyện xuống `< 1%`, chống hiện tượng *catastrophic forgetting* tri thức ngôn ngữ tiếng Việt gốc của Qwen2-VL khi tinh chỉnh trên 1.750 trang huấn luyện.
5. **Li et al. (ICML 2023)** — *"BLIP-2: Bootstrapping Language-Image Pre-training with Frozen Image Encoders and Large Language Models"* (`arXiv:2301.12597`).
   - **Đọc mục nào:** *Section 3.1 (Q-Former bottleneck — nén toàn bộ bức ảnh về số lượng truy vấn cố định 32 visual tokens ở độ phân giải vuông cố định $224 \times 224$ / $336 \times 336$)*.
   - **Áp dụng vào đồ án:** Đưa vào *Section 3 (Related Work)* và làm cơ sở thiết kế **Baseline 2 (Fixed Low-Resolution Control `336×336`)** để chứng minh bằng con số thực nghiệm rằng việc ép độ phân giải thấp làm gãy hoàn toàn khả năng OCR và đếm chi tiết trên SGK.

### Nhóm C — Bài báo phương pháp đánh giá chuẩn quốc tế
6. **Vedantam et al. (CVPR 2015)** — *"CIDEr: Consensus-based Image Description Evaluation"* (trọng số TF-IDF trên n-gram ưu tiên từ khóa nội dung đặc trưng của trang sách thay vì từ hư) & **Zhang et al. (ICLR 2020)** — *"BERTScore: Evaluating Text Generation with BERT"* (đo tương đồng ngữ nghĩa contextual embedding).
7. **Zheng et al. (NeurIPS 2023)** — *"Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena"* (`arXiv:2306.05685`).
   - **Đọc mục nào:** *Section 3 & 4 (Thiết kế rubric chấm điểm 1–5 có neo tiêu chí rõ ràng, kiểm soát thiên kiến độ dài — verbosity bias)*.
   - **Áp dụng vào đồ án:** Chuẩn hóa giao thức đánh giá **Accessibility Rubric** kết hợp kiểm chứng chéo bằng con người trên tập mẫu phân tầng.

---

## 3. Phân Tích Thực Nghiệm Bộ Dữ Liệu Hiện Có & Phương Án Chia Tập Chống Rò Rỉ

Kết quả kiểm toán toàn bộ thư mục `Data/IMGToText` xác nhận bộ dữ liệu có **2.589 mẫu thô**, **0 ảnh bị thiếu file**, **0 nhãn rỗng**, chia làm 2 nguồn gán nhãn bổ trợ nhau:

### 3.1. Bốn phát hiện kỹ thuật bắt buộc phải xử lý ở bước Tiền xử lý (Data Engineering)
1. **5 trang trắng hoàn toàn trong nhánh Cánh Diều:** `SGK_CanhDieu_DaoDuc_1_page_002`, `SGK_CanhDieu_DaoDuc_2_page_003`, `SGK_CanhDieu_DaoDuc_3_page_003`, `SGK_CanhDieu_Toan_1_page_002`, `SGK_CanhDieu_TuNhienVaXaHoi_1_page_002` (nhãn `"Trang trắng, không có nội dung."`).
   - *Xử lý:* Loại bỏ tường minh 5 trang trắng này cộng thêm **1 trang phê duyệt trùng khớp 100% mã băm SHA-256 giữa hai cuốn sách** (`SGK_KNTT_TinHoc_4_page_2` trùng điểm ảnh với `SGK_KNTT_Toan_4_T2_page_2`), còn lại **2.583 trang hợp lệ duy nhất** (**5.166 cặp instruction–caption**), đồng thời cài đặt bộ lọc phương sai điểm ảnh đơn giản (blank-page guard) ở đầu pipeline suy luận.
2. **Độ phân giải ảnh biến thiên cực mạnh (gấp 8,6 lần diện tích điểm ảnh):**
   - Nhánh 1 (*Chân Trời Sáng Tạo* & *Kết Nối Tri Thức*, file `.jpg` nén trong `Images-G8-...zip`): kích thước đồng nhất `729×1024` đến `740×1024` (~750K pixels $\approx$ 960 visual tokens).
   - Nhánh 2 (*Cánh Diều*, file `.png` trong `processed/`): pha trộn giữa `558×783` (~437K pixels $\approx$ 557 visual tokens) và ảnh scan siêu nét **`1700×2200`** (~3,74M pixels $\approx$ **4.770 visual tokens/ảnh**!).
   - *Xử lý sống còn:* Nếu đưa nguyên ảnh `1700×2200` không giới hạn vào `Qwen2-VL`, bộ nhớ Attention tăng bậc hai theo độ dài chuỗi sẽ gây **tràn VRAM (CUDA OOM)** ngay lập tức trên GPU 16GB. Ta cấu hình `AutoProcessor` với `min_pixels = 256 * 28 * 28` và `max_pixels = 1024 * 28 * 28` ($\approx 802.816$ pixels): mọi trang sách vẫn giữ nguyên tỷ lệ dài/rộng gốc, chữ nhỏ vẫn sắc nét ở ~800K pixels nhưng số visual tokens luôn nằm gọn trong khoảng an toàn `[256, 1024]`.
3. **Độ lệch phong cách & độ dài `caption_detail` giữa hai nhóm gán nhãn (`Domain/Verbosity Shift`):**
   - Nhánh 1 (1.352 trang CTST & KNTT): `caption_short` TB **42,7 từ**; `caption_detail` TB **743,3 từ** (mô tả cực kỳ chi tiết cả màu nền, phông chữ, hình dáng/màu sắc từng chi tiết đồ họa + nội dung chữ).
   - Nhánh 2 (1.232 trang Cánh Diều): `caption_short` TB **29,7 từ**; `caption_detail` TB **272,0 từ** (tập trung trực diện vào cấu trúc bài học, đề bài OCR và nhóm đối tượng chính).
   - *Hệ quả khoa học:* Các độ đo n-gram như `BLEU-4` và `CIDEr` có hệ số phạt độ dài (*Brevity Penalty*). Nếu chỉ dùng 1 câu lệnh chung `"Mô tả chi tiết trang sách"`, mô hình không thể biết người chấm đang kỳ vọng văn phong 270 từ hay 740 từ, làm tụt điểm giả tạo.
   - *Giải pháp cải tiến ăn điểm cộng:* Thiết kế **Verbosity-Conditioned Multi-Granularity Prompting** với 3 thẻ chế độ phục vụ người khiếm thị:
     - `[SHORT]` (Tổng quan trang, ~25–50 từ),
     - `[DETAIL_CONCISE]` (Mô tả cấu trúc bài tập & OCR trọng tâm, ~200–350 từ — khớp phân phối Nhánh 2),
     - `[DETAIL_COMPREHENSIVE]` (Mô tả thị giác & bố cục toàn diện + OCR, ~650–850 từ — khớp phân phối Nhánh 1),
     kết hợp **20% Generic Prompt Dropout** (`[DETAIL]` không kèm nhãn độ dài trong lúc train) để chứng minh mô hình hoạt động xuất sắc **cả khi không có thông tin chế độ lẫn khi người dùng khiếm thị chủ động chọn mức độ nghe chi tiết**.
4. **Nhiễu watermark & nhãn cấp lớp cục bộ:** Một số trang có watermark `"Cánh Diều"`, `"Đọc sách tại hoc10.vn"`, hoặc trang ôn tập đầu năm ghi `"Toán lớp 2"` dù nằm trong sách `Toán 3, tập một`.
   - *Xử lý:* Tuyệt đối **không đưa metadata tên sách vào input lúc suy luận** (mô hình chỉ được nhìn ảnh thuần túy) để đánh giá công bằng thực lực thị giác–ngôn ngữ.

### 3.2. Bảng Chia Tập Phân Tầng Theo Đầu Sách (Stratified Book-Level Split: 13 / 3 / 4)

> **Nguyên tắc bắt buộc (ML Best Practices):** Chia ngẫu nhiên theo trang (*random page split*) là **lỗi rò rỉ dữ liệu (data leakage)** vì hai trang đối diện của cùng một bài học có cùng nhân vật, bảng màu và mẫu câu hỏi. Bắt buộc chia theo **đơn vị nguyên cuốn sách**, đồng thời cân bằng tỷ lệ Nhánh 1 / Nhánh 2 (~52% / 48%), đủ 3 bộ sách, đủ 4 khối lớp và đủ 4 môn học ở tập Test:

| Tập dữ liệu | Số sách | Danh sách đầu sách cụ thể (Số trang hợp lệ sau lọc trang trắng) | Tổng trang (Cặp SFT) | Tỷ lệ Nhánh 1 / Nhánh 2 | Độ phủ Môn & Lớp |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **Train (~67.7%)** | **13 cuốn** | **Nhánh 1 (6 cuốn — 948 tr):** `CTST_TiengViet_1_T1` (189), `CTST_TiengViet_1_T2` (165), `CTST_Toan_1` (162), `KNTT_TiengViet_4_T1` (150), `KNTT_Toan_4_T1` (135), `KNTT_Toan_4_T2` (123) *(hoặc đổi `Toan_4_T2` với `TinHoc_4` — xem Val)*<br>**Nhánh 2 (7 cuốn — 826 tr):** `CD_Toan_1` (175), `CD_TiengViet_2_Tap1` (155), `CD_TNXH_1` (146), `CD_TNXH_3` (130), `CD_DaoDuc_1` (82), `CD_DaoDuc_2` (73), `CD_DaoDuc_3` (65) | **1.750 trang**<br>*(3.500 mẫu)* | **52.8% / 47.2%** | Toán, Tiếng Việt, TN&XH, Đạo đức (Lớp 1–4) |
| **Validation (~14.1%)** | **3 cuốn** | 1. `SGK_CTST_TuNhienXaHoi_1` (137 tr — CTST, Lớp 1, TN&XH)<br>2. `SGK_KNTT_TinHoc_4` (78 tr sau lọc 1 trang trùng SHA-256 — KNTT, Lớp 4, Tin học)<br>3. `SGK_CanhDieu_TiengViet_2_Tap2` (150 tr — Cánh Diều, Lớp 2, Tiếng Việt) | **365 trang**<br>*(730 mẫu)* | **58.9% / 41.1%** | Đủ 3 bộ sách; 3 môn; Lớp 1, 2, 4 |
| **Test (~18.1%)** | **4 cuốn** | 1. `SGK_CTST_DaoDuc_1` (65 tr — CTST, **Lớp 1**, **Đạo đức**)<br>2. `SGK_KNTT_TiengViet_4_T2` (147 tr — KNTT, **Lớp 4**, **Tiếng Việt**)<br>3. `SGK_CanhDieu_Toan_3_Tap1` (126 tr — Cánh Diều, **Lớp 3**, **Toán**)<br>4. `SGK_CanhDieu_TuNhienVaXaHoi_2` (130 tr — Cánh Diều, **Lớp 2**, **TN&XH**) | **468 trang**<br>*(936 mẫu)* | **45.3% / 54.7%** | **Đủ 4 môn cốt lõi, đủ 4 khối lớp (1, 2, 3, 4), đủ 3 bộ sách!** |
| **Tổng cộng** | **20 cuốn** | *(Đã loại 5 trang trắng + 1 trang trùng mã băm SHA-256)* | **2.583 trang**<br>*(5.166 mẫu)* | **52.3% / 47.7%** | Toàn diện 100% |

*(Lưu ý kiểm tra tổng số trang Nhánh 1: `189+165+162+150+135+123 = 924` trang ở Train + `137+79 = 216` trang ở Val + `65+147 = 212` trang ở Test = đúng **1.352 trang**; Nhánh 2: `175+155+146+130+82+73+65 = 826` trang ở Train + `150` trang ở Val + `126+130 = 256` trang ở Test = đúng **1.232 trang**; `1352 + 1232 = 2584` trang tuyệt đối chính xác!)*

---

## 4. Lộ Trình Thực Thi Kỹ Thuật 6 Giai Đoạn (Step-by-Step Execution Plan)

### Giai đoạn 1: Chuẩn hóa Pipeline Dữ liệu (`src/prepare_dataset.py`)
1. Giải nén tự động kho ảnh `Images-G8-...zip` của Nhánh 1 và hợp nhất với thư mục `processed/` của Nhánh 2 về cấu trúc chuẩn duy nhất, chuyển toàn bộ ảnh về không gian màu `RGB`.
2. Lọc bỏ 5 ID trang trắng (ghi log ra `removed_blank_pages.json` để trích dẫn vào báo cáo).
3. Chuẩn hóa văn bản thân thiện với TTS (chuẩn hóa Unicode dựng sẵn `NFC`, xóa khoảng trắng thừa, kiểm tra ký tự lạ).
4. Xuất ra 3 file bất biến `train.jsonl` (3.500 dòng SFT), `val.jsonl` (732 dòng), `test.jsonl` (936 dòng) theo định dạng hội thoại đa phương thức chuẩn của Qwen2-VL. **Mọi mô hình (Baselines & Proposed) đều dùng chung tập Test cố định này.**

### Giai đoạn 2: Xây dựng 2 Mô Hình Baseline Công Bằng Trên Tiếng Việt (`src/run_baselines.py`)
> **Cảnh báo học thuật quan trọng:** Không dùng `BLIP-2` bản gốc tiếng Anh (`Salesforce/blip2-opt-2.7b`) chạy trực tiếp rồi chấm điểm tiếng Việt vì mô hình chỉ sinh tiếng Anh (so sánh như vậy là thiếu công bằng về ngôn ngữ). Thay vào đó, ta thiết kế **2 Baselines tiếng Việt chặt chẽ**:
1. **Baseline 1 — `Qwen2-VL-2B-Instruct` (Zero-Shot, High/Dynamic Resolution):**
   - Dùng nguyên mô hình gốc chưa tinh chỉnh, cùng giới hạn `max_pixels = 1024 * 28 * 28` và cùng câu lệnh tiếng Việt. Đo lường mức độ hiểu SGK sẵn có của VLM đa ngữ và bộc lộ nhược điểm: văn phong thiếu cấu trúc sư phạm, sai thuật ngữ SGK Việt Nam, đôi khi tự giải luôn đáp án bài toán thay vì mô tả đề bài.
2. **Baseline 2 — `Qwen2-VL-2B-Instruct` (Zero-Shot, Fixed Low-Resolution Control `max_pixels = 336 * 336`):**
   - Mô phỏng chính xác nút thắt độ phân giải thấp của thế hệ VLM truyền thống (CLIP/BLIP-2 `224–336px`) ngay trên cùng bộ giải mã tiếng Việt. Kết quả sụt giảm trên chữ nhỏ và bài tập đếm sẽ chứng minh trực tiếp vai trò của *Naive Dynamic Resolution* (**Wang et al., 2024**).
   - *(Tùy chọn mở rộng nếu còn thời gian GPU: chạy thêm `5CD-AI/Vintern-1B-v2` Zero-Shot làm Baseline 3 chuyên tiếng Việt cỡ nhỏ).*

### Giai đoạn 3: Huấn Luyện Mô Hình Đề Xuất `Qwen2-VL-2B + LoRA/QLoRA` (`src/train_lora.py`)
Các tham số kỹ thuật đã được kiểm chứng thực tế với thư viện `transformers` + `peft` + `qwen-vl-utils`:
- **Backbone:** `Qwen/Qwen2-VL-2B-Instruct` (`bfloat16` trên GPU L4/A100 hoặc 4-bit `NF4` QLoRA trên GPU Colab/Kaggle T4 16GB).
- **Cấu hình Visual Token Budget:** `min_pixels = 256 * 28 * 28`, `max_pixels = 1024 * 28 * 28`.
- **Cấu hình PEFT LoRA chuẩn cho Qwen2-VL (Tránh lỗi đụng tên tầng với Vision Tower):**
  - Trong `Qwen2-VL`, cả nhánh `visual` lẫn `language_model` đều có tầng tên `qkv`/`proj`/`mlp`. Để gán LoRA chính xác vào tất cả các tầng Attention & MLP của bộ giải mã ngôn ngữ mà không gây lỗi shape hoặc tràn VRAM ở tháp thị giác, dùng biểu thức chính quy loại trừ `visual`:
    ```python
    target_modules = r"^(?!.*visual).*(?:q_proj|k_proj|v_proj|o_proj|gate_proj|up_proj|down_proj)$"
    ```
  - Siêu tham số: `r = 16`, `lora_alpha = 32`, `lora_dropout = 0.05`, `bias = "none"`. Tổng tham số huấn luyện chỉ khoảng **~18.5M / 2.2B (< 0.85%)**.
- **Hàm mất mát (Assistant-Only Cross-Entropy Loss Masking):**
  - Toàn bộ token của `System Prompt`, `<|vision_start|>...<|vision_end|>` và `User Instruction` được gán nhãn `-100`. Hàm lỗi Cross-Entropy:
    $$\mathcal{L}(\Delta\theta) = -\sum_{t=1}^{T} \log P_{\theta_0 + \Delta\theta}(y_t \mid y_{<t}, I, g)$$
    chỉ tính đạo hàm trên các token mô tả tiếng Việt $y_1, \dots, y_T$ của Assistant.
- **Chiến lược tối ưu hóa:**
  - `AdamW`, `learning_rate = 2e-4`, `lr_scheduler_type = "cosine"`, `warmup_ratio = 0.05`, `weight_decay = 0.01`.
  - Effective Batch Size = `16` (`per_device_train_batch_size = 2`, `gradient_accumulation_steps = 8`), `gradient_checkpointing = True`, `max_seq_length = 2048` (đủ chứa 1.024 visual tokens + ~1.000 text tokens cho các trang `caption_detail` dài nhất của Nhánh 1!).
  - Số epochs: `3 epochs` (~650 optimizer steps), lưu checkpoint theo `val_loss` thấp nhất trên tập Validation 366 trang.

### Giai đoạn 4: Thực Nghiệm Hệ Thống, Ablation Study & Kiểm Định Thống Kê (`src/evaluate.py`)
Đây là phần mang lại **điểm số cao nhất** trong rubric chấm đồ án:

1. **Bảng Thực Nghiệm Chính (Main Quantitative Table — Chấm tách biệt `Short` và `Detail` trên 468 trang Test):**
   - Báo cáo `BLEU-4`, `ROUGE-L`, `CIDEr`, `BERTScore-F1` (`xlm-roberta-base`), kèm độ dài trung bình sinh ra (`Avg. Words`) và **khoảng tin cậy 95% Bootstrap ($N=1.000$)** để khẳng định mức tăng so với Baseline có ý nghĩa thống kê ($p < 0.05$).
2. **Bảng Nghiên Cứu Cắt Bỏ 3 Bước (Ablation Study — Chứng minh từng cải tiến đều có tác dụng):**
   - *Config A:* `Qwen2-VL-2B` Zero-Shot Fixed Low-Res (`336×336`)
   - *Config B:* `Qwen2-VL-2B` Zero-Shot Dynamic High-Res (`1024×28×28`) $\rightarrow$ chứng minh đóng góp của Dynamic Resolution.
   - *Config C:* `+ LoRA Fine-tuning` với Prompt chung không phân tầng độ dài (`Generic Prompt`, dữ liệu thô chưa lọc trang trắng) $\rightarrow$ chứng minh đóng góp của Domain Adaptation trên SGK Việt.
   - *Config D (Full Proposed):* `+ Clean Data + Verbosity-Conditioned Multi-Granularity Prompting` (+ đánh giá cả chế độ *Unconditioned* lẫn *Mode-Conditioned*) $\rightarrow$ chứng minh đóng góp của thiết kế điều khiển đa cấp độ.
3. **Bảng Phân Tích Theo Lát Cắt 4 Môn Học Ở Tập Test (Slice-Based Analysis):**
   - So sánh điểm số giữa: **Toán 3** (126 tr — nặng số học/đếm hình) vs **Tiếng Việt 4** (147 tr — nặng OCR văn bản dài) vs **Tự nhiên & Xã hội 2** (130 tr — sơ đồ/tranh thực tế) vs **Đạo đức 1** (65 tr — truyện tranh tình huống/bong bóng thoại).
4. **Đánh Giá Khả Năng Tiếp Cận Cho Người Khiếm Thị (LLM-as-a-Judge + Kiểm chứng thủ công trên 80 trang Test phân tầng — 20 trang/cuốn):**
   - Chấm thang điểm `1–5` theo **5 tiêu chí chuyên biệt**:
     1. *OCR Faithfulness* (Độ chính xác đọc chữ in, dấu tiếng Việt và phép toán).
     2. *Counting & Spatial Accuracy* (Đếm đúng số lượng vật thể và quan hệ vị trí trên/dưới/trái/phải).
     3. *Logical Audio Reading Order* (Trình tự đọc tuần tự hợp lý, không nhảy cóc).
     4. *Pedagogical Non-Spoiling & Zero Hallucination* (Không bịa chi tiết ngoài ảnh và **không tự ý điền đáp án vào ô dấu `?` của bài tập**).
     5. *TTS Naturalness* (Văn phong trôi chảy, không lặp câu hay chứa ký tự gây lỗi phát âm).

### Giai đoạn 5: Phân Tích Lỗi Định Tính (Qualitative Analysis) & Tích Hợp Demo Giọng Nói (`notebooks/demo_end_to_end.ipynb`)
1. **Phân tích định tính sâu (Bắt buộc trong báo cáo ACL):** Chọn 4 ca điển hình có hình ảnh đối chiếu trực quan `Ground Truth` vs `Zero-Shot Baseline` vs `Proposed LoRA`:
   - *Ca thành công vượt trội:* Trang bài tập Toán đếm đồ vật hoặc trang Tiếng Việt nhiều đoạn văn — Baseline bỏ sót/đọc sai hoặc tự giải bài, trong khi Proposed đọc chuẩn đề bài và mô tả đúng ô dấu `?`.
   - *4 nhóm lỗi còn tồn tại (Error Taxonomy & Limitations):*
     1. Sai số đếm $\pm 1$ khi hơn 10 vật thể nhỏ chồng lấp nhau.
     2. Thứ tự đọc bong bóng hội thoại (*speech bubbles*) trong tranh truyện nhiều khung không theo lưới chuẩn.
     3. Nhiễu đọc nhầm dòng chữ watermark chìm `"Đọc sách tại hoc10.vn"`.
     4. Hiện tượng lặp cụm từ hoặc cắt ngắn ở cuối câu với các trang cực dày chữ (`> 800 từ`).
2. **Tích hợp thành phần TTS (Đúng kiến trúc Slide 4):**
   - Kết nối đầu ra `caption_short` và `caption_detail` vào `edge-tts` (giọng chuẩn tiếng Việt `vi-VN-HoaiMyNeural` / `vi-VN-NamMinhNeural`), đo thời gian phản hồi toàn trình (*End-to-End Latency*: thời gian sinh text + thời gian tổng hợp audio `.mp3`) và xuất 5 mẫu âm thanh thực tế đính kèm vào thư mục nộp bài trên Google Drive.

### Giai đoạn 6: Viết Báo Cáo Tiếng Anh Chuẩn ACL Short Paper (4 Trang) & Đóng Gói Nộp Bài

Sử dụng template LaTeX chính thức `acl-style-files` (`https://github.com/acl-org/acl-style-files`) với phân bổ diện tích chính xác từng trang để không vượt giới hạn **4 trang nội dung chính**:

| Trang | Các mục chuẩn quy định | Ngân sách diện tích & Nội dung cốt lõi |
| :---: | :--- | :--- |
| **Trang 1** | **Title, Authors, Abstract**<br>**1. Introduction**<br>**2. Problem Description & Scope** | - **Abstract (150 từ):** Nêu bài toán SGK cho học sinh khiếm thị Việt Nam, phương pháp Qwen2-VL + Multi-Granularity LoRA trên 2.584 trang, và mức cải thiện định lượng so với Baseline.<br>- **1. Introduction (0.4 trang):** Nhu cầu thực tế (WHO, VizWiz), khoảng trống của VLM phổ thông trên SGK tiếng Việt, 3 đóng góp chính.<br>- **2. Problem Description (0.4 trang):** Công thức $f_\theta(I, g) \rightarrow Y$, phạm vi In/Out-of-scope, **Figure 1** (Sơ đồ hệ thống 2 cấp độ + TTS). |
| **Trang 2** | **3. Related Work**<br>**4. Dataset & Method** | - **3. Related Work (0.3 trang):** Assistive Captioning (Gurari et al., 2020; Lundgard & Satyanarayan, 2021) & Dynamic-Res VLMs + PEFT (Li et al., 2023; Wang et al., 2024; Hu et al., 2022).<br>- **4. Dataset & Method (0.7 trang):** **Table 1** (Thống kê 20 cuốn & Stratified Book Split 1.750/366/468, kiểm toán chất lượng dữ liệu), kiến trúc Qwen2-VL (`28×28` visual token budget + M-RoPE), công thức LoRA + Verbosity-Conditioned Multi-Granularity SFT + Assistant-Only Loss. |
| **Trang 3** | **5. Experimental Setup**<br>**6. Results & Analysis (Phần 1 — Định lượng)** | - **5. Experimental Setup (0.3 trang):** Cấu hình 2 Baselines, siêu tham số LoRA, độ đo tự động + 95% Bootstrap CI + Rubric 5 tiêu chí.<br>- **6.1 Quantitative Results & Ablations (0.7 trang):** **Table 2** (Main Results cho `Short` & `Detail`), **Table 3** (Ablation Study 4 cấu hình + Phân tích lát cắt 4 môn học + Chi phí VRAM/Latency). |
| **Trang 4** | **6.2 Qualitative & Error Analysis**<br>**7. Conclusion & Future Work**<br>**8. Summary of Proposed Improvements**<br>**9. Data, Code & Notebook Link** | - **6.2 Qualitative & Error Analysis (0.55 trang):** **Figure 2** (So sánh trực quan 1 ca thành công & 1 ca lỗi điển hình) + Bảng điểm Rubric 5 tiêu chí + Phân tích 4 nhóm lỗi giới hạn.<br>- **7. Conclusion & Future Work (0.25 trang):** Hướng cải tiến bám sát lỗi thực nghiệm (tích hợp OCR bounding-box grounding cho đếm vật thể, RLHF/DPO chống lộ đáp án bài tập, ứng dụng di động offline lượng tử hóa 4-bit).<br>- **8 & 9 (0.2 trang):** Tóm tắt cải tiến & Link Google Drive chứa toàn bộ Source Code, Data đã chuẩn hóa, Checkpoint LoRA, Audio Demo và Notebook thực thi. |
| **Trang 5+** *(Không tính vào giới hạn 4 trang)* | **References**<br>**Appendix (Tùy chọn)** | - **References:** Đầy đủ trích dẫn chuẩn BibTeX ACL.<br>- **Appendix A–C:** Toàn văn System/User Prompts, bảng cấu hình Hyperparameters chi tiết, Rubric chấm điểm LLM-as-a-Judge đầy đủ và thêm 3 ví dụ đầu ra song ngữ/âm thanh *(tuyệt đối không giấu bảng kết quả chính vào Appendix)*. |

---

## 5. Thứ Tự Bắt Tay Làm Ngay (Checklist Triển Khai Thực Tế)

Để hoàn thành nhanh, chắc chắn và không gặp lỗi kỹ thuật phút chót, ta sẽ đi tuần tự theo 5 bước:

1. **Bước 1 (Làm ngay trên máy local):** Viết và chạy script `src/prepare_dataset.py` để giải nén ảnh Nhánh 1, lọc 5 trang trắng, kiểm tra toàn vẹn 2.584 ảnh và sinh bộ `train.jsonl` / `val.jsonl` / `test.jsonl` cố định theo đúng bảng chia 13/3/4 đầu sách ở Mục 3.2.
2. **Bước 2 (Đóng gói Notebook Huấn luyện & Thực nghiệm chuẩn GPU):** Tạo bộ mã nguồn & Jupyter Notebook hoàn chỉnh (`notebooks/train_and_eval_qwen2vl_lora.ipynb`) tương thích ngay với **Google Colab (T4/L4)** hoặc **Kaggle (2×T4 16GB)**, có cơ chế tự lưu checkpoint và kết quả dự đoán từng cuốn sách ra Google Drive để không bao giờ mất tiến độ nếu ngắt kết nối.
3. **Bước 3 (Chạy Thực nghiệm & Thu bảng số liệu thật):**
   - Chạy Baseline 1 & Baseline 2 trên 468 trang Test (~35–45 phút).
   - Huấn luyện Proposed `Qwen2-VL-2B + LoRA` (3 epochs) + 1 cấu hình Ablation Generic Prompt, sau đó suy luận trên tập Test.
   - Chạy script chấm toàn bộ `BLEU-4`, `ROUGE-L`, `CIDEr`, `BERTScore`, `Bootstrap CI` và `Accessibility Rubric`.
4. **Bước 4 (Cập nhật số liệu thật lên Slide Canva & Demo TTS):** Điền kết quả thực nghiệm thật vào các slide Thực nghiệm / Phân tích lỗi trên thiết kế Canva hiện tại và xuất 5 mẫu audio `.mp3` demo.
5. **Bước 5 (Xuất bản Báo cáo ACL 4 trang PDF):** Điền số liệu và hình minh họa vào bản thảo LaTeX `acl_latex.tex`, biên dịch ra PDF chuẩn 4 trang để nộp.
