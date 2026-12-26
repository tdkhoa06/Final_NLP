# Cập nhật Slide Canva & Kịch bản Video Demo (2 phút, tùy chọn)

Thành viên: **Trần Đăng Khoa (24127425)** · **Dương Bảo Nhi (24127096)**

## 1. Các chỗ cần sửa ngay trong Slide Canva (≤ 20 trang)

| Slide | Nội dung cũ trên slide | Sửa thành (số liệu thật đã kiểm chứng) |
|---|---|---|
| **Slide 4 & 6 (Dataset)** | `2,589` trang / kế hoạch `14-3-3` | **`2,583` trang sạch** (loại 5 trang trắng + 1 trùng SHA-256), chia **`13 Train (1,750p) – 3 Val (365p) – 4 Test (468p)`**, 0% rò rỉ sách + bản train V2 sạch watermark `hoc10.vn` |
| **Slide 8 (LoRA)** | Chỉ minh họa `q_proj, v_proj` | **V7 `Qwen2-VL-2B`**: 7 lớp LLM (`18.46M / 0.829%`, `8.66 GB`). **V2 `Qwen3-VL-4B`**: LLM + `merger` / `deepstack_merger_list`, ViT `fp16`, `PedWeight ×1.8` (`33.98M / 0.760%`, `12.26 GB`) |
| **Slide Kết quả chính** | Chưa có số liệu / chỉ V7 | Chèn bảng **V7 → V2** (`N=468`) + ảnh `report_acl/figures/fig2_model_comparison.png` & `fig4_v2_training_curve.png`! Nổi bật: **SHORT CIDEr `0.718 → 1.536`**, **DETAIL B-4 `33.16 → 41.65`**, **R-L `45.72 → 56.68`**, **NumRec `76.4% → 86.9%`**, **Q-Keep `93.1% → 99.4%`** |
| **Slide Điểm nhấn (H1–H4)** | Chỉ nói chung "Dynamic High-Res tốt hơn" | **H1**: Low-res `336²` từ chối **59.4% (278/468)** → Dyn Res **0.4%** → LoRA **0.0%**. **H3**: Conditioning **+57.9% CIDEr (V7)** / **+6.98 B-4 (V2)**. **H4**: V2 vượt V7 trên mọi độ đo (CI 95% không chồng lấn) |
| **Slide Lát cắt 4 môn** | Chỉ có V7 | **V2 Controlled**: Toán 3 **`50.92 B-4 / 65.45 R-L / 88.1% NumRec`**, TNXH 2 **`49.15 B-4 / 89.4% NumRec / 100% Q-Kp`**, Tiếng Việt 4 **`40.39 B-4 / 83.5% NumRec`**, Đạo đức 1 **`30.74 B-4 / 100% Q-Kp`** |
| **Slide Guard & TTS** | Chỉ nhắc `edge-tts` | **Smart Guard**: V7 `92.71 → 98.66` (`31` cờ) → **V2 `98.22 → 99.72 / 100` (`6/468` cờ, `0` watermark, `0` cắt cụt)**. **TTS**: so `math3_flat.mp3` (CER `66.0%`, lỗi Lithuania) vs **`Trúc Ly` 48 kHz** (CER **`9.0%`**, IT **`88.9%`**) + file V2 thật! |

## 2. Kịch bản quay Video Demo 2 phút (nếu nhóm làm thêm — *optional*)

- **0:00–0:25 — Vấn đề & Tiến hóa V7 → V2:** Mở `report_acl/main.pdf` trang 1 (Figure 1) & trang 3 (Table 2). Nói: *"Nhóm phát triển pipeline đa mức độ cho học sinh khiếm thị: đi từ Qwen2-VL-2B (V7) lên Qwen3-VL-4B (V2) kết hợp Smart Guard và VieNeu-TTS 48 kHz một giọng."*
- **0:25–1:00 — Interactive Web Demo (`demo_web/index.html`):**
  - Tab **1** → chọn **`Toán 3 (084)`**.
  - Chỉ **B1 Low-Res 336**: *"Từ chối mô tả — lỗi 59.4% tập Test."*
  - Chỉ **V2 Qwen3-VL-4B + Guard**: *"Đọc chính xác 40 kg, 4 kg, bảng 4×6 và mọi dấu `?`, đạt 100/100 tuân thủ, 0 watermark."*
  - Nhấn phím **`S`** hoặc **`D`** để phát trực tiếp file studio V2 48 kHz.
- **1:00–1:25 — Biểu đồ & Lát cắt (Tab 2):** Nêu `Refusal 59.4% → 0.0%`, `Short CIDEr 1.536`, `Detail BLEU-4 41.65`, `Toán 3: 50.92 B-4`, và `Smart Guard 99.72/100`.
- **1:25–2:00 — Giọng nói 48 kHz & Playground (Tab 3 & 4):** Phát 5s `math3_flat.mp3` (lỗi nhảy tiếng Lithuania) → 8s `v2_page084_real_detail_truc_ly.mp3` (1 giọng Việt–Anh sạch mượt) → Tab 4 demo chuẩn hóa `hoc10.vn`, phân số & `URL`.
