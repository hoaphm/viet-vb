#!/usr/bin/env python3
"""vn-vb — công cụ soạn/sửa văn bản hành chính tiếng Việt theo Nghị định 30/2020/NĐ-CP.

Ba lệnh:
  tao   dựng văn bản MỚI từ một file mẫu .docx + file dàn ý .txt
  sua   sửa văn bản CÓ SẴN bằng tracked changes (không ghi đè tay người dùng)
  soat  in báo cáo rà soát thể thức

Mọi thao tác đi qua `officecli`; file .docx trên đĩa luôn là nguồn sự thật.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import zipfile
import subprocess
import sys
from pathlib import Path

TAC_GIA = "vn-vb"


# ── officecli wrappers ────────────────────────────────────────────────────────
def oc(*args: str, check: bool = True) -> str:
    """Trả stdout+stderr: officecli ghi lỗi ra stderr, mà ta phải đọc được lỗi
    ("already inside", "No elements matched") để bỏ qua từng chỗ thay vì sập cả vòng."""
    try:
        r = subprocess.run(["officecli", *args], capture_output=True, text=True)
    except FileNotFoundError:
        raise SystemExit("vn-vb: chưa cài officecli — xem Cổng 0 trong SKILL.md")
    out = r.stdout + r.stderr
    if check and r.returncode != 0:
        raise SystemExit(f"vn-vb: officecli {' '.join(args[:3])}… lỗi:\n{out.strip()[:600]}")
    return out


def ocj(*args: str, check: bool = True):
    """Lấy object JSON. Output gộp cả stderr nên cắt đúng phần JSON; lệnh lỗi thì
    không có JSON → trả None để caller tự xử lý thay vì sập cả vòng lặp."""
    out = oc(*args, "--json", check=check)
    i, j = out.find("{"), out.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        return json.loads(out[i:j + 1])
    except json.JSONDecodeError:
        return None


def body_children(f: str) -> list[dict]:
    """Danh sách con trực tiếp của /body, ĐÚNG thứ tự tài liệu."""
    d = ocj("get", f, "/body", "--depth", "1") or {}
    res = (d.get("data") or {}).get("results") or []
    return res[0].get("children", []) if res else []


def fmt(c: dict) -> dict:
    return c.get("format") or {}


def is_bold(c: dict) -> bool:
    fm = fmt(c)
    for k in ("bold", "effective.bold"):
        if fm.get(k) in (True, "true"):
            return True
    return False


# ── xác định vùng thân văn bản ────────────────────────────────────────────────
def vung_than(f: str) -> tuple[list[dict], dict | None, dict | None]:
    """Trả về (các đoạn thân, bảng đầu trang, bảng cuối = khối ký/Nơi nhận).

    Đoạn thân = đoạn CÓ chữ nằm GIỮA bảng đầu tiên và bảng cuối cùng.
    Đúng cho cả Mẫu 1.4 (2 bảng) lẫn Mẫu 1.5 (3 bảng, có ô Kính gửi).
    """
    ch = body_children(f)
    tbls = [i for i, c in enumerate(ch) if c.get("type") == "table"]
    if len(tbls) < 2:
        raise SystemExit("vn-vb: file mẫu phải có ≥2 bảng (đầu trang + khối ký)")
    first, last = tbls[0], tbls[-1]
    paragraphs = [
        c for c in ch[first + 1 : last]
        if c.get("type") == "paragraph" and (c.get("text") or "").strip()
    ]
    if not paragraphs:
        raise SystemExit("vn-vb: không tìm thấy đoạn thân nào trong file mẫu")
    return paragraphs, ch[first], ch[last]


def _la_tieu_de_can_giua(p: dict) -> bool:
    """Đoạn canh giữa = TÊN LOẠI VĂN BẢN / trích yếu, KHÔNG phải đoạn thân.

    Nếu lấy nó làm donor thì mọi đoạn mới sẽ bị canh giữa, mất lùi đầu dòng —
    đúng lỗi đã gặp khi thêm mục mới vào tờ trình (Mẫu 1.4).
    """
    return (p.get("format") or {}).get("align") in ("center", "centre")


def chon_donor(paras: list[dict]) -> tuple[str, str]:
    """Chọn (đoạn mẫu cho tiêu đề mục, đoạn mẫu cho lời văn).

    Bỏ qua đoạn canh giữa (tên loại, trích yếu), vì đó không phải thân văn bản.
    """
    than = [p for p in paras if not _la_tieu_de_can_giua(p)] or paras
    hd = next((p for p in than if is_bold(p)), None)
    bd = next((p for p in than if not is_bold(p)), None)
    if bd is None:
        bd = than[0]
    if hd is None:
        hd = bd
    return hd["path"], bd["path"]


def _clone_parse(data: str) -> str:
    """data = "Copied to /body/p[@paraId=XXXX]" → lấy token cuối."""
    if " " in data:
        return data.rsplit(" ", 1)[-1].strip()
    raise SystemExit(f"vn-vb: clone donor thất bại, trả về: {data!r}")


def clone_path(f: str, donor: str, sau: str) -> str:
    """Clone đoạn `donor` vào /body, ngay sau `sau`. Giữ nguyên định dạng donor."""
    d = ocj("add", f, "/body", "--from", donor, "--after", sau) or {}
    return _clone_parse(str(d.get("data") or ""))


def clone_in(f: str, parent: str, donor: str, sau: str) -> str:
    """Clone đoạn `donor` vào trong ô `parent`, ngay sau `sau`."""
    d = ocj("add", f, parent, "--from", donor, "--after", sau) or {}
    return _clone_parse(str(d.get("data") or ""))


# ── LỆNH tao ──────────────────────────────────────────────────────────────────
def doc_dany(p: Path) -> list[tuple[bool, str]]:
    """Đọc dàn ý: '## ' = tiêu đề đậm, dòng thường = lời văn, dòng trống bỏ qua."""
    out = []
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith("## "):
            out.append((True, line[3:].strip()))
        elif line.startswith("#"):
            out.append((True, line.lstrip("#").strip()))
        else:
            out.append((False, line.strip()))
    if not out:
        raise SystemExit("vn-vb: dàn ý rỗng")
    return out


def set_text(f: str, path: str, text: str, bold: bool | None = None):
    args = ["set", f, path, "--prop", f"text={text}"]
    if bold is not None:
        args += ["--prop", f"bold={'true' if bold else 'false'}"]
    oc(*args)


def set_field(f: str, path: str, text: str, warn: list[str] | None = None) -> bool:
    """Ghi một trường đầu trang/khối ký. Trả False và báo nếu path không tồn tại.

    Im lặng bỏ qua là bẫy: mẫu có ít đoạn hơn dự đoán thì trường không được ghi
    mà không ai biết. Phải kêu lên.
    """
    if not text:
        return True
    out = oc("set", f, path, "--prop", f"text={text}", check=False)
    if "No elements matched" in out or "error" in out.lower()[:60]:
        msg = f"không ghi được {path} (mẫu không có đoạn này) — cần sửa tay: {text[:60]}"
        if warn is not None:
            warn.append(msg)
        else:
            print(f"  CẢNH BÁO: {msg}", file=sys.stderr)
        return False
    return True


# ── Định vị trường thể thức theo NỘI DUNG mẫu, không theo số thứ tự bảng ──────
# Mẫu mỗi cơ quan một khác: công văn có bảng Kính gửi, tờ trình thì không; số
# bảng và số đoạn trong mỗi ô thay đổi. Dò bằng chữ có sẵn trong mẫu mới bền.
def children(f: str, path: str) -> list[dict]:
    d = (ocj("get", f, path, "--depth", "1") or {}).get("data", {}).get("results", [])
    return d[0].get("children", []) if d else []


def dinh_vi_truong(f: str, bang_dau: str, bang_ky: str) -> dict[str, str]:
    """Ánh xạ tên trường → đường dẫn thực tế trong file mẫu này."""
    t: dict[str, str] = {}

    # Ô 1 + 2: cột trái bảng đầu trang = cơ quan chủ quản rồi cơ quan ban hành
    trai = children(f, f"{bang_dau}/tr[1]/tc[1]")
    if len(trai) >= 2:
        t["chu_quan"], t["co_quan"] = trai[0]["path"], trai[1]["path"]
    elif trai:
        t["co_quan"] = trai[0]["path"]

    # Ô 3 + 4: dòng 2 = Số-ký hiệu (trái), địa danh-ngày (phải)
    dong2_trai = children(f, f"{bang_dau}/tr[2]/tc[1]")
    dong2_phai = children(f, f"{bang_dau}/tr[2]/tc[2]")
    if dong2_trai:
        t["so_ky_hieu"] = dong2_trai[0]["path"]
    if dong2_phai:
        t["dia_danh"] = dong2_phai[0]["path"]
    # Công văn: "V/v …" là đoạn thứ 2 trong ô Số-ký hiệu
    if len(dong2_trai) > 1:
        t["v_v"] = dong2_trai[1]["path"]

    # Mẫu 1.4: TÊN LOẠI là đoạn thân IN HOA đầu tiên; trích yếu là đoạn ngay sau
    than = [c for c in body_children(f) if c.get("type") == "paragraph"]
    for i, c in enumerate(than):
        txt = (c.get("text") or "").strip()
        if txt and txt == txt.upper() and any(ch.isalpha() for ch in txt):
            t["ten_loai"] = c["path"]
            if i + 1 < len(than):
                t["trich_yeu"] = than[i + 1]["path"]
            break

    # Kính gửi: bảng riêng (Mẫu 1.5) hoặc đoạn thân bắt đầu bằng "Kính gửi"
    for c in body_children(f):
        if c.get("type") != "table" or c["path"] in (bang_dau, bang_ky):
            continue
        cell = children(f, f"{c['path']}/tr[1]/tc[2]")
        if cell:
            t["kinh_gui"] = cell[0]["path"]
        break
    else:
        for c in than:
            if (c.get("text") or "").strip().startswith("Kính gửi"):
                t["kinh_gui"] = c["path"]
                break

    # Khối ký: ô phải bảng cuối = quyền hạn, chức vụ, chỗ ký, họ tên
    day = [p for p in children(f, f"{bang_ky}/tr[1]/tc[2]") if p.get("type") == "paragraph"]
    if day:
        t["quyen_han"] = day[0]["path"]
        t["ho_ten"] = day[-1]["path"]
    if len(day) >= 2:
        t["chuc_vu"] = day[1]["path"]

    # Nơi nhận: ô trái bảng cuối; đoạn 1 là "Nơi nhận:", đoạn 2 làm donor định dạng
    nr = children(f, f"{bang_ky}/tr[1]/tc[1]")
    if nr:
        t["_nr_cell"] = f"{bang_ky}/tr[1]/tc[1]"
        t["_nr_tieu_de"] = nr[0]["path"]
        if len(nr) > 1:
            t["_nr_donor"] = nr[1]["path"]
    return t


def cmd_tao(a) -> None:
    mau, dany, out = Path(a.mau), Path(a.dany), Path(a.out)
    for p in (mau, dany):
        if not p.exists():
            raise SystemExit(f"vn-vb: không thấy {p}")
    if out.exists():
        raise SystemExit(f"vn-vb: {out} đã tồn tại — chọn tên khác hoặc xoá đi")

    # officecli giữ resident theo đường dẫn file. Nếu $out từng mở, `open` sẽ phục
    # vụ bản TRONG BỘ NHỚ chứ không phải file vừa cp → sửa nhầm bản cũ. Đóng trước.
    oc("close", str(out), check=False)
    shutil.copy(mau, out)
    f = str(out)
    oc("open", f)

    # Định vị trường TRƯỚC, trên bản sao còn nguyên của mẫu. Sau khi thân bị
    # ghi đè thì chữ để dò (TÊN LOẠI, Kính gửi) không còn nữa.
    paras, bang_dau, bang_ky = vung_than(f)
    tru = dinh_vi_truong(f, bang_dau["path"], bang_ky["path"])
    # Danh sách đoạn của /body, chốt TRƯỚC thao tác ghi đầu tiên: officecli đổi
    # đường dẫn đoạn sang p[@paraId=…] ngay khi có một lệnh ghi (kể cả xoá trong
    # ô bảng). Số thứ tự vẫn đúng, đường dẫn p[N] cũ thì không.
    doan_body = [c["path"] for c in body_children(f) if c.get("type") == "paragraph"]

    # Bản hoàn chỉnh của cơ quan không giữ đoạn trống thừa dưới tên cơ quan ban
    # hành (ô 2) — đầu trang sẽ thừa một dòng trắng. Mẫu có đoạn trống cuối ô thì
    # bỏ; ô bên phải giữ nguyên vì mẫu dùng nó cân đối chiều cao dòng.
    if "co_quan" in tru:
        cell2 = tru["co_quan"].rsplit("/", 1)[0]
        for c in [c for c in children(f, cell2) if c.get("type") == "paragraph"][2:]:
            if not (c.get("text") or "").strip():
                oc("remove", f, c["path"], check=False)

    # Đoạn cấu trúc (tên loại, trích yếu, Kính gửi) KHÔNG phải nội dung thân.
    cau_truc = {tru[k] for k in ("ten_loai", "trich_yeu", "kinh_gui") if k in tru}
    than = [p for p in paras if p["path"] not in cau_truc]
    if not than:
        raise SystemExit("vn-vb: mẫu không có đoạn thân nào để làm donor định dạng")
    hd, bd = chon_donor(than)
    vi_tri_dau = doan_body.index(than[0]["path"])
    # tao batches subsequent clone+set body edits atomically; sua stays sequential.
    # 1. Ghi đoạn đầu, rồi batch clone+text các đoạn còn lại trong một lần CLI.
    items = doc_dany(dany)
    last = than[0]["path"]
    set_text(f, last, items[0][1], bold=True if items[0][0] else None)
    # Nội dung thân theo quy ước của người dùng: Times New Roman cỡ 14.
    for p in than:
        oc("set", f, p["path"], "--prop", "font=Times New Roman", "--prop", "size=14pt",
           check=False)
    if len(items) > 1:
        paragraphs = [c for c in body_children(f) if c.get("type") == "paragraph"]
        if vi_tri_dau >= len(paragraphs):
            raise SystemExit("vn-vb: mất đoạn thân đầu sau khi ghi đè")
        last = paragraphs[vi_tri_dau]["path"]
        last_index = vi_tri_dau + 1
        commands = []
        for bold, text in items[1:]:
            donor = hd if bold else bd
            target = f"/body/p[{last_index + 1}]"
            commands.extend((
                {"command": "add", "parent": "/body", "from": donor, "after": last},
                {"command": "set", "path": target,
                 "props": {"text": text, "bold": str(bold).lower()}},
            ))
            last, last_index = target, last_index + 1
        result = ocj("batch", f, "--commands", json.dumps(commands)) or {}
        data = result.get("data")
        results = data.get("results") if isinstance(data, dict) else None
        if (result.get("success") is not True or not isinstance(results, list)
                or len(results) != len(commands) or any(not r.get("success")
                                                        for r in results if isinstance(r, dict))
                or any(not isinstance(r, dict) for r in results)):
            raise SystemExit(f"vn-vb: batch thêm đoạn thân thất bại: {results!r}")

    # 2. Xoá các đoạn thân cũ của mẫu (giữ đoạn đầu đã ghi đè + các đoạn cấu trúc).
    for p in than[1:]:
        oc("remove", f, p["path"], check=False)

    # 3. Ghi các trường thể thức. Trường nào user yêu cầu mà mẫu không có → cảnh báo.
    warn: list[str] = []
    for key in ("chu_quan", "co_quan", "so_ky_hieu", "v_v", "ten_loai", "trich_yeu",
                "dia_danh", "kinh_gui", "quyen_han", "chuc_vu", "ho_ten"):
        val = getattr(a, key) or ""
        if not val:
            continue
        if key == "v_v":
            val = f"V/v {val}"
        if key not in tru:
            warn.append(f"--{key.replace('_', '-')} «{val[:50]}» — mẫu này không có "
                        f"trường tương ứng; sửa tay hoặc chọn mẫu khác")
            continue
        set_field(f, tru[key], val, warn)

    # 4. Nơi nhận: ô trái bảng cuối, dùng đoạn mẫu của chính ô đó làm donor
    #    để giữ style bullet + cỡ 11pt.
    noi = [x.strip() for x in (a.noi_nhan or "").split("|") if x.strip()]
    luu = [x.strip() for x in (a.luu or "").split("|") if x.strip()]
    if (noi or luu) and "_nr_cell" in tru:
        cell, nr_donor = tru["_nr_cell"], tru.get("_nr_donor")
        if not nr_donor:
            warn.append("ô Nơi nhận trong mẫu chỉ có 1 đoạn, không có dòng nào làm "
                        "mẫu định dạng — cần thêm tay")
        else:
            for p in children(f, cell)[2:]:
                oc("remove", f, p["path"], check=False)
            last = None
            for i, item in enumerate(noi):
                # Không thêm dấu nếu dòng đã tự kết thúc bằng dấu.
                dau = "" if item[-1] in ":;." else ("." if i == len(noi) - 1 and not luu else ";")
                text = f"- {item}{dau}"
                if last is None:
                    set_field(f, nr_donor, text, warn); last = nr_donor
                else:
                    last = clone_in(f, cell, nr_donor, last); set_field(f, last, text, warn)
                # Dấu gạch nằm sẵn trong text nên bỏ bullet máy.
                oc("set", f, last, "--prop", "listStyle=none", check=False)
            for item in luu:
                if last is None:
                    set_field(f, nr_donor, item, warn); last = nr_donor
                else:
                    last = clone_in(f, cell, nr_donor, last); set_field(f, last, item, warn)
                if item[:2] in ("- ", "+ "):
                    oc("set", f, last, "--prop", "listStyle=none", check=False)
    elif noi or luu:
        warn.append("không tìm thấy ô Nơi nhận trong mẫu — cần thêm tay")

    oc("save", f)
    print(oc("validate", f).strip())
    print(f"\nĐã tạo: {f}")
    print(f"  {len(items)} đoạn thân | donor đậm: {hd} | donor thường: {bd}")
    print(f"  Soát lại: officecli view {f} html")
    if warn:
        print(f"\nCần sửa tay — {len(warn)} trường không ghi được vào mẫu:")
        for w in warn:
            print("  •", w)


# ── LỆNH sua — tracked changes trên file đã bị người dùng sửa tay ──────────────
# Định dạng thân văn bản, copy từ donor sang đoạn mới
PROP_COPY = ("align", "size", "spaceBefore", "spaceAfter", "lineSpacing",
             "lineRule", "firstLineIndent", "keepNext", "color", "italic")


def run_count(f: str, path: str) -> int:
    out = oc("get", f, path, "--depth", "1", check=False)
    nums = [int(x) for x in re.findall(r"/r\[(\d+)\]", out)]
    return max(nums) if nums else 0


def sua_ban_thao_minh(f: str, tacgia: str, cu: str, moi: str) -> bool:
    """Đổi lại chỗ chính TÁC GIẢ đã đánh dấu ở vòng trước.

    Vòng 6–7 người dùng thường nói "à khoan, đổi lại thành X" trước khi mở Word.
    Chỗ đó đang mang tracked change của ta (r[del]=chữ cũ, r[ins]=chữ đang đề xuất)
    → officecli từ chối find/replace đè lên. Thay vào đó ghi thẳng vào run ins của
    chính mình: một tracked change sạch, không cần user accept vòng trước.

    CHỈ đụng run do `tacgia` tạo. Run của tác giả khác (người dùng, Word) không
    bao giờ bị ghi ở đây — đó là bản sửa tay, phải để user tự quyết.
    """
    d = ocj("query", f, f"revision[revision.author={tacgia}]") or {}
    for r in (d.get("data") or {}).get("results", []):
        fm = r.get("format") or {}
        if fm.get("revision.type") != "ins":
            continue
        np = fm.get("revision.nativePath") or ""
        if not np:
            continue
        n = run_count(f, np)
        for i in range(1, n + 1):
            rp = f"{np}/r[{i}]"
            info = oc("get", f, rp, check=False)
            if "revision.type=ins" not in info:
                continue
            if cu and cu not in info:  # không phải chỗ cần đổi
                continue
            oc("set", f, rp, "--prop", f"text={moi}")
            return True
    return False


def cmd_sua(a) -> None:
    f = str(Path(a.file))
    if not Path(f).exists():
        raise SystemExit(f"vn-vb: không thấy {f}")
    tacgia = a.tacgia or TAC_GIA
    # Người dùng vừa lưu file bằng Word. Nếu officecli còn giữ resident cho đường
    # dẫn này, `open` sẽ phục vụ bản TRONG BỘ NHỚ và mọi chỉnh sửa tay bị bỏ qua.
    oc("close", f, check=False)
    oc("open", f)

    # ── 0. Preflight: tracked change của vòng trước còn treo? ──────────────────
    # officecli từ chối đánh dấu đè lên run đã nằm trong revision wrapper. Nếu vòng
    # trước chưa accept/reject thì vòng này KHÔNG được đụng vào cùng chỗ đó.
    treo = oc("query", f, "revision", check=False)
    n_treo = treo.count("(revision)")
    if n_treo:
        ai = sorted(set(re.findall(r"revision\.author=([^ ]+)", treo)))
        print(f"⚠ File còn {n_treo} tracked change chưa accept/reject "
              f"(tác giả: {', '.join(ai) or '?'}).")
        if tacgia in ai:
            print(f"  Chỗ do «{tacgia}» đánh dấu sẽ được ghi đè ngay — yêu cầu mới "
                  f"có hiệu lực luôn, không cần accept vòng trước.")
        khac = [x for x in ai if x != tacgia]
        if khac:
            print(f"  Chỗ của {', '.join(khac)} thì KHÔNG đụng tới: bỏ qua và báo ở "
                  f"cuối. Muốn sửa tiếp chỗ đó thì accept/reject trong Word trước.")

    # Snapshot TRƯỚC khi sửa. Đây là bằng chứng tay người dùng còn nguyên.
    truoc = {c["path"]: (c.get("text") or "")
             for c in body_children(f) if c.get("type") == "paragraph"}
    bo_qua: list[str] = []

    # ── 1. Thay chữ có theo dõi ────────────────────────────────────────────────
    # check=False: một chỗ trùng không được làm hỏng cả vòng lặp bước 6–7.
    for pair in a.thay or []:
        if "=" not in pair:
            raise SystemExit(f"vn-vb: --thay cần dạng 'cũ=mới', nhận: {pair!r}")
        cu, moi = pair.split("=", 1)
        out = oc("set", f, "/", "--find", cu, "--replace", moi,
                 "--prop", f"revision.author={tacgia}", check=False)
        m = re.search(r"\((\d+) matched\)", out)
        if "already inside" in out:
            # Chỗ này ta đã đánh dấu ở vòng trước. Nếu là tracked change của CHÍNH
            # tác giả này thì ghi đè run ins của mình — một tracked change sạch,
            # và yêu cầu mới của user được thực hiện ngay, không phải chờ accept.
            if sua_ban_thao_minh(f, tacgia, cu, moi):
                print(f"  thay «{cu[:32]}» → «{moi[:32]}» (ghi đè theo dõi của chính ta)")
                continue
            # Của tác giả khác (người dùng / Word) → không được đụng.
            bo_qua.append(f"«{cu[:44]}» — chỗ này nằm trong tracked change của tác giả "
                          f"khác (hoặc chưa xác định); accept/reject trong Word rồi chạy lại")
            print(f"  BỎ QUA «{cu[:38]}» (tracked change không phải của ta)")
            continue
        if m and m.group(1) == "0":
            bo_qua.append(f"«{cu[:44]}» — không tìm thấy trong văn bản, chưa thay gì")
            print(f"  KHÔNG THẤY «{cu[:38]}» — chưa thay gì")
            continue
        print(f"  thay «{cu[:38]}» → «{moi[:38]}»  ({m.group(1) if m else '?'} chỗ)")

    # ── 2. Thêm đoạn mới có theo dõi ───────────────────────────────────────────
    # `add` hỗ trợ revision.type=ins ở cấp đoạn; `set` thì KHÔNG (báo lỗi).
    # Nên: add đoạn có theo dõi, rồi chép định dạng từ donor sang.
    paras, _, _ = vung_than(f)
    hd, bd = chon_donor(paras)
    props_of = {}
    for key, donor in (("hd", hd), ("bd", bd)):
        d = (ocj("get", f, donor) or {}).get("data", {}).get("results", [{}])[0]
        fm = d.get("format") or {}
        props_of[key] = {k: fm[k] for k in PROP_COPY if fm.get(k) is not None}
    # Nhiều --them cùng một neo phải nối tiếp nhau, không chèn chồng ngược thứ tự.
    cuoi_theo_neo: dict[str, str] = {}
    for spec in a.them or []:
        if "|" not in spec:
            raise SystemExit(f"vn-vb: --them cần dạng 'neo|nội dung', nhận: {spec!r}")
        neo, text = spec.split("|", 1)
        bold = text.startswith("## ")
        if bold:
            text = text[3:].strip()
        sau = cuoi_theo_neo.get(neo, neo)
        d = ocj("add", f, "/body", "--type", "paragraph", "--after", sau,
                "--prop", f"text={text}", "--prop", "revision.type=ins",
                "--prop", f"revision.author={tacgia}", check=False)
        data = str((d or {}).get("data") or "")
        # add paragraph → "Added paragraph at /body/p[@paraId=…]"
        if "/body/p[@paraId=" not in data:
            msg = str((d or {}).get("message") or data or "lỗi officecli add")
            bo_qua.append(f"--them «{text[:40]}» — không chèn được sau {neo}: {msg[:80]}")
            print(f"  BỎ QUA thêm «{text[:38]}» (lỗi neo)")
            continue
        new = data.rsplit(" ", 1)[-1].strip()
        args = []
        for k, v in props_of["hd" if bold else "bd"].items():
            if k != "bold":
                args += ["--prop", f"{k}={v}"]
        if bold:
            args += ["--prop", "bold=true"]
        if args:
            oc("set", f, new, *args, check=False)
        cuoi_theo_neo[neo] = new
        print(f"  thêm: {new}  «{text[:52]}»")

    # ── 3. Xoá đoạn có theo dõi ────────────────────────────────────────────────
    # revision.type=del chỉ nhận ở cấp RUN, không nhận ở cấp đoạn. Đánh dấu từng
    # run của đoạn. Dấu đoạn (paraMarkDel) officecli chưa hỗ trợ → sau khi người
    # dùng Accept, đoạn có thể còn lại một dòng trống; xoá tay nếu cần.
    for doan in a.xoa or []:
        n = run_count(f, doan)
        if n == 0:
            bo_qua.append(f"--xoa {doan} — không tìm thấy đoạn này")
            print(f"  BỎ QUA xoá {doan} (không có đoạn này)")
            continue
        for i in range(1, n + 1):
            r = oc("set", f, f"{doan}/r[{i}]", "--prop", "revision.type=del",
                   "--prop", f"revision.author={tacgia}", check=False)
            if "already inside" in r:
                bo_qua.append(f"--xoa {doan} — run {i} đã nằm trong tracked change cũ")
                continue
        print(f"  xoá: {doan} ({n} run)")

    oc("save", f)
    print(oc("validate", f).strip())

    # ── 4. Bằng chứng: không chỗ nào bị ghi đè âm thầm ──────────────────────────
    # Bất biến cần giữ: MỌI khác biệt trước/sau đều mang dấu tracked change của
    # tác giả. Đoạn nào đổi mà KHÔNG có revision = bị ghi đè thẳng, người dùng
    # không thấy trong Word → phải kêu lên.
    sau = {c["path"]: (c.get("text") or "")
           for c in body_children(f) if c.get("type") == "paragraph"}
    rev_out = oc("query", f, f'revision[revision.author={tacgia}]', check=False)
    co_dau = set(re.findall(
        r"revision\.nativePath=(/body/p\[@paraId=[0-9A-Fa-f]+\])", rev_out))
    them = set(sau) - set(truoc)
    bi_mat = set(truoc) - set(sau)
    doi = {p for p in (set(truoc) & set(sau)) if truoc[p] != sau[p]}
    ghi_de = [p for p in (doi | bi_mat) if p not in co_dau]
    if bo_qua:
        print(f"\n⚠ {len(bo_qua)} chỗ bị bỏ qua (không làm hỏng file):")
        for x in bo_qua:
            print("  •", x)
    if ghi_de:
        print("⚠ Những đoạn này bị đổi mà KHÔNG có tracked change — người dùng sẽ "
              "không thấy trong Word, kiểm tra lại:")
        for p in ghi_de[:6]:
            print(f"   {p}\n     trước: {truoc.get(p, '<không có>')[:70]!r}"
                  f"\n     sau  : {sau.get(p, '<mất>')[:70]!r}")
    else:
        print("✓ Không có ghi đè âm thầm: mọi thay đổi đều mang dấu tracked change, "
              "người dùng duyệt được từng chỗ trong Word.")

    print(f"✓ Thay đổi có theo dõi của «{tacgia}»: {rev_out.count('(revision)')}")
    print("  Người dùng mở trong Word → Review → All Markup để duyệt từng thay đổi.")



# ── LỆNH soat ────────────────────────────────────────────────────────────────
def cmd_soat(a) -> None:
    f = str(Path(a.file))
    sec = (ocj("get", f, "/section[1]") or {}).get("data", {}).get("results", [{}])[0]
    s = sec.get("format") or sec
    loi = []
    kich = (s.get("pageWidth"), s.get("pageHeight"))
    if kich != ("21cm", "29.7cm"):
        loi.append(f"khổ giấy {kich} ≠ A4 (21cm, 29.7cm)")
    for key, lo, hi, ten in (("marginTop", 2.0, 2.5, "lề trên"), ("marginBottom", 2.0, 2.5, "lề dưới"),
                             ("marginLeft", 3.0, 3.5, "lề trái"), ("marginRight", 1.5, 2.0, "lề phải")):
        v = str(s.get(key, "")).replace("cm", "")
        try:
            n = float(v)
        except ValueError:
            loi.append(f"{ten}: không đọc được ({s.get(key)})")
            continue
        # Phụ lục I NĐ30 quy định khoảng cứng. Mẫu riêng của cơ quan có thể cố ý
        # khác — báo đúng sự thật, để người dùng quyết định, không tự nới khoảng.
        if not (lo <= n <= hi):
            loi.append(f"{ten} {n}cm ngoài khoảng {lo:g}–{hi:g}cm quy định tại Phụ lục I NĐ30")

    # Phông: `view stats` chỉ đếm phông eastAsia (PMingLiU…) nên bỏ sót Times New
    # Roman khai ở ascii/hAnsi. Đếm thẳng trong document.xml mới đúng sự thật.
    try:
        with zipfile.ZipFile(f) as z:
            doc = "".join(z.read(n).decode("utf-8", "replace")
                          for n in ("word/document.xml", "word/styles.xml")
                          if n in z.namelist())
    except Exception:
        doc = ""
    if "Times New Roman" not in doc and "Times New Roman" not in stats:
        loi.append("không thấy phông Times New Roman khai trong thân văn bản")
    text = oc("view", f, "text", check=False)
    for dau in ("[[", "TODO", "lorem", "{", "}}", "xxx"):
        if dau in text:
            loi.append(f"còn sót chỗ giữ chỗ {dau!r} trong văn bản")
    # Số trang: field PAGE nằm ở header canh giữa lề trên — KHÔNG nhất thiết là
    # /header[1] (mẫu có header chẵn/lẻ thì nó ở /header[2]). Quét mọi header.
    try:
        with zipfile.ZipFile(f) as z:
            hdr_parts = [n for n in z.namelist()
                         if re.fullmatch(r"word/header\d*\.xml", n)]
            co_page = any(b"PAGE" in z.read(n) for n in hdr_parts)
    except Exception:
        hdr_parts, co_page = [], False
    if hdr_parts and not co_page:
        loi.append("không header nào có field PAGE — số trang có thể là chữ gõ tay")

    print(f"=== RÀ SOÁT {f} ===")
    print(f"Khổ giấy : {kich[0]} × {kich[1]}")
    print(f"Lề        : trên {s.get('marginTop')} dưới {s.get('marginBottom')} "
          f"trái {s.get('marginLeft')} phải {s.get('marginRight')}")
    print(f"Trang đầu riêng (titlePage): {s.get('titlePage')}")
    print(oc("validate", f).strip())
    # Cỡ chữ nội dung: quy ước Times New Roman 14. Đo được trên run của thân,
    # không tính các khối thể thức (số, ngày, trích yếu, nơi nhận, khối ký).
    le_co = []
    for p in (ocj("query", f, "p") or {}).get("data", {}).get("results", []):
        fm = p.get("format") or {}
        sz = str(fm.get("size") or "")
        t = (p.get("text") or "").strip()
        if sz and sz not in ("14pt", "28") and len(t) > 80:
            le_co.append((p.get("path"), sz, t[:40]))
    if le_co:
        loi.append(f"{len(le_co)} đoạn nội dung không ở cỡ 14pt, ví dụ "
                   f"{le_co[0][1]} tại {le_co[0][0]} ({le_co[0][2]!r})")
    if loi:
        print("\nCần xem lại:")
        for x in loi:
            print("  •", x)
    else:
        print("\nKhông phát hiện lệch thể thức so với NĐ30.")
    print("\nChú ý: số trang, dấu, chữ ký số do Văn thư cơ quan xử lý khi phát hành — "
          "bản thảo để trống là đúng.")


def main() -> None:
    ap = argparse.ArgumentParser(prog="vn-vb", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("tao", help="dựng văn bản mới từ file mẫu + dàn ý")
    t.add_argument("mau"); t.add_argument("dany"); t.add_argument("out")
    for key, hlp in (("chu-quan", "tên cơ quan chủ quản"), ("co-quan", "tên cơ quan ban hành"),
                     ("so-ky-hieu", "dòng Số: …"), ("v-v", "trích yếu công văn"),
                     ("ten-loai", "TÊN LOẠI VĂN BẢN"), ("trich-yeu", "trích yếu nội dung"),
                     ("dia-danh", "địa danh, ngày tháng năm"), ("kinh-gui", "Kính gửi: …"),
                     ("quyen-han", "KT./TM./TL. + chức vụ"), ("chuc-vu", "chức vụ người ký"),
                     ("ho-ten", "họ tên người ký"), ("noi-nhan", "nơi nhận, phân tách bằng |"),
                     ("luu", "các dòng Lưu:, phân tách bằng |")):
        t.add_argument(f"--{key}", dest=key.replace("-", "_"), default="", help=hlp)
    t.set_defaults(fn=cmd_tao)

    s = sub.add_parser("sua", help="sửa bản thảo bằng tracked changes")
    s.add_argument("file")
    s.add_argument("--thay", action="append", metavar="'cũ=mới'", help="thay chữ có theo dõi")
    s.add_argument("--them", action="append", metavar="'neoPath|nội dung'",
                   help="thêm đoạn có theo dõi sau đoạn neo; '## ' = tiêu đề đậm")
    s.add_argument("--xoa", action="append", metavar="PATH", help="xoá đoạn có theo dõi")
    s.add_argument("--tacgia", default=TAC_GIA, help="tên tác giả tracked change")
    s.set_defaults(fn=cmd_sua)

    r = sub.add_parser("soat", help="rà soát thể thức một file .docx")
    r.add_argument("file")
    r.set_defaults(fn=cmd_soat)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
