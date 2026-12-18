# Tài liệu Nghiên cứu Khoa học (Research Papers) — Đồ án *Talking Pictures for the Blind*

Thư mục này tổng hợp toàn bộ các bài báo khoa học cốt lõi được sử dụng làm cơ sở lý thuyết, kiến trúc mô hình, phương pháp tinh chỉnh và tiêu chuẩn đánh giá cho đồ án **Multi-Granularity Vietnamese Textbook Image Captioning + Neural TTS**.

---

## 1. Kiến trúc Mô hình & Phương pháp Huấn luyện (Core Models & Fine-Tuning)

| STT | File PDF | Bài báo & Tác giả | Vai trò trong đồ án |
|---|---|---|---|
| 01 | `01_Qwen2_VL_2024_Wang.pdf` | **Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution** (Wang et al., arXiv 2024) | Mô hình nền tảng (VLM). Cơ chế **Naive Dynamic Resolution** (`28×28` px/token) giữ nguyên tỉ lệ trang SGK và dấu tiếng Việt; **M-RoPE** định vị bố cục 2D từ trên xuống dưới, trái sang phải. |
| 02 | `02_LoRA_ICLR2022_Hu.pdf` | **LoRA: Low-Rank Adaptation of Large Language Models** (Hu et al., ICLR 2022) | Cơ chế tinh chỉnh nhẹ (`r=16, alpha=32`) gắn song song vào LLM Decoder để học văn phong sư phạm SGK mà không làm hỏng trọng số gốc. |
| 03 | `03_QLoRA_NeurIPS2023_Dettmers.pdf` | **QLoRA: Efficient Finetuning of Quantized LLMs** (Dettmers et al., NeurIPS 2023) | Nền tảng lượng tử hóa 4-bit NormalFloat (`NF4`) + double quantization giúp tối ưu bộ nhớ VRAM trên GPU phổ thông (T4 16GB). |
| 06 | `06_BLIP2_ICML2023_Li.pdf` | **BLIP-2: Bootstrapping Language-Image Pre-training with Frozen Image Encoders and Large Language Models** (Li et al., ICML 2023) | Nền tảng lý thuyết về **đóng băng Vision Encoder** khi tinh chỉnh VLM để tránh suy giảm khả năng nhận diện thị giác gốc. |

---

## 2. Bài toán Tiếp cận cho Người Khiếm thị (Accessibility & Assistive AI)

| STT | File PDF | Bài báo & Tác giả | Vai trò trong đồ án |
|---|---|---|---|
| 04 | `04_VizWiz_Captions_ECCV2020_Gurari.pdf` | **Captioning Images Taken by People Who Are Blind** (Gurari et al., ECCV 2020) | Chứng minh người khiếm thị phụ thuộc rất cao vào **khả năng đọc chữ/số (OCR)** và chi tiết thực tế thay vì mô tả chung chung. |
| 05 | `05_FourLevel_Accessible_Descriptions_TVCG2022_Lundgard.pdf` | **Accessible Visualization via Natural Language Descriptions: A Four-Level Model of Semantic Content** (Lundgard & Satyanarayan, IEEE TVCG 2022 / MIT CSAIL) | Cơ sở thiết kế **đa mức độ mô tả (Multi-Granularity)**: nghe tóm tắt ngắn (`short`) trước khi nghe chi tiết (`detail`) theo nhu cầu người học. |

---

## 3. Thước đo & Giao thức Đánh giá (Evaluation Metrics & Protocols)

| STT | File PDF | Bài báo & Tác giả | Vai trò trong đồ án |
|---|---|---|---|
| 07 | `07_BLEU_ACL2002_Papineni.pdf` | **BLEU: a Method for Automatic Evaluation of Machine Translation** (Papineni et al., ACL 2002) | Đo độ khớp cụm từ chính xác (n-gram precision) ở cấp độ `BLEU-4`. |
| 08 | `08_ROUGE_ACL2004_Lin.pdf` | **ROUGE: A Package for Automatic Evaluation of Summaries** (Lin, ACL Workshop 2004) | Đo độ phủ chuỗi dài nhất chung (`ROUGE-L`), đặc biệt phù hợp với văn phong tường thuật dài. |
| 09 | `09_CIDEr_CVPR2015_Vedantam.pdf` | **CIDEr: Consensus-based Image Description Evaluation** (Vedantam et al., CVPR 2015) | Thước đo chuẩn cho bài toán Image Captioning, đánh trọng số TF-IDF cho các từ khóa nội dung quan trọng. |
| 10 | `10_BERTScore_ICLR2020_Zhang.pdf` | **BERTScore: Evaluating Text Generation with BERT** (Zhang et al., ICLR 2020) | Đo độ tương đồng ngữ nghĩa bằng embedding (`BERTScore-F1`), tránh bất công khi mô hình diễn đạt đúng ý bằng từ đồng nghĩa. |
| 11 | `11_LLM_as_a_Judge_NeurIPS2023_Zheng.pdf` | **Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena** (Zheng et al., NeurIPS 2023) | Cơ sở cho đánh giá định tính theo Rubric (kết hợp kiểm tra thủ công 80 trang đại diện theo tiêu chuẩn tiếp cận). |
