# Talking Pictures for the Blind — Final NLP Project (`Final_NLP`)

Multi-Granularity Vietnamese Textbook Image Captioning (`Qwen2-VL-2B` V7 → **`Qwen3-VL-4B` V2**) paired with Smart Pedagogical Guard and Single-Voice 48 kHz Neural Vietnamese TTS (`VieNeu-TTS v3 Turbo`).

**Thành viên:** Trần Đăng Khoa (`24127425`) · Dương Bảo Nhi (`24127096`) — FIT, HCMUS.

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

## 2. Kết quả Thực nghiệm Chính thức (V7 & **V2 `Qwen3-VL-4B`** — `468` trang Test độc lập)

Toàn bộ quá trình huấn luyện & đánh giá cả **V7 (`Qwen2-VL-2B`, `0.829%` params, `scriptVersionId=387244503`)** lẫn **V2 (`Qwen3-VL-4B`, `0.760%` params, `scriptVersionId=388324955`, `val eval_loss: 0.842 → 0.787 → 0.773`)** đã **hoàn tất (`COMPLETE`, 0 lỗi)**:

| Cấu hình | VisTok | Short B-4 / R-L / CIDEr / BERT | Detail B-4 / R-L / CIDEr / BERT | NumRec | Q-Keep | Refusal |
|---|---:|---|---|---|---|---:|
| `baseline_lowres_336` | 137.3 | 3.12 / 16.93 / 0.009 / 84.80 | 0.86 / 6.49 / 0.002 / 78.10 | 16.18% | 31.93% | 59.4% |
| `baseline_zeroshot_dyn` | 789.9 | 3.91 / 18.96 / 0.020 / 85.60 | 10.53 / 20.14 / 0.022 / 83.23 | 59.18% | 88.86% | 0.4% |
| `ablation_lora_generic` | 789.9 | 15.73 / 36.75 / 0.657 / 89.53 | 32.90 / 45.53 / 0.164 / 89.87 | 72.96% | 95.48% | 0.0% |
| `V7 proposed_unconditioned` | 789.9 | 15.48 / 36.73 / 0.718 / 89.58 | 31.39 / 42.08 / 0.161 / 89.06 | 76.28% | 96.69% | 0.0% |
| `V7 proposed_controlled` | 789.9 | 15.48 / 36.73 / 0.718 / 89.58 | 33.16 / 45.72 / 0.259 / 90.00 | 76.43% | 93.07% | 0.0% |
| `V2 proposed_unconditioned` | 718.1 | **26.98** / **48.89** / **1.536** / **91.52** | 34.67 / 52.22 / 0.191 / 90.02 | 84.28% | 99.10% | 0.0% |
| **`V2 proposed_controlled` ★** | **718.1** | **26.98** / **48.89** / **1.536** / **91.52** | **41.65** / **56.68** / **0.394** / **91.53** | **86.91%** | **99.40%** | **0.0%** |
| `V2 controlled + Smart Guard` | 718.1 | **26.98** / **48.89** / **1.536** / **91.52** | 41.34 / 56.61 / 0.373 / 91.48 | 86.28% | **99.40%** | **0.0%** |

- **95% Bootstrap CI (`V2 proposed_controlled`, `B=1000`):** Detail BLEU-4 `[40.56, 42.69]` (không chồng lấn V7 `[32.13, 34.14]`), ROUGE-L `[55.48, 57.69]` (V7 `[44.63, 46.74]`), CIDEr-D `[0.29, 0.51]`.
- **Smart Pedagogical Guard (`src/smart_caption_guard.py`):**
  - **V7 (2B):** `92.71 → 98.66 / 100` (`hoc10.vn`: `102 → 0`, lặp: `26 → 3`, cụt: `71 → 1`, cờ rà soát: `31/468`).
  - **V2 (4B):** **`98.22 → 99.72 / 100`** (`hoc10.vn`: **`25 → 0`**, lặp: **`12 → 2`**, cụt: **`8 → 0`**, cờ rà soát: **`6/468`** — giảm 5×!).
- **TTS & hậu xử lý (`src/tts_accessibility.py`):** Mặc định **`VieNeu-TTS v3 Turbo` (`48 kHz`, 1 giọng duy nhất song ngữ Việt–Anh: `Trúc Ly` Nữ Bắc / `Thiện Minh` Nam Bắc / `Thục Đoan` Nữ Nam)**, hoặc fallback `edge-tts` khóa cứng `strict_single_voice=True`. Tự động chuẩn hóa toán/phân số/đơn vị/bảng biểu/`ô trống`/từ viết tắt (`STT`, `QĐ`, `BGDĐT`, `URL`), bỏ `hoc10.vn` và mastering FFmpeg `-16 LUFS`.

### Đánh giá định lượng TTS (`src/benchmark_tts.py`, `faster-whisper small`, `temperature=0.0`, loop-free)

| Hệ thống TTS | Hz | 1 giọng? | WER% ↓ | CER% ↓ | IT Recall% ↑ |
|---|---:|---|---:|---:|---:|
| `Edge-TTS` (raw, không chuẩn hóa TN, Toán 3) | 24,000 | Có | 81.0% | 66.0% | — |
| `Edge-TTS` (+ TN, `AvaMulti`, Toán 3) | 24,000 | Có | 33.3% | 15.7% | — |
| `Edge-TTS` (trộn 2 giọng VN+EN, Tin học 4, *không có toán*) | 24,000 | Không | 17.3% | 12.1% | 66.7% |
| **`VieNeu-TTS v3 Turbo` (`Trúc Ly`, Nữ Bắc, Toán + Tin học)** ★ | **48,000** | **Có** | **19.6%** | **9.0%** | **88.9%** |
| **`VieNeu-TTS v3 Turbo` (`Thiện Minh`, Nam Bắc, Toán + Tin học)** | **48,000** | **Có** | 21.0% | 9.8% | **88.9%** |
| **`VieNeu-TTS v3 Turbo` (`Thục Đoan`, Nữ Nam, Toán + Tin học)** | **48,000** | **Có** | 22.5% | 10.4% | **88.9%** |

- **Kiểm thử độ bền bộ lọc trang trắng (`src/robustness_eval.py`):** **`0/25` báo nhầm (0.0% FP)** trên 5 trang Test thật × 5 điều kiện chụp (`clean`, nghiêng `±6°`, đổ bóng, mờ nét, `JPEG Q55`), phát hiện đúng trang trắng tổng hợp (`TP = True`).
- **Sẵn sàng chấm người dùng thật (`src/human_eval_stats.py`):** Tính Mean ± SD, Cohen's Kappa và Quadratic Weighted Kappa cho rubric 80 trang (`--self_test` PASS).
- **Web Demo chuẩn WCAG 2.1 AA (`demo_web/index.html`):** Hỗ trợ skip-link, ARIA tabs, `aria-live`, focus độ tương phản cao và phím tắt (`S`/`D` nghe SHORT/DETAIL, `P` phát/tạm dừng, `[`/`]` đổi trang, `1`–`4` đổi tab).

---

## 3. Nâng cấp Chất lượng Tối đa (V2 SOTA Pipeline — Sẵn sàng chạy GPU)

- **Dữ liệu Train sạch watermark (`src/build_v2_data_and_dpo.py`):** Xuất `Data/Processed_SGK_VI/splits/sft_train_v2_clean.jsonl` (xóa 100% câu watermark `hoc10.vn` trong tập Train nhưng bảo toàn nguyên vẹn 142 số trang đi kèm) + báo cáo lỗi chẩn đoán 406 cặp cho DPO vòng 2 (`question_spoiling`, `numeric_ocr_error`, `watermark_leak`, `refusal`).
- **Huấn luyện thế hệ mới (`src/train_qwen2vl_lora.py` V2 & `src/inference.py` V2):** Hỗ trợ **`Qwen3-VL-4B-Instruct` / `Qwen2.5-VL-3B-Instruct` / `Qwen2-VL-2B-Instruct`**, *single-pass vision collator* (~2× nhanh hơn), mở LoRA tùy chọn cho `merger` / `deepstack_merger_list` (`--train_merger_lora`), hàm loss nhấn mạnh số/phép tính/đơn vị/dấu `?` (`--pedagogical_loss_weight`), `sdpa` / `flash_attention_2`, `merge_and_unload()`, và `--repetition_penalty 1.0`.
- **DPO vòng 2 tiết kiệm VRAM (`src/train_dpo_vlm.py`):** Dùng `disable_adapter()` tính $\log \pi_{\text{ref}}$ (không tốn thêm VRAM model tham chiếu).
- **Notebook V2 trọn gói:** [`notebooks/Talking_Pictures_V2_SOTA_GPU.ipynb`](notebooks/Talking_Pictures_V2_SOTA_GPU.ipynb).

---

## 4. Hướng dẫn Tái lập & Sử dụng Nhanh

- **Xem Web Demo offline (0 giây):** Mở trực tiếp [`demo_web/index.html`](demo_web/index.html) trên trình duyệt.
- **Đọc hướng dẫn tái lập đầy đủ (kiểm chứng số liệu trong 2–5 phút hoặc train lại từ đầu trên Kaggle `GPU T4 x2`):** Xem [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).
- **Cập nhật báo cáo & biểu đồ sau khi có `NLP_Final_Results_Download.zip`:**
  ```bash
  python src/fill_paper_results.py --eval_report outputs/metrics/evaluation_report.json
  python src/generate_paper_figures.py --eval_report outputs/metrics/evaluation_report.json
  ```
