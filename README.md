# Talking Pictures for the Blind — Final NLP Project (`Final_NLP`)

Multi-Granularity Vietnamese Textbook Image Captioning (`Qwen2-VL-2B-Instruct` + `QLoRA`) paired with Neural Vietnamese Text-to-Speech (`edge-tts`).

---

## 1. Cấu trúc Repository

- `src/` — Toàn bộ pipeline huấn luyện, suy luận, đánh giá & xuất báo cáo:
  - `prepare_dataset.py` — Kiểm toán 2.589 trang thô, lọc trang trắng & trùng SHA-256, chia stratified theo đầu sách (`13 Train / 3 Val / 4 Test` = `2.583` trang sạch).
  - `prompts.py` — Hệ thống prompt đa mức độ (`short`, `detail_generic`, `detail_concise`, `detail_comprehensive`) kèm quy tắc bảo toàn dấu `?`.
  - `train_qwen2vl_lora.py` — Fine-tune `Qwen2-VL-2B-Instruct` với 4-bit QLoRA (`r=16, alpha=32`, `<0.85%` tham số LLM), dynamic resolution `[256, 896]` visual tokens và Assistant-Only Loss Masking (`-100`).
  - `inference.py` — Suy luận các cấu hình Baseline, Ablation và Proposed (có hỗ trợ resume từng trang).
  - `evaluate_metrics.py` — Tính `BLEU-4`, `ROUGE-L`, `CIDEr-D`, `BERTScore-F1`, `95% Bootstrap CI`, `Numeric OCR Recall`, `Question Preservation` và xuất bảng chấm 80 trang.
  - `tts_accessibility.py` — Tiền xử lý xóa watermark `hoc10.vn`, phiên âm phép tính & dấu `?`, tổng hợp `.mp3` qua `edge-tts`.
  - `generate_paper_figures.py` & `fill_paper_results.py` — Tự động điền số liệu từ `evaluation_report.json` vào báo cáo LaTeX ACL và vẽ biểu đồ.
- `notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb` — Notebook chạy thực nghiệm trọn gói trên Kaggle `GPU T4 x2` (đã tích hợp tự động **Restore & Resume** từ output cũ).
- `Data/Processed_SGK_VI/splits/` & `dataset_audit_report.json` — Các tập split JSONL sạch *(ảnh gốc & bundle 1.5GB lưu trên Kaggle Dataset `Data01` để giữ repo nhẹ)*.
- `report_acl/` — Bài báo chuẩn ACL Short Paper (`main.tex`, `main.pdf`, `references.bib`, `acl.sty`, `figures/`).
- `Document/` — Kế hoạch dự án, kịch bản thuyết trình và cheatsheet hỏi đáp.

---

## 2. Hướng dẫn Chạy Tiếp trên Kaggle (Không Mất Công Chạy Lại Từ Đầu!)

Ở lần chạy Kaggle Version 3 trước đó:
- Cả 2 Baseline (`baseline_lowres_336.jsonl`, `baseline_zeroshot_dyn.jsonl`) đã chạy xong **468/468 trang**.
- Cả 2 mô hình LoRA (`qwen2vl_2b_lora_multigran`, `qwen2vl_2b_lora_generic`) đã lưu **`checkpoint-220`** trong Output (`449.48 MB`) trước khi chạm ngưỡng 12 giờ của Kaggle.

### Các bước để tiếp tục và hoàn tất trong ~7.5 giờ (vừa khít 1 lần Commit Kaggle):
1. Tạo Notebook mới trên Kaggle (hoặc Import [`notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb`](notebooks/Talking_Pictures_Full_Pipeline_GPU.ipynb)).
2. Vào mục **Input → + Add Input**:
   - Chọn Dataset **`Data01`** (chứa `SGK_VI_Cloud_Bundle.zip` / ảnh SGK đã có sẵn).
   - Chọn thêm **Notebook Output của phiên `FinalNLP` Version 3** (chứa `449.48 MB` `outputs/predictions/` và `outputs/checkpoints/*/checkpoint-220/`).
3. Bật **Settings**: Accelerator = **`GPU T4 x2`**, **Internet = `ON`**.
4. Trong Cell cấu hình ở đầu Notebook, giữ mặc định:
   - `RUN_STAGE = "all"` (tự động khôi phục 2 file Baseline đã xong 468/468 + tự resume LoRA từ `checkpoint-220`).
   - `TRAIN_EPOCHS = 2.0` (tổng 438 step — chỉ cần chạy tiếp ~4.5h là xong cả 2 model LoRA, sau đó chạy nốt 3 cấu hình inference + evaluation trong ~3h, hoàn tất trọn vẹn trong 1 phiên Commit < 12h). *(Nếu muốn train đủ `3.0` epochs = 657 step, chạy `RUN_STAGE = "train_only"` trước (~9h), rồi chạy tiếp 1 phiên `RUN_STAGE = "eval_only"` (~3h)).*
5. Bấm **`Save Version` → `Save & Run All (Commit)`**.
6. Khi chạy xong, tải file `NLP_Final_Results_Download.zip` từ tab Output của Kaggle về máy, giải nén vào `outputs/`, rồi chạy trên máy local:
   ```bash
   python src/fill_paper_results.py --eval_report outputs/metrics/evaluation_report.json
   python src/generate_paper_figures.py --eval_report outputs/metrics/evaluation_report.json
   ```
   Sau đó biên dịch lại `report_acl/main.tex` thành `main.pdf` là hoàn thành!
