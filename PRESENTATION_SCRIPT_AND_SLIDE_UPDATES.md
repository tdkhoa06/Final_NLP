# Cập nhật Slide Canva & Kịch bản Video Demo (2 phút, tùy chọn)

## 1. Các chỗ cần sửa ngay trong Slide Canva (≤ 20 trang)

| Slide | Nội dung cũ trên slide | Sửa thành (số liệu thật đã kiểm chứng) |
|---|---|---|
| **Slide 4 & 6 (Dataset)** | `2,589` trang / kế hoạch `14-3-3` | **`2,583` trang sạch** (đã loại 5 trang trắng + 1 trang trùng SHA-256), chia thực tế **`13 Train (1,750p) – 3 Val (365p) – 4 Test (468p)`**, 0% rò rỉ sách |
| **Slide 8 (LoRA)** | Minh họa chỉ gắn `q_proj, v_proj` | Ghi rõ gắn trên **đủ 7 lớp chiếu LLM**: `q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj, down_proj` (**18.46M / 0.829% tham số**, 2 epochs / 438 steps, Peak VRAM **8.66 GB**) |
| **Slide Kết quả chính** | Chưa có số liệu / placeholder | Chèn bảng kết quả N=468 từ `REPRODUCIBILITY.md` + ảnh `report_acl/figures/fig2_model_comparison.png` |
| **Slide Điểm nhấn (H1)** | Chỉ nói chung "Dynamic High-Res tốt hơn" | Nêu số chấn động: **`baseline_lowres_336` từ chối mô tả 59.4% trang (278/468)** → Dynamic Res kéo xuống **0.4%**, LoRA kéo về **0.0%** |
| **Slide Ablation (H3)** | Chưa có số liệu lát cắt môn | **`Toán 3`** (ref 294w): Uncond bị dài 468w (`25.63 B-4, 0.092 CIDEr`) → **Controlled** khớp 315w (**`38.77 B-4, 52.03 R-L, 0.309 CIDEr, 80.7% NumRec, 97.9% Q-Keep`**) |
| **Slide Demo TTS** | Chỉ nhắc `edge-tts` | Phát đối chiếu `outputs/tts_demos/math3_flat.mp3` (lỗi nhảy tiếng Lithuania/Anh!) vs `math3_expressive.mp3` (100% tiếng Việt, sạch `hoc10.vn`) |

## 2. Kịch bản quay Video Demo 2 phút (nếu nhóm làm thêm — *optional*)

- **0:00–0:20 — Vấn đề & Kiến trúc:** Mở `main.pdf` trang 1–2 (Figure 1). Nói: *"Học sinh khiếm thị đọc SGK cần cả bản tóm tắt ngắn (SHORT) lẫn mô tả chi tiết bảo toàn dấu `?` (DETAIL). Nhóm tinh chỉnh Qwen2-VL-2B bằng QLoRA chỉ 0.829% tham số trên 2,583 trang SGK sạch."*
- **0:20–0:55 — Interactive Web Demo (`demo_web/index.html`):**
  - Mở Tab **1 (So sánh trang Test thật)** → chọn **`Toán 3 (084)`**.
  - Chỉ vào **B1 Low-Res 336**: *"Bản độ phân giải thấp từ chối trả lời (`Sorry, but I can't assist...`) — lỗi xảy ra tới 59.4% tập Test."*
  - Chỉ vào **B2 Zero-Shot**: *"Nhầm Lớp 3 thành Lớp 10 và đổi phép 'gấp mấy lần' thành 'nặng hơn'."*
  - Chỉ vào **Ours (Controlled)**: *"Đọc đúng 40 kg, 4 kg, giữ nguyên ô trống `?`, chỉ lấy 0.829% tham số."*
- **0:55–1:25 — Biểu đồ & Lát cắt (Tab 2):** Chỉ nhanh `Refusal 59.4% → 0.0%`, `Short CIDEr-D 0.020 → 0.718`, `Detail BLEU-4 33.16`, `BERTScore-F1 90.00`, và bước nhảy trên **Toán 3** (`25.63 → 38.77 BLEU-4`).
- **1:25–2:00 — Demo Giọng nói & Playground (Tab 3 & 4):**
  - Bấm phát 5 giây **`math3_flat.mp3`** (*"Chưa chuẩn hóa, AI tự nhảy sang tiếng Lithuania!"*).
  - Bấm phát 8 giây **`math3_expressive.mp3`** (*"Sau chuẩn hóa φ(Y): đọc đúng phân số, đơn vị, ô trống, xóa sạch watermark hoc10.vn."*).
  - Mở Tab **4**, bấm preset **Tin học 4 / Toán 3** → bấm *Chuẩn hóa ngay* kết thúc video.
