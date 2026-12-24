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
- `demo_web/` — Giao diện Web Demo offline (`index.html` + `data.js` + `assets/`) mở trực tiếp bằng trình duyệt không cần server/GPU (so sánh 5 cấu hình trên 5 trang Test thật, dashboard số liệu & lát cắt môn học, nghe trực tiếp 4 file `.mp3` demo và thử bộ chuẩn hóa TTS tiếng Việt trực tiếp).
- `report_acl/` — Bài báo chuẩn ACL Short Paper (`main.tex`, `main.pdf`, `references.bib`, `acl.sty`, `figures/`).
- `Document/` — Kế hoạch dự án, kịch bản thuyết trình và cheatsheet hỏi đáp.
- Tài liệu nộp bài & tái lập: [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md), [`PRESENTATION_SCRIPT_AND_SLIDE_UPDATES.md`](PRESENTATION_SCRIPT_AND_SLIDE_UPDATES.md), [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md).

---

## 2. Kết quả Thực nghiệm Chính thức (Kaggle Version 7 — `468` trang Test độc lập)

Toàn bộ quá trình huấn luyện (`2 epochs` / `438 steps`, `18,464,768 / 2,227,450,368` = `0.8290%` tham số LLM) và đánh giá 5 cấu hình đã **hoàn tất (`COMPLETE`, 0 lỗi, `11,617.7s` ở V7 `scriptVersionId=387244503`)**:

| Cấu hình | VisTok | Short B-4 / R-L / CIDEr / BERT | Detail B-4 / R-L / CIDEr / BERT | NumRec | Q-Keep | Refusal |
|---|---:|---|---|---|---|---:|
| `baseline_lowres_336` | 137.3 | 3.12 / 16.93 / 0.009 / 84.80 | 0.86 / 6.49 / 0.002 / 78.10 | 16.18% | 31.93% | 59.4% |
| `baseline_zeroshot_dyn` | 789.9 | 3.91 / 18.96 / 0.020 / 85.60 | 10.53 / 20.14 / 0.022 / 83.23 | 59.18% | 88.86% | 0.4% |
| `ablation_lora_generic` | 789.9 | **15.73** / **36.75** / 0.657 / 89.53 | 32.90 / 45.53 / 0.164 / 89.87 | 72.96% | 95.48% | 0.0% |
| `proposed_unconditioned` | 789.9 | 15.48 / 36.73 / **0.718** / **89.58** | 31.39 / 42.08 / 0.161 / 89.06 | 76.28% | **96.69%** | 0.0% |
| **`proposed_controlled`** | 789.9 | 15.48 / 36.73 / **0.718** / **89.58** | **33.16** / **45.72** / **0.259** / **90.00** | **76.43%** | 93.07% | **0.0%** |

- **95% Bootstrap CI (`proposed_controlled`, `B=1000`):** Detail BLEU-4 `[32.13, 34.14]`, ROUGE-L `[44.63, 46.74]`, CIDEr-D `[0.19, 0.34]`.
- **TTS & hậu xử lý (`src/tts_accessibility.py`):** Giọng bản ngữ `vi-VN-HoaiMyNeural` / `vi-VN-NamMinhNeural`, chuẩn hóa 18 đơn vị đo lường, toán nối tiếp, phân số/ngày tháng, viết tắt, bỏ watermark `hoc10.vn` và mastering FFmpeg `-16 LUFS`.

---

## 3. Hướng dẫn Tái lập & Sử dụng Nhanh

- **Xem Web Demo offline (0 giây):** Mở trực tiếp [`demo_web/index.html`](demo_web/index.html) trên trình duyệt.
- **Đọc hướng dẫn tái lập đầy đủ (kiểm chứng số liệu trong 2–5 phút hoặc train lại từ đầu trên Kaggle `GPU T4 x2`):** Xem [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).
- **Cập nhật báo cáo & biểu đồ sau khi có `NLP_Final_Results_Download.zip`:**
  ```bash
  python src/fill_paper_results.py --eval_report outputs/metrics/evaluation_report.json
  python src/generate_paper_figures.py --eval_report outputs/metrics/evaluation_report.json
  ```
