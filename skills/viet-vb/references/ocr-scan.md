# OCR cho hồ sơ scan

Xử lý PDF scan/ảnh khi soạn văn bản. **Ưu tiên tốc độ**, chấp nhận sai dấu thanh phải soát tay. Văn bản hành chính cần chính xác tuyệt đối ở số văn bản, ngày, mã căn cứ — phần đó luôn phải xác minh riêng.

## Quy trình

1. **Kiểm lớp text trước.** `pdftotext -f 1 -l 2 "file.pdf" -` ra chữ đọc được thì dùng `read`, không cần OCR.
2. **Chạy OCR:**
   ```bash
   ~/.ocr-vi/venv/bin/python <skill>/scripts/ocr_vi.py "file.pdf" --fast --out out.json
   ```
   Mặc định ưu tiên tốc độ: detector `PP-OCRv6_small_det`, 200 dpi, nhận dạng theo lô, phóng 2x. Bỏ `--fast` khi cần chính xác hơn (300 dpi + detector medium).
3. **Xác minh đúng 4 trường, không hơn:** số văn bản; ngày ban hành; các số/ngày hợp đồng trong `Căn cứ`; mã đơn vị (`PMUMT-ĐHDA3`). Render **một** ảnh 400 dpi cho mỗi trang (`pdftoppm -r 400 -f N -l N`), crop cả 4 vùng trên cùng ảnh đó, đọc bằng `read` — tối đa 2 lượt đọc. Trường nào vẫn nhoè thì ghi "chưa xác định" trong bảng dữ kiện, không đọc tiếp và không suy từ văn bản khác.
4. **Chỉ xuất DOCX khi người dùng yêu cầu** (`--docx`). Với văn bản hành chính thật, dựng lại theo mẫu qua officecli, không dùng DOCX thô của script.

Thời gian chuẩn: một trang scan xong trong **~16 s** (chạy `--fast`) cộng **≤2 phút** cho bước 3. Vượt 3 phút mà chưa xong nghĩa là đang đọc lại vùng đã đọc — dừng, ghi phần chưa xác định, báo người dùng.

## Số đo (trang scan A4, 39 dòng)

| Cấu hình | Thời gian | CER |
|---|---|---|
| Tesseract `vie --psm 6`, 200 dpi | 1,0 s | 34,4% |
| Pipeline cũ (medium det, 300 dpi, từng dòng, 3x) | 22–23 s | 13,4% |
| **`--fast` (small det, 200 dpi, batch, 2x)** | **15,7 s** | **13,9%** |

Detector small nhanh 6x medium với CER tương đương (`0,57 s` vs `3,40 s`). Nhận dạng theo lô nhanh 2x so với từng dòng. Phóng 3x không cải thiện so với 2x.

Baseline khi không có skill: agent dựng tesseract + Apple Vision, cắt tay ~12 vùng, **22 phút**, vẫn sai `MY THUẬN`, `tuyền`, `Cổ phần`.

## Sai sót đặc trưng phải soát

- Dấu thanh dễ lẫn: `thời/thòi`, `bảo/bào`, `tiền/tiên`, `kèm/kêm`, `thẩm/thấm`.
- Chữ Đ/D nhoè: `PMUMT-ĐHDA3` — đối chiếu với các văn bản cùng cơ quan nếu không đọc chắc.
- Cột đôi ở header (cơ quan | quốc hiệu) bị ghép thành một dòng — chấp nhận, đọc bằng mắt.
- Dòng dài vắt qua 2 dòng vật lý: giữ nguyên, không tự nối.

## Cài đặt (một lần)

```bash
bash scripts/ocr-setup.sh
```

Script tạo `~/.ocr-vi/venv`, cài PaddlePaddle 3.3.0 CPU, paddleocr, vietocr, torch và tải trọng số về `~/.ocr-vi/`. Chạy lại nhiều lần an toàn.

Cần Python 3.9–3.13 (PaddlePaddle chưa hỗ trợ 3.14/3.15) và `pdftoppm` (poppler).

Trọng số VietOCR tải về `~/.ocr-vi/`. `vocr.vn` có chứng chỉ SSL hết hạn nên script tự tắt verify; `setuptools<81` bắt buộc vì `gdown` còn import `pkg_resources`.

## Đầu ra JSON

`out.json` là mảng trang, mỗi trang có `lines[]` với `text`, `x0/y0/x1/y1`, và `label` khi dòng nằm ở cột nhãn hẹp bên trái (bảng 2 cột kiểu `ĐKC 43.1 | nội dung`).
