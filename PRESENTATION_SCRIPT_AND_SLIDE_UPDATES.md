# Kịch bản thuyết trình & Hướng dẫn Slide (17 slide — Group VN03)

**Đề tài:** Talking Pictures for the Blind — Multi-Granularity Vietnamese Textbook Image Captioning  
**Nhóm:** Trần Đăng Khoa (`24127425`) · Dương Bảo Nhi (`24127096`)  
**Bộ slide chính thức:** `02_Slides/Talking_Pictures_Slides_VN03.{pptx,pdf}` (17 slide, ~7–9 phút trình bày + 2 phút demo trực tiếp)

## Quy ước đặt tên (nhấn mạnh ở Slide 2)
- **`B1–B3`**: Ba mô hình gốc zero-shot (`B1`: `Q2-2B` cố định `336²`, `B2`: `Q2-2B` động, `B3`: `Q3-4B` động).
- **`A1`**: Ablation LoRA cơ bản không thẻ độ dài.
- **`M1 / M1-C`**: Thế hệ 1 `Qwen2-VL-2B` LoRA (`Base` / `Ctrl.`).
- **`M2 / M2-C / M2-CG`**: Thế hệ 2 `Qwen3-VL-4B` LoRA + Merger + `fp16` ViT + dữ liệu sạch + `w=1.8` (`Base` / `Ctrl.` / `+ Smart Guard`).
- **`T0–T3`**: TTS từ `T0` Edge thô (`CER 66.0%`) → `T3` `VieNeu-TTS v3 Turbo 48 kHz` 1 giọng duy nhất (`CER 9.0%`).

## Lời thoại gợi ý theo từng slide

- **Slide 1–2 (Khoa, 45s):** Giới thiệu bài toán, 6 chỉ số nổi bật (`2,583` trang sạch, từ chối `59.4% → 0%`, Short CIDEr `1.536`, `M2-C` `41.65/56.68`, `NumRec/Q-Keep 86.9/99.4%`, `T3 CER 9.0%`) và giải thích ngắn gọn quy ước mã hóa `B1–B3 / A1 / M1–M2-CG / T0–T3`.
- **Slide 3–4 (Nhi, 60s):** Nêu 4 rào cản thực tế (`B1` mờ dấu từ chối `59.4%`, `B3` nói lan man `854.5w` dính Markdown, lộ đáp án `?`, `T0` nhảy tiếng Lithuania). Trình bày kiểm toán `2,589 → 2,583` trang (loại 5 trắng + 1 trùng SHA-256), chia theo đầu sách 0% rò rỉ, và xóa `179` câu `hoc10.vn` trong Train (giữ `142` số trang).
- **Slide 5–6 (Khoa, 65s):** Chỉ trên TikZ Figure 1 luồng từ patch `32²` → `ViT fp16` + `DeepStack` → `Merger LoRA` → `LLM Decoder` (`r=16, α=32`, chỉ `0.760%` tham số) → `PedWeight ×1.8` → `Smart Guard` + `T3 48 kHz`. Nhấn mạnh val loss giảm mượt `0.842 → 0.787 → 0.773` (step-430 train loss `0.5915`).
- **Slide 7–9 (Khoa, 95s):** Điểm nhấn thuyết phục nhất là đối chứng **`B3` vs `M2-C`** trên cùng `Qwen3-VL-4B`: `B3` không từ chối nhưng xả `854.5w` (`467/468` Markdown, `CIDEr-D = 0.000`, `76` trang rò `hoc10.vn`). Ở **Slide 8** (*`fig5` + Paired Bootstrap `B=10,000`*), `B3` chỉ đạt **`43.9%` Precision / `59.7%` F1** (`56.6%` trang `>1.5×`), trong khi **`M2-C/M2-CG`** đạt **`87.7%` Precision / `87.1%` F1**, **`0%` Markdown**, nhanh hơn `12.2%`, **`p = 0.0002`**!
- **Slide 10–11 (Nhi, 60s):** Phân tích 4 môn (`Toán 3: 50.92 B-4`, `TNXH 2: 49.15 B-4`), **`Clean-Ref Audit`** (124/468 nhãn gốc dính watermark — gỡ ở bản sao tham chiếu thì `M2-CG` tăng `CIDEr-D 0.373 → 0.433 (+16.1%)`). `Smart Guard` đưa tuân thủ `98.22 → 99.72/100` (`0` watermark, `0` cụt câu, chỉ `6/468` trang cờ).
- **Slide 12 (Nhi, 40s):** Bảng kiểm định `faster-whisper small` từ `T0` (`CER 66.0%`) → `T3` `Trúc Ly 48 kHz` (`CER 9.0%`, `IT Recall 88.9%`, 1 giọng duy nhất).
- **Slide 13–14 (Demo trực tiếp `demo_web/index.html`, 90s):** Mở `Toán 3 · tr.83 (scan 084)` → nhấn `SHORT` nghe `48 kHz` → chuyển `DETAIL` → bấm so sánh `B1 (Từ chối)` và `B3 (848w Markdown)` → chuyển `Tiếng Việt 4` → mở Tab 2 (điểm cải tiến `B=10,000` + `14 cột`) → Tab 3 nghe `T0` lỗi Lithuania rồi `T3` → Tab 4 thử chuẩn hóa `URL` & phân số.
- **Slide 15–17 (Khoa, 45s):** Báo cáo đúng 4 trang chuẩn ACL, hạn chế trung thực (`85.9s`/trang offline, chưa tách ablation riêng `w=1.8` vs Merger, chờ chấm tay 80 trang CSV), link GitHub & Google Drive.
