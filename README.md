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
- Tùy chọn: `soffice` (LibreOffice) và môi trường ảo OCR (cài qua `scripts/ocr-setup.sh`)
