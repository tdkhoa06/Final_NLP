# Talking Pictures for the Blind — Final NLP Project (`Final_NLP`)

Multi-Granularity Vietnamese Textbook Image Captioning (**`B1–B3` → `A1` → `M1/M1-C` (`Q2-2B`) → `M2/M2-C/M2-CG` (`Q3-4B`)**) paired with Smart Pedagogical Guard and Single-Voice 48 kHz Neural Vietnamese TTS (**`T3`**: `VieNeu-TTS v3 Turbo`).

**Thành viên (`Group VN03`):** Trần Đăng Khoa (`24127425`) · Dương Bảo Nhi (`24127096`) — Khoa CNTT, Trường ĐH KHTN, ĐHQG-HCM.

---

## 1. Quy ước đặt tên khoa học

| Mã báo cáo | Ý nghĩa | Tên key/notebook tái lập |
|---|---|---|
| **`B1`** | `Qwen2-VL-2B` Zero-Shot, ảnh nén cố định `336×336` | `baseline_lowres_336` |
| **`B2`** | `Qwen2-VL-2B` Zero-Shot, độ phân giải động `[256, 896]` | `baseline_zeroshot_dyn` |
| **`B3`** | `Qwen3-VL-4B` Zero-Shot, độ phân giải động `[256, 1024]` | `b3_qwen3vl4b_zs` (`FinalNLP-B3-Qwen3VL4B-ZS`) |
| **`A1`** | `Qwen2-VL-2B` + LoRA generic (không thẻ độ dài) | `ablation_lora_generic` |
| **`M1` / `M1-C`** | Thế hệ 1: `Qwen2-VL-2B` + LoRA (`Base` / `Ctrl.`) | `proposed_unconditioned` / `proposed_controlled` (`finalnlp v7`) |
| **`M2` / `M2-C`** | Thế hệ 2: `Qwen3-VL-4B` + Merger LoRA + `fp16` ViT + clean SFT + `w=1.8` (`Base` / `Ctrl.`) | `v2_proposed_unconditioned` / `v2_proposed_controlled` (`finalnlp-v2`) |
| **`M2-CG`** | **`M2-C` + Smart Pedagogical Guard (hệ thống đề xuất cuối)** | `v2_proposed_controlled_smart` |
| **`T0–T3`** | TTS: `T0` Edge thô → `T1` Edge+TN → `T2` Edge 2 giọng → **`T3` VieNeu 48 kHz (1 giọng)** | `src/benchmark_tts.py` |

---

## 2. Kết quả Thực nghiệm Chính thức (`N = 468` trang Test độc lập)

| Cấu hình | VisTok | Short B-4 / R-L / CIDEr / BERT | Detail B-4 / R-L / CIDEr / BERT | NumRec | Q-Keep | Refusal |
|---|---:|---|---|---|---|---:|
| **`B1`**: Q2-2B (`336²`) | 137.3 | 3.12 / 16.93 / 0.009 / 84.80 | 0.86 / 6.49 / 0.002 / 78.10 | 16.18% | 31.93% | 59.4% |
| **`B2`**: Q2-2B (ZS-Dyn) | 789.9 | 3.91 / 18.96 / 0.020 / 85.60 | 10.53 / 20.14 / 0.022 / 83.23 | 59.18% | 88.86% | 0.4% |
| **`B3`**: Q3-4B (ZS-Dyn)* | 718.1 | 9.73 / 28.82 / 0.105 / 88.21 | 14.70 / 26.98 / 0.000 / 86.43 | 93.40%* | 99.40% | 0.0% |
| **`A1`**: Q2-2B (Gen. LoRA) | 789.9 | 15.73 / 36.75 / 0.657 / 89.53 | 32.90 / 45.53 / 0.164 / 89.87 | 72.96% | 95.48% | 0.0% |
| **`M1`**: Q2-2B (Base) | 789.9 | 15.48 / 36.73 / 0.718 / 89.58 | 31.39 / 42.08 / 0.161 / 89.06 | 76.28% | 96.69% | 0.0% |
| **`M1-C`**: Q2-2B (Ctrl.) | 789.9 | 15.48 / 36.73 / 0.718 / 89.58 | 33.16 / 45.72 / 0.259 / 90.00 | 76.43% | 93.07% | 0.0% |
| **`M2`**: Q3-4B (Base) | 718.1 | **26.98** / **48.89** / **1.536** / **91.52** | 34.67 / 52.22 / 0.191 / 90.02 | 84.28% | 99.10% | 0.0% |
| **`M2-C`**: Q3-4B (Ctrl.) ★ | **718.1** | **26.98** / **48.89** / **1.536** / **91.52** | **41.65** / **56.68** / **0.394** / **91.53** | **86.91%** | **99.40%** | **0.0%** |
| **`M2-CG`**: M2-C + Guard | 718.1 | **26.98** / **48.89** / **1.536** / **91.52** | 41.34 / 56.61 / 0.373 / 91.48 | 86.28% | **99.40%** | **0.0%** |

*\*`B3` (chưa fine-tune) sinh dài `854.5` từ/trang (`467/468` trang dính Markdown, `76` trang rò `hoc10.vn`, `2.92×` Toán, `3.20×` TNXH), làm recall số học cao giả tạo nhưng `CIDEr-D = 0.000`. Quá trình fine-tune biến cùng backbone 4B thành **`M2-C`** gọn `451.1` từ, nhanh hơn `12.2%` (`85.9s` vs `97.8s`), tăng Short CIDEr **`×14.6`** và Detail B-4 **`+26.95`**.*

- **Smart Guard:** `M1-C` `92.71 → 98.66/100` (`31` cờ) · **`M2-CG` `98.22 → 99.72/100`** (`hoc10.vn`: `25 → 0`, lặp: `12 → 2`, cụt: `8 → 0`, còn **`6/468`** cờ).
- **Clean-Ref Audit** (gỡ `hoc10.vn` chỉ trên bản sao tham chiếu): **`M2-CG`** tăng `CIDEr-D 0.373 → 0.433 (+16.1%)`, `NumRec 86.28% → 87.47%`.
- **Numeric P/R/F1 & Paired Bootstrap (`src/analyze_improvements.py`, `B = 10,000`):**
  - **Micro (`TP/FP/FN` toàn tập 468 trang):** `B3` đạt `43.93%` P / `59.71%` F1 (`99.8%` Markdown, `56.6%` quá dài `>1.5×`) vs **`M2-C` `87.56%` P (`+43.63 pp`) / `87.14%` F1 (`+27.43 pp`)** (`M2-CG`: `87.70%` P, `0.0%` Markdown, `1.1%` quá dài).
  - **Paired Bootstrap (page-level, `rouge_score`):** **`M2-C` vs `B3`: `ΔR-L = +26.71`, `ΔNumF1 = +31.59 pp`, `ΔNumP = +47.91 pp` (`p = 0.0002`)**; **`M2-C` vs `M1-C`: `ΔR-L = +11.09`, `ΔNumF1 = +7.37 pp` (`p = 0.0002`)**. *(Lưu ý: `evaluate_metrics.py` giữ dấu câu nên `M2-C` ROUGE-L là `56.68`, còn `rouge_score` bỏ dấu câu cho `mean_page_rougeL = 47.26`.)*
- **Kiểm tra độ nhạy CIDEr-D (`σ = 6` vs bỏ phạt độ dài `no-pen`, `DETAIL`):** `B3 = 0.000` (`σ=6`) → `0.846` (`no-pen`), trong khi **`M2-C = 0.394 → 4.592` (`×5.4` `B3`)**, **`M2-CG = 0.373 → 4.623`**.
- **Human Evaluation kép độc lập (`N = 80`, `400` cặp):** **`4.18 ± 0.87 / 5.00`**, `Exact = 58.0%`, **`±1 = 92.8%`**, `κ = 0.355`, **`κ_w = 0.646`** (OCR `κ_w = 0.707`, Thứ tự `4.85`, Không lộ ĐA `4.88`).
- **TTS `T3` (`VieNeu-TTS v3 Turbo`, 48 kHz, 1 giọng `Trúc Ly`):** `WER 19.6%`, `CER 9.0%` (giảm từ `66.0%` ở `T0`), `IT Recall 88.9%`.

---

## 3. Cấu trúc Repository & Sản phẩm

- `src/` — Pipeline huấn luyện (`train_qwen2vl_lora.py`), suy luận (`inference.py`), Guard (`smart_caption_guard.py`), đánh giá có validation (`evaluate_metrics.py`, `eval_clean_ref_audit.py`, `analyze_improvements.py`), TTS (`tts_accessibility.py`, `run_best_pipeline.py`), benchmark & vẽ hình.
- `notebooks/` — `Talking_Pictures_Full_Pipeline_GPU.ipynb` (`M1`), `Talking_Pictures_V2_SOTA_GPU.ipynb` (`M2`), `Talking_Pictures_B3_Qwen3VL4B_ZeroShot.ipynb` (`B3`).
- `demo_web/` — Web Demo offline tối giản chuẩn WCAG 2.1 AA (`index.html`, `data.js`, `assets/` gồm **19 file `.mp3`** studio cho đủ 5/5 trang).
- `report_acl/` — Bài báo ACL chuẩn **4 trang** (`main.tex`, `main.pdf`, `figures/`).
- Hướng dẫn tái lập đầy đủ & bảng ánh xạ Kaggle: [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md).

## 4. Tái lập nhanh

- Mở trực tiếp [`demo_web/index.html`](demo_web/index.html) trên trình duyệt để trải nghiệm demo offline.
- Xem [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md) để tái lập số liệu trong 2–5 phút hoặc huấn luyện lại trên Kaggle `GPU T4 x2`.
