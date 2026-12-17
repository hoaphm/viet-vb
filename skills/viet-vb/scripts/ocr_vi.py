#!/usr/bin/env python3
"""OCR tiếng Việt nhanh: PDF/ảnh scan → dòng chữ + tọa độ.

Ưu tiên tốc độ: PP-OCRv6_small_det (nhanh 6x medium, CER tương đương),
VietOCR vgg_seq2seq đọc theo lô, ảnh dựng 1 lần ở 200 dpi.

Cài đặt một lần:
  python3.11 -m venv ~/.ocr-vi/venv
  ~/.ocr-vi/venv/bin/pip install "paddlepaddle==3.3.0" \
      -i https://www.paddlepaddle.org.cn/packages/stable/cpu/
  ~/.ocr-vi/venv/bin/pip install paddleocr vietocr torch torchvision "setuptools<81"
  # trọng số: xem setup.sh (vocr.vn có cert hết hạn -> bỏ verify)

Dùng:
  ocr_vi.py <pdf|png> [--fast] [--dpi N] [--out j.json] [--docx d.docx]
"""
import argparse
import json
import os
import ssl
import subprocess
import sys
import tempfile
import urllib.request

WEIGHTS = os.path.expanduser("~/.ocr-vi/vgg_seq2seq.pth")
BASE_YML = os.path.expanduser("~/.ocr-vi/base.yml")
SEQ_YML = os.path.expanduser("~/.ocr-vi/vgg-seq2seq.yml")
SSL_CTX = ssl._create_unverified_context()  # ponytail: vocr.vn cert het han
SCALE = int(os.environ.get("OCR_SCALE", "2"))


def download_once():
    os.makedirs(os.path.dirname(WEIGHTS), exist_ok=True)
    for url, dst in [
        ("https://vocr.vn/data/vietocr/vgg_seq2seq.pth", WEIGHTS),
        ("https://vocr.vn/data/vietocr/config/base.yml", BASE_YML),
        ("https://vocr.vn/data/vietocr/config/vgg-seq2seq.yml", SEQ_YML),
    ]:
        if os.path.exists(dst):
            continue
        print(f"tải {url}", file=sys.stderr)
        with urllib.request.urlopen(url, context=SSL_CTX, timeout=180) as r, \
                open(dst, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)


def to_images(path, dpi):
    if path.lower().endswith(".pdf"):
        tmp = tempfile.mkdtemp(prefix="ocr_vi_")
        subprocess.run(["pdftoppm", "-png", "-r", str(dpi), path, f"{tmp}/pg"],
                       check=True)
        return sorted(os.path.join(tmp, f) for f in os.listdir(tmp)
                      if f.endswith(".png"))
    return [path]


def group_rows(lines, split_ratio=0.28):
    """Gộp dòng cùng hàng; nhãn hẹp bên trái thành `label` của dòng nội dung."""
    if not lines:
        return lines
    cutoff = max(l["x1"] for l in lines) * split_ratio
    lines.sort(key=lambda l: (l["y0"], l["x0"]))

    rows = []
    for line in lines:
        prev = rows[-1] if rows else None
        same_row = prev and abs(line["y0"] - prev[-1]["y0"]) < max(
            12, (line["y1"] - line["y0"]) * 0.5)
        (prev if same_row else rows).append(line) if same_row else rows.append([line])

    out = []
    for row in rows:
        labels = [l for l in row if l["x1"] <= cutoff]
        body = [l for l in row if l["x1"] > cutoff]
        if labels and body:
            body[0] = dict(body[0], label=" ".join(l["text"] for l in labels))
        if len(body) > 1:
            body.sort(key=lambda l: l["x0"])
            out.append(dict(
                body[0], text="  ".join(l["text"] for l in body),
                x0=min(l["x0"] for l in body), x1=max(l["x1"] for l in body),
                y0=min(l["y0"] for l in body), y1=max(l["y1"] for l in body)))
        else:
            out.extend(body or labels)
    return out


def write_docx(pages, path):
    def cli(*a):
        p = subprocess.run(["officecli", *a], capture_output=True, text=True)
        if p.returncode != 0:
            sys.exit(f"officecli lỗi: {p.stdout}{p.stderr}")

    if os.path.exists(path):
        cli("close", path)
        os.remove(path)
    cli("create", path)
    cli("add", path, "/styles", "--type", "style", "--prop", "id=Normal",
        "--prop", "type=paragraph", "--prop", "name=Normal",
        "--prop", "font=Times New Roman", "--prop", "size=13pt")

    batch = []
    for page in pages:
        for line in page["lines"]:
            text = line["text"]
            if line.get("label"):
                text = f"{line['label']}  {text}"
            batch.append({"command": "add", "parent": "/body", "type": "paragraph",
                          "props": {"text": text, "size": "13pt",
                                    "align": "both", "spaceAfter": "6pt",
                                    "font": "Times New Roman"}})
    if batch:
        tmp = tempfile.mktemp(suffix=".json")
        json.dump(batch, open(tmp, "w"), ensure_ascii=False)
        cli("batch", path, "--input", tmp)
        os.remove(tmp)
    cli("save", path)
    cli("close", path)
    print(f"đã ghi {path}", file=sys.stderr)


def build_parser():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("--dpi", type=int, default=None,
                    help="mặc định 300 (200 khi --fast)")
    ap.add_argument("--out", help="ghi JSON thay vì in stdout")
    ap.add_argument("--docx", help="xuất .docx (dùng officecli)")
    ap.add_argument("--fast", action="store_true",
                    help="ưu tiên tốc độ: detector small, 200 dpi (CER ~14%% so với 13%%)")
    return ap


def main():
    args = build_parser().parse_args()
    if args.dpi is None:
        args.dpi = 200 if args.fast else 300

    download_once()
    import yaml
    import torch
    from PIL import Image
    from paddleocr import TextDetection
    from vietocr.tool.predictor import Predictor

    det = TextDetection(
        model_name="PP-OCRv6_small_det" if args.fast else "PP-OCRv6_medium_det")
    cfg = yaml.safe_load(open(BASE_YML))
    cfg.update(yaml.safe_load(open(SEQ_YML)))
    cfg["device"] = "mps" if torch.backends.mps.is_available() else "cpu"
    cfg["weights"] = WEIGHTS
    cfg["predictor"]["beamsearch"] = False
    cfg["dataset"]["image_height"] = 32  # 48 làm sai dấu, đã đo
    rec = Predictor(cfg)

    pages = []
    for page_no, img_path in enumerate(to_images(args.input, args.dpi), 1):
        img = Image.open(img_path).convert("RGB")
        polys = det.predict(img_path)[0].json["res"]["dt_polys"]

        crops, boxes = [], []
        for p in polys:
            xs = [q[0] for q in p]
            ys = [q[1] for q in p]
            h = max(ys) - min(ys)
            # nới 26px ngang + 28% cao để không cụt dấu trên/dưới
            boxes.append((max(0, int(min(xs)) - 26),
                          max(0, int(min(ys)) - h * 0.28),
                          min(img.width, int(max(xs)) + 26),
                          min(img.height, int(max(ys)) + h * 0.28)))
        for bx in boxes:
            c = img.crop(bx)
            crops.append(c.resize((c.width * SCALE, c.height * SCALE),
                                  Image.LANCZOS))

        texts = rec.predict_batch(crops) if crops else []
        lines = [{"text": t, "x0": int(b[0]) + 26, "y0": int(b[1]),
                  "x1": int(b[2]) - 26, "y1": int(b[3])}
                 for t, b in zip(texts, boxes)]

        lines = group_rows(lines)
        pages.append({"page": page_no, "image": img_path, "lines": lines})
        for l in lines:
            label = f"{l['label']}  |  " if l.get("label") else ""
            print(f"[p{page_no} y{l['y0']:5d}] {label}{l['text']}")

    if args.out:
        json.dump(pages, open(args.out, "w"), ensure_ascii=False, indent=1)
        print(f"\nđã ghi {args.out}", file=sys.stderr)
    if args.docx:
        write_docx(pages, args.docx)


def selftest():
    """group_rows: nhãn hẹp cùng hàng phải dính vào dòng nội dung."""
    L = lambda t, x0, y0, x1, y1: {"text": t, "x0": x0, "y0": y0, "x1": x1, "y1": y1}
    lines = [
        L("ĐKC 43.1", 361, 784, 621, 837),
        L("Mức phạt: Theo quy định.", 683, 777, 1928, 851),
        L("dòng nội dung tiếp", 687, 858, 2268, 932),
        L("ĐKC 43.2", 368, 858, 628, 922),
        L("tiêu đề giữa", 1104, 1345, 1644, 1413),
    ]
    out = group_rows(lines)
    assert len(out) == 3, f"mong 3 hàng, được {len(out)}"
    assert out[0]["label"] == "ĐKC 43.1" and out[0]["text"].startswith("Mức phạt"), out[0]
    assert out[1]["label"] == "ĐKC 43.2" and out[1]["text"] == "dòng nội dung tiếp", out[1]
    assert "label" not in out[2], "tiêu đề rộng không được thành nhãn"

    # hai mảnh cùng hàng (nhãn + số tiền phải) phải nối lại
    two = [L("a) Chi phí:", 100, 10, 400, 40), L("58.605.816.547 đồng;", 1500, 10, 2200, 40)]
    joined = group_rows(two)
    assert len(joined) == 1 and "58.605.816.547" in joined[0]["text"], joined

    help_text = build_parser().format_help()
    assert "--fast" in help_text and "14% so với 13%" in help_text, help_text
    print("selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        main()
