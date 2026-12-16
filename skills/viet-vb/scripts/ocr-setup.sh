#!/usr/bin/env bash
# Cài môi trường OCR tiếng Việt cho skill viet-vb (chạy một lần).
set -euo pipefail

VENV=${VENV:-$HOME/.ocr-vi/venv}
PY=${PY:-python3.11}
DATA=$HOME/.ocr-vi

if [ ! -x "$VENV/bin/python" ]; then
  "$PY" -m venv "$VENV"
fi

"$VENV/bin/pip" install -q --upgrade pip "setuptools<81"
"$VENV/bin/pip" install -q "paddlepaddle==3.3.0" \
  -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
"$VENV/bin/pip" install -q paddleocr vietocr torch torchvision

# trọng số VietOCR — vocr.vn có chứng chỉ SSL hết hạn nên bỏ verify
"$VENV/bin/python" - <<'PY'
import os, ssl, urllib.request
ctx = ssl._create_unverified_context()
dst = os.path.expanduser("~/.ocr-vi")
os.makedirs(dst, exist_ok=True)
for name, url in [
    ("vgg_seq2seq.pth", "https://vocr.vn/data/vietocr/vgg_seq2seq.pth"),
    ("base.yml", "https://vocr.vn/data/vietocr/config/base.yml"),
    ("vgg-seq2seq.yml", "https://vocr.vn/data/vietocr/config/vgg-seq2seq.yml"),
]:
    path = os.path.join(dst, name)
    if os.path.exists(path):
        continue
    print("tải", name)
    with urllib.request.urlopen(url, context=ctx, timeout=180) as r, open(path, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
PY

"$VENV/bin/python" -c "import paddle, paddleocr, torch, vietocr; print('ok')"
"$VENV/bin/python" "$(dirname "$0")/ocr_vi.py" --selftest
