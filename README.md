# viet-vb

Skill OMP hỗ trợ soạn thảo, đối chiếu mẫu và rà soát (tracked review) văn bản hành chính tiếng Việt theo Nghị định 30/2020/NĐ-CP (DOCX).

## Cài đặt

Cài đặt cho OMP bằng lệnh:

```bash
omp plugin install https://github.com/hoaphm/viet-vb
```

Sau khi cài đặt, cần mở phiên làm việc mới để kích hoạt skill.

Nếu cài đặt thủ công, sao chép thư mục `skills/viet-vb` vào `~/.omp/agent/skills/`.

## Yêu cầu

- `python3`
- `officecli` CLI
- `markitdown` / MCP `markitdown-mcp` (ưu tiên cho DOCX, XLSX, PPTX, PDF có lớp text, HTML, CSV, JSON, XML, EPUB, ảnh, audio, ZIP). Cài: `uv tool install markitdown` và `uv tool install markitdown-mcp`
- Tùy chọn cho render / OCR PDF scan và ảnh:
  - `soffice` (LibreOffice) để render kiểm tra phân trang
  - `python3.11` (executable mặc định `PY=python3.11` của `ocr-setup.sh`; có thể ghi đè bằng `PY=...`, cần phiên bản được PaddlePaddle 3.3.0 hỗ trợ, hiện chưa hỗ trợ 3.14/3.15)
  - `poppler` (`pdftoppm` để dựng ảnh PDF khi OCR và crop kiểm tra; `pdftotext` để kiểm tra lớp text)

## OCR PDF scan / ảnh (tùy chọn)

Cài đặt một lần theo đường dẫn plugin OMP đã cài (tạo venv bền vững `~/.ocr-vi/venv` và tải trọng số về `~/.ocr-vi/`):

```bash
bash ~/.omp/plugins/node_modules/viet-vb/skills/viet-vb/scripts/ocr-setup.sh
```

Nếu cài thủ công vào `~/.omp/agent/skills/viet-vb`, chạy:

```bash
bash ~/.omp/agent/skills/viet-vb/scripts/ocr-setup.sh
```

Có thể ghi đè biến môi trường `PY` hoặc `VENV` nếu cần (ví dụ `PY=python3.12 bash ...`). Script cài `paddlepaddle==3.3.0` (CPU), `paddleocr`, `vietocr`, `torch`, `torchvision`, `"setuptools<81"` (do `gdown` vẫn import `pkg_resources`), rồi chạy `--selftest`. Lưu ý bảo mật: máy chủ `vocr.vn` có chứng chỉ SSL hết hạn nên `ocr-setup.sh` và `ocr_vi.py` (khi thiếu tệp ở lần chạy đầu) tắt xác minh SSL khi tải trọng số VietOCR về `~/.ocr-vi/`; model detector `PP-OCRv6_*_det` được PaddleOCR tải về `~/.paddlex/` ở lần chạy đầu.

Kiểm tra nhanh logic ghép hàng:

```bash
~/.ocr-vi/venv/bin/python ~/.omp/plugins/node_modules/viet-vb/skills/viet-vb/scripts/ocr_vi.py --selftest
```

Ví dụ chạy OCR (mặc định dùng `PP-OCRv6_medium_det` ở `300` dpi; `--fast` dùng `PP-OCRv6_small_det` ở `200` dpi; hỗ trợ `--dpi N`, `--out`, `--docx`, `--help`, biến `OCR_SCALE` mặc định `2`):

```bash
~/.ocr-vi/venv/bin/python ~/.omp/plugins/node_modules/viet-vb/skills/viet-vb/scripts/ocr_vi.py "scan.pdf" --fast --out out.json
```

`--out` ghi JSON từng trang (`page`, `image`, `lines[]`); `--docx` xuất văn bản thuần qua `officecli` (Times New Roman 13pt, căn đều, không dựng lại bảng). Chi tiết quy trình OCR xem [skills/viet-vb/references/ocr-scan.md](skills/viet-vb/references/ocr-scan.md).
