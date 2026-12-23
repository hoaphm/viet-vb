# OCR cho hồ sơ scan

Xử lý PDF scan/ảnh khi soạn văn bản. **Ưu tiên tốc độ**, chấp nhận sai dấu thanh phải soát tay. Văn bản hành chính cần chính xác tuyệt đối ở số văn bản, ngày, mã căn cứ — phần đó luôn phải xác minh riêng.

## Quy trình

1. **Kiểm lớp text trước.** Thử `markitdown` (MCP `convert_to_markdown` với `file://<đường dẫn>` hoặc CLI `markitdown "file.pdf"`) — ra chữ thì dùng luôn, không cần OCR. Không ra chữ thì `pdftotext -f 1 -l 2 "file.pdf" -` để xác nhận; có chữ thì dùng `read`.
2. **Chạy OCR:**
   ```bash
   ~/.ocr-vi/venv/bin/python ~/.omp/plugins/node_modules/viet-vb/skills/viet-vb/scripts/ocr_vi.py "file.pdf" --fast --out out.json
   ```
   (Nếu cài thủ công vào `~/.omp/agent/skills/viet-vb`, thay đường dẫn script tương ứng.) Trong quy trình skill, ưu tiên tốc độ bằng `--fast`: detector `PP-OCRv6_small_det`, `200` dpi, nhận dạng theo lô trên `mps` (Apple Silicon) hoặc `cpu`, phóng `OCR_SCALE=2`. Khi bỏ `--fast`, script mặc định dùng `PP-OCRv6_medium_det` và `300` dpi (có thể chỉnh riêng bằng `--dpi N`).
3. **Xác minh đúng 4 trường, không hơn:** số văn bản; ngày ban hành; các số/ngày hợp đồng trong `Căn cứ`; mã đơn vị (`PMUMT-ĐHDA3`). Render **một** ảnh 400 dpi cho mỗi trang (`pdftoppm -r 400 -f N -l N`), crop cả 4 vùng trên cùng ảnh đó, đọc bằng `read` — tối đa 2 lượt đọc. Trường nào vẫn nhoè thì ghi "chưa xác định" trong bảng dữ kiện, không đọc tiếp và không suy từ văn bản khác.
4. **Chỉ xuất DOCX khi người dùng yêu cầu** (`--docx`). `--docx` xuất văn bản thuần qua `officecli` (Times New Roman 13pt, căn đều, cách đoạn 6pt, nối `label` nếu có, không dựng lại bảng). Với văn bản hành chính thật, dựng lại theo mẫu qua `officecli`, không dùng DOCX thô của script.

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
bash ~/.omp/plugins/node_modules/viet-vb/skills/viet-vb/scripts/ocr-setup.sh
```

Nếu cài thủ công tại `~/.omp/agent/skills/viet-vb`, chạy `bash ~/.omp/agent/skills/viet-vb/scripts/ocr-setup.sh` (hoặc `bash scripts/ocr-setup.sh` từ thư mục skill). Script tạo `~/.ocr-vi/venv` (ghi đè bằng `VENV=...`), cài `"setuptools<81"`, `paddlepaddle==3.3.0` CPU, `paddleocr`, `vietocr`, `torch`, `torchvision`, tải trọng số về `~/.ocr-vi/`, kiểm tra import và chạy `--selftest`. Chạy lại nhiều lần an toàn.

Yêu cầu hệ thống:
- `python3.11`: executable mặc định `PY=${PY:-python3.11}` trong `ocr-setup.sh` (có thể truyền `PY=python3.12` nếu dùng Python 3.9–3.13 tương thích PaddlePaddle 3.3.0; PaddlePaddle chưa hỗ trợ 3.14/3.15).
- `poppler`: gồm `pdftoppm` (dựng ảnh PNG từ PDF trong `ocr_vi.py` và bước crop 400 dpi) và `pdftotext` (kiểm tra lớp text ở bước 1).

Lưu ý bảo mật và phụ thuộc: trọng số VietOCR (`vgg_seq2seq.pth`, `base.yml`, `vgg-seq2seq.yml`) tải về `~/.ocr-vi/`. `vocr.vn` có chứng chỉ SSL hết hạn nên `ocr-setup.sh` (cũng như `download_once()` trong `ocr_vi.py` nếu tệp chưa có) tắt xác minh SSL khi tải; `setuptools<81` bắt buộc vì `gdown` còn import `pkg_resources`. Detector `PP-OCRv6_*_det` được PaddleOCR tải về `~/.paddlex/` ở lần chạy OCR đầu tiên.

## Kiểm tra nhanh & ví dụ chạy

```bash
# Kiểm tra logic ghép hàng (không nạp model ML)
~/.ocr-vi/venv/bin/python ~/.omp/plugins/node_modules/viet-vb/skills/viet-vb/scripts/ocr_vi.py --selftest

# Ví dụ OCR (--fast: 200 dpi + small det; bỏ --fast: 300 dpi + medium det; hỗ trợ --dpi N, --out, --docx, --help)
~/.ocr-vi/venv/bin/python ~/.omp/plugins/node_modules/viet-vb/skills/viet-vb/scripts/ocr_vi.py "file.pdf" --fast --out out.json
```

## Đầu ra JSON

`out.json` là mảng trang, mỗi trang có `lines[]` với `text`, `x0/y0/x1/y1`, và `label` khi dòng nằm ở cột nhãn hẹp bên trái (bảng 2 cột kiểu `ĐKC 43.1 | nội dung`).
