#!/usr/bin/env bash
# vn-khung.sh — dựng khung văn bản hành chính từ đầu theo Nghị định 30/2020/NĐ-CP.
#
# Dùng khi KHÔNG có văn bản mẫu của cơ quan. Cấu trúc phát ra khớp Mẫu 1.4/1.5
# Phụ lục III, nên vn-vb.py tao/sua dùng được trên file này y như trên mẫu thật.
#
# Cách dùng:
#   vn-khung.sh <file.docx> [--loai cong-van] [--chu-quan …] [--co-quan …] …
#
# Cờ: --chu-quan --co-quan --ky-hieu --ten-loai --trich-yeu --dia-danh-ngay
#     --quyen-han --chuc-vu --ho-ten --kinh-gui --loai cong-van
# Mọi cờ đều có mặc định "……" — chạy trơn lấy khung trắng.
set -euo pipefail

OUT=""; LOAI="ten-loai"
CQ_CQUAN="……"; CQ_BANHANH="……"; KY_HIEU="Số: ……/……"
TEN_LOAI="……"; TRICH_YEU="……"; DIA_DANH="……, ngày …… tháng …… năm ……"
QUYEN_HAN="……"; CHUC_VU="……"; HO_TEN="……"; KINH_GUI="……"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --chu-quan)      CQ_CQUAN="$2"; shift 2 ;;
    --co-quan)       CQ_BANHANH="$2"; shift 2 ;;
    --ky-hieu)       KY_HIEU="$2"; shift 2 ;;
    --ten-loai)      TEN_LOAI="$2"; shift 2 ;;
    --trich-yeu)     TRICH_YEU="$2"; shift 2 ;;
    --dia-danh-ngay) DIA_DANH="$2"; shift 2 ;;
    --quyen-han)     QUYEN_HAN="$2"; shift 2 ;;
    --chuc-vu)       CHUC_VU="$2"; shift 2 ;;
    --ho-ten)        HO_TEN="$2"; shift 2 ;;
    --kinh-gui)      KINH_GUI="$2"; shift 2 ;;
    --loai)          LOAI="$2"; shift 2 ;;
    -*) echo "vn-khung: không rõ cờ $1" >&2; exit 2 ;;
    *)  if [[ -z "$OUT" ]]; then OUT="$1"; shift
        else echo "vn-khung: thừa tham số $1" >&2; exit 2; fi ;;
  esac
done
[[ -n "$OUT" ]] || { echo "vn-khung: thiếu tên file .docx" >&2; exit 2; }
command -v officecli >/dev/null || { echo "vn-khung: chưa cài officecli — xem Cổng 0 trong SKILL.md" >&2; exit 3; }

F="$OUT"
officecli close "$F" >/dev/null 2>&1 || true
officecli create "$F"
officecli open "$F"

 # ── Kỹ thuật trình bày (Phụ lục I Mục I): A4 dọc, lề, Times New Roman ──────────
 # Số trang: canh giữa lề trên, 13pt, đứng, ẩn ở trang 1
 # ── BẢNG 1: đầu trang, 2 dòng × 2 cột không viền (Mẫu 1.4/1.5) ────────────────
 #   dòng 1: ô 2 (cơ quan chủ quản + cơ quan ban hành) | ô 1 (Quốc hiệu + Tiêu ngữ)
 #   dòng 2: ô 3 (Số, ký hiệu [+ ô 5b V/v])            | ô 4 (địa danh, ngày)
 # dòng 1: mỗi ô cần 2 đoạn → thêm đoạn thứ 2 vào từng ô
 # dòng 2: ô 3 = Số-ký hiệu 13 đứng; ô 4 = địa danh-ngày 13 nghiêng
 # ── BẢNG 2: Kính gửi (Mẫu 1.5). Mẫu 1.4 không có bảng này. ───────────────────
 # ── Ô 6: thân văn bản. vn-vb.py cần ≥2 đoạn CÓ CHỮ để chọn donor đậm/thường. ──
 # Đoạn đậm = mẫu tiêu đề mục; đoạn thường = mẫu lời văn. Định dạng đúng Phụ lục I.
 # ── BẢNG CUỐI: ô 9b Nơi nhận (trái) + ô 7a/7b/7c khối ký (phải) ───────────────
 # Bảng ký là bảng CUỐI: công văn có 3 bảng (đầu trang, Kính gửi, ký) → tbl[3];
 # văn bản có tên loại chỉ 2 bảng (đầu trang, ký) → tbl[2].
 if [[ "$LOAI" == "cong-van" ]]; then K=3; else K=2; fi
 python3 - "$F" "$LOAI" "$CQ_CQUAN" "$CQ_BANHANH" "$KY_HIEU" "$DIA_DANH" "$TRICH_YEU" "$TEN_LOAI" "$KINH_GUI" "$QUYEN_HAN" "$CHUC_VU" "$HO_TEN" <<'PY' | officecli batch "$F"
import json
import sys

_, path, loai, cq_cquan, cq_banhanh, ky_hieu, dia_danh, trich_yeu, ten_loai, kinh_gui, quyen_han, chuc_vu, ho_ten = sys.argv
commands = []

def add(command, target, kind=None, **props):
    item = {"command": command}
    item["parent" if command == "add" else "path"] = target
    if kind is not None:
        item["type"] = kind
    if props:
        item["props"] = props
    commands.append(item)

add("set", "/", titlePage="true", **{"docDefaults.font": "Times New Roman", "docDefaults.fontSize": "13pt"})
add("set", "/section[1]", pageWidth="21cm", pageHeight="29.7cm", marginTop="2cm", marginBottom="2cm", marginLeft="3cm", marginRight="2cm", marginHeader="0.5cm", marginFooter="0.5cm")
add("add", "/", "header", **{"type": "first", "text": " "})
add("add", "/", "header", **{"type": "default", "field": "page", "size": "13pt", "align": "center"})
add("add", "/body", "table", rows="2", cols="2", width="100%", **{"border.all": "none", "layout": "fixed", "colWidths": "3828,5978", "indent": "-426"})
add("set", "/body/tbl[1]/tr[1]", c1=cq_cquan, c2="CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM")
add("add", "/body/tbl[1]/tr[1]/tc[1]", "paragraph", text=cq_banhanh)
add("add", "/body/tbl[1]/tr[1]/tc[2]", "paragraph", text="Độc lập - Tự do - Hạnh phúc")
add("set", "/body/tbl[1]/tr[1]/tc[1]/p[1]", align="center", size="12pt")
add("set", "/body/tbl[1]/tr[1]/tc[1]/p[2]", align="center", size="13pt", bold="true", **{"pbdr.bottom": "single;6;000000"})
add("set", "/body/tbl[1]/tr[1]/tc[2]/p[1]", align="center", size="13pt", bold="true")
add("set", "/body/tbl[1]/tr[1]/tc[2]/p[2]", align="center", size="14pt", bold="true", **{"pbdr.bottom": "single;6;000000"})
add("set", "/body/tbl[1]/tr[2]", c1=ky_hieu, c2=dia_danh)
add("set", "/body/tbl[1]/tr[2]/tc[1]/p[1]", align="center", size="13pt")
add("set", "/body/tbl[1]/tr[2]/tc[2]/p[1]", align="center", size="13pt", italic="true")
if loai == "cong-van":
    add("add", "/body/tbl[1]/tr[2]/tc[1]", "paragraph", text=f"V/v {trich_yeu}", align="justify", size="12pt", spaceBefore="6pt")
else:
    add("add", "/body/tbl[1]/tr[2]/tc[1]", "paragraph", text="")
if loai == "cong-van":
    add("add", "/body", "table", rows="1", cols="2", width="100%", **{"border.all": "none", "layout": "fixed", "colWidths": "3544,5528", "align": "center"})
    add("set", "/body/tbl[2]/tr[1]", c1="Kính gửi:", c2=kinh_gui)
    add("set", "/body/tbl[2]/tr[1]/tc[1]/p[1]", align="right", size="14pt")
    add("set", "/body/tbl[2]/tr[1]/tc[2]/p[1]", size="14pt")
    add("add", "/body", "paragraph", text="", size="14pt")
else:
    add("add", "/body", "paragraph", text=ten_loai, align="center", size="14pt", bold="true", spaceBefore="12pt")
    add("add", "/body", "paragraph", text=trich_yeu, align="center", size="14pt", bold="true", **{"pbdr.bottom": "single;6;000000", "spaceAfter": "12pt"})
for text, bold in (("Đoạn mở đầu của văn bản.", False), ("1. Tiêu đề mục thứ nhất", True), ("Nội dung chi tiết của mục thứ nhất.", False), ("Trân trọng./.", False)):
    props = {"align": "justify", "size": "14pt", "firstLineIndent": "567", "spaceBefore": "6pt", "spaceAfter": "6pt", "lineSpacing": "1.15x"}
    if bold:
        props.update(bold="true", keepNext="true")
    add("add", "/body", "paragraph", text=text, **props)
add("add", "/body", "table", rows="1", cols="2", width="100%", **{"border.all": "none", "layout": "fixed", "colWidths": "4854,4110", "indent": "108"})
signature = f"/body/tbl[{3 if loai == 'cong-van' else 2}]/tr[1]"
add("set", signature, c1="Nơi nhận:", c2=quyen_han)
add("set", signature + "/tc[1]/p[1]", align="left", size="12pt", italic="true", bold="true")
add("add", signature + "/tc[1]", "paragraph", text="- Như trên;", align="left", size="11pt", listStyle="bullet")
add("set", signature + "/tc[1]/p[2]", listStyle="none")
add("add", signature + "/tc[1]", "paragraph", text="- Lưu: VT, ……", align="left", size="11pt", listStyle="bullet")
add("set", signature + "/tc[1]/p[3]", listStyle="none")
add("set", signature + "/tc[2]/p[1]", align="center", size="13pt", bold="true")
add("add", signature + "/tc[2]", "paragraph", text=chuc_vu, align="center", size="13pt", bold="true")
add("add", signature + "/tc[2]", "paragraph", text="(Chữ ký của người có thẩm quyền, dấu/chữ ký số của cơ quan, tổ chức)", align="center", size="12pt", italic="true")
add("add", signature + "/tc[2]", "paragraph", text="")
add("add", signature + "/tc[2]", "paragraph", text=ho_ten, align="center", size="14pt", bold="true")
print(json.dumps(commands, ensure_ascii=False))
PY
 officecli save "$F"
 officecli validate "$F"
cat <<EOF

Khung đã dựng: $F  (loại: $LOAI, bảng ký: tbl[$K])
  Cấu trúc khớp Mẫu 1.$( [[ "$LOAI" == "cong-van" ]] && echo 5 || echo 4 ) Phụ lục III NĐ30
  → vn-vb.py tao/sua dùng được trên file này y như trên mẫu của cơ quan.

  4 đoạn thân mẫu đã có sẵn (1 đậm + 3 thường) để làm donor định dạng.
  Ghi đè chúng bằng:
    vn-vb.py tao $F dan-y.txt ket-qua.docx --co-quan "…" …
EOF
