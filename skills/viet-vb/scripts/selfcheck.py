#!/usr/bin/env python3
"""selfcheck — chạy vòng tao → (user sửa tay) → sua → soat trên mẫu tự dựng, assert kết quả.

Chạy: python3 scripts/selfcheck.py
Không cần mạng, không cần file của người dùng. Tạo file tạm trong thư mục tạm.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VN = [sys.executable, str(HERE / "vn-vb.py")]
KHUNG = str(HERE / "vn-khung.sh")

loi: list[str] = []


def run(*args: str, check: bool = True) -> str:
    r = subprocess.run(list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise AssertionError(f"lệnh lỗi: {' '.join(args[:4])}\n{r.stdout[-400:]}\n{r.stderr[-400:]}")
    return r.stdout + r.stderr


def oc(*args: str, check: bool = True) -> str:
    return run("officecli", *args, check=check)


def kiem(dieu_kien: bool, msg: str) -> None:
    print(("  ✓ " if dieu_kien else "  ✗ ") + msg)
    if not dieu_kien:
        loi.append(msg)


def text_of(f: str) -> str:
    return oc("view", f, "text")


def paths_of(f: str) -> list[str]:
    """paraId của các ĐOẠN THÂN hiện trong `view text` (bảng bị gộp, không thấy)."""
    return re.findall(r"\[/body/p\[@paraId=([0-9A-Fa-f]+)\]\]", text_of(f))


body_para_ids = paths_of

def body_children_oc(f: str) -> list[dict]:
    """Con trực tiếp của /body kèm format — để kiểm align/bold của đoạn."""
    out = oc("get", f, "/body", "--depth", "1", "--json", check=False)
    i, j = out.find("{"), out.rfind("}")
    if i < 0 or j <= i:
        return []
    try:
        d = json.loads(out[i:j + 1])
    except (json.JSONDecodeError, ValueError):
        return []
    res = (d.get("data") or {}).get("results") or []
    return res[0].get("children", []) if res else []


def cell_text(f: str, path: str) -> str:
    """Chữ trong một bảng/ô. `view text` gộp bảng nên phải đọc bằng `get`."""
    out = oc("get", f, path, "--depth", "2")
    # Bỏ chuỗi nhiễu (xmlns, mã ngôn ngữ, giá trị rPr) — chỉ giữ text thật.
    return " ".join(x for x in re.findall(r'"([^"]{3,120})"', out)
                    if not x.startswith(("http", "<w:", "vi-", "en-")))




def main() -> int:
    if shutil.which("officecli") is None:
        print("selfcheck: chưa cài officecli"); return 2
    tmp = Path(tempfile.mkdtemp(prefix="vn-vb-selfcheck-"))
    try:
        # ── Dựng mẫu bằng vn-khung.sh (công văn: có bảng Kính gửi + dòng V/v) ──
        mau = tmp / "mau.docx"
        print("[1] Dựng mẫu bằng vn-khung.sh --loai cong-van")
        run("bash", KHUNG, str(mau), "--loai", "cong-van",
            "--chu-quan", "ỦY BAN NHÂN DÂN TỈNH ĐỒNG THÁP", "--co-quan", "SỞ XÂY DỰNG",
            "--ky-hieu", "Số: ……/SX-VP", "--trich-yeu", "về việc cũ",
            "--kinh-gui", "Ủy ban nhân dân tỉnh.", "--quyen-han", "KT. GIÁM ĐỐC",
            "--chuc-vu", "PHÓ GIÁM ĐỐC", "--ho-ten", "Nguyễn Văn A")
        kiem("Validation passed" in oc("validate", str(mau)), "mẫu validate sạch")
        kiem(len(body_para_ids(str(mau))) >= 2, "khung có ≥2 đoạn thân để làm donor")
        # Mẫu thật hay có đoạn trống thừa dưới tên cơ quan ban hành — tao phải bỏ.
        oc("open", str(mau))
        oc("add", str(mau), "/body/tbl[1]/tr[1]/tc[1]", "--type", "paragraph", "--prop", "text=")
        oc("save", str(mau)); oc("close", str(mau))

        # ── tao ────────────────────────────────────────────────────────────────
        dany = tmp / "dan-y.txt"
        dany.write_text(
            "Ban A nhận được Công văn số 4001/UBND-ĐTQH ngày 28/9/2026 của UBND tỉnh. Ban A báo cáo như sau:\n"
            "## 1. Về hiện trạng công tác bảo trì\n"
            "Đã hoàn thành sửa chữa 12 vị trí hư hỏng mặt đường với tổng diện tích 1.850 m2.\n"
            "Công tác phát quang được thực hiện định kỳ hằng quý.\n"
            "## 2. Đề xuất, kiến nghị\n"
            "Kính đề nghị UBND tỉnh chỉ đạo Sở Xây dựng phối hợp kiểm tra hiện trường.\n"
            "Trân trọng./.\n", encoding="utf-8")
        kq = tmp / "ket-qua.docx"
        print("[2] vn-vb.py tao")
        out = run(*VN, "tao", str(mau), str(dany), str(kq),
                  "--co-quan", "BAN QLDA MỸ THUẬN", "--so-ky-hieu", "Số:    /PMUMT-ĐHDA3",
                  "--v-v", "rà soát công tác bảo trì đường gom", "--kinh-gui", "UBND tỉnh Đồng Tháp.",
                  "--noi-nhan", "Như trên|PMUMT:", "--luu", "+ Giám đốc (để b/c);|+ Lưu: VP.")
        kiem("Validation passed" in out, "tao: validate sạch")
        # `view text` gộp bảng thành "[Table: N rows]" → trường đầu trang phải đọc ô.
        masthead = cell_text(str(kq), "/body/tbl[1]")
        t = text_of(str(kq))
        kiem("V/v rà soát công tác bảo trì đường gom" in masthead,
             "tao: trích yếu V/v đã ghi vào ô Số-ký hiệu")
        kiem("UBND tỉnh Đồng Tháp." in cell_text(str(kq), "/body/tbl[2]"),
             "tao: Kính gửi đã ghi")
        kiem("BAN QLDA MỸ THUẬN" in masthead, "tao: tên cơ quan ban hành đã ghi")
        kiem("về việc cũ" not in masthead, "tao: trích yếu cũ của mẫu đã bị thay")
        kiem("Đoạn mở đầu của văn bản mẫu" not in t, "tao: đoạn thân mẫu cũ đã bị thay")
        # Bảng bị gộp trong `view text` → khối ký phải đọc ô, không đọc text thô.
        kho_ky = cell_text(str(kq), "/body/tbl[3]")
        kiem("KT. GIÁM ĐỐC" in kho_ky or "PHÓ GIÁM ĐỐC" in kho_ky,
             "tao: khối ký (quyền hạn/chức vụ) đã ghi")
        # Đoạn trống thừa của mẫu trong ô quốc hiệu phải bị bỏ, không để dòng trắng.
        mast = oc("get", str(kq), "/body/tbl[1]/tr[1]/tc[1]", "--depth", "1")
        kiem(mast.count("(paragraph)") == 2,
             f"tao: ô cơ quan còn đúng 2 đoạn (thấy {mast.count('(paragraph)')})")
        # Dấu gạch/thứ tự nằm trong text → bullet máy sẽ nhân đôi dấu: phải tắt.
        nr = oc("get", str(kq), "/body/tbl[3]/tr[1]/tc[1]", "--depth", "1")
        kiem("numId" not in nr, "tao: dòng nơi nhận không mang bullet máy")
        kiem("- Như trên;" in nr and "+ Giám đốc (để b/c);" in nr,
             "tao: dòng nơi nhận giữ dấu gạch gõ tay trong text")
        # Thứ tự đúng: tiêu đề 1 trước nội dung, tiêu đề 2 sau
        i1, i2, i3 = (t.find("1. Về hiện trạng"), t.find("Đã hoàn thành sửa chữa 12"),
                      t.find("2. Đề xuất, kiến nghị"))
        kiem(-1 < i1 < i2 < i3, "tao: thứ tự đoạn đúng theo dàn ý")
        kiem(t.count("1. Về hiện trạng") == 1, "tao: tiêu đề không bị nhân đôi")

        # ── user sửa tay ───────────────────────────────────────────────────────
        print("[3] Giả lập user sửa tay trong Word")
        ban_thao = tmp / "ban-thao.docx"
        shutil.copy(kq, ban_thao)
        oc("open", str(ban_thao))
        oc("set", str(ban_thao), "/", "--find", "1.850 m2", "--replace", "2.300 m2")
        p = paths_of(str(ban_thao))
        oc("set", str(ban_thao), f"/body/p[@paraId={p[2]}]",
           "--prop", "text=NGƯỜI DÙNG ĐÃ VIẾT LẠI ĐOẠN NÀY THEO Ý MÌNH.")
        oc("save", str(ban_thao)); oc("close", str(ban_thao))
        kiem("2.300 m2" in text_of(str(ban_thao)), "sửa tay: số liệu mới có trong file")
        kiem("NGƯỜI DÙNG ĐÃ VIẾT LẠI" in text_of(str(ban_thao)), "sửa tay: đoạn viết lại có trong file")

        # ── sua ────────────────────────────────────────────────────────────────
        print("[4] vn-vb.py sua (tracked changes) trên file user đã sửa")
        p = paths_of(str(ban_thao))
        neo = f"/body/p[@paraId={p[-1]}]"
        out = run(*VN, "sua", str(ban_thao),
                  "--thay", "rà soát công tác bảo trì=kiểm tra, rà soát toàn diện công tác bảo trì",
                  "--them", f"{neo}|## 3. Về nguồn kinh phí bảo trì",
                  "--them", f"{neo}|Kinh phí bảo trì năm 2026 dự kiến 2,5 tỷ đồng.",
                  "--tacgia", "Agent")
        kiem("Validation passed" in out, "sua: validate sạch")
        kiem("Không có ghi đè âm thầm" in out, "sua: báo không ghi đè âm thầm")
        kiem("(0 chỗ)" not in out, "sua: --thay có khớp")
        rev = oc("query", str(ban_thao), "revision[revision.author=Agent]")
        # 2 --them = 2 đoạn mới, mỗi đoạn 1 ins + 1 paraMarkIns (reject sạch).
        # 1 --thay = 1 ins (chữ mới) + 1 del (chữ cũ). Vậy: ins ≥ 3, paraMarkIns = 2.
        n_ins, n_pmark, n_del = (rev.count("revision.type=ins"),
                                 rev.count("revision.type=paraMarkIns"),
                                 rev.count("revision.type=del"))
        kiem(n_ins >= 3, f"sua: ≥3 tracked insertion (thấy {n_ins})")
        kiem(n_pmark == 2, f"sua: đúng 2 đoạn mới có paraMarkIns (thấy {n_pmark})")
        kiem(n_del >= 1, f"sua: --thay có tạo tracked deletion (thấy {n_del})")
        kiem("paraMarkIns" in rev, "sua: đoạn mới có paraMarkIns (reject sạch, không để lại dòng trống)")
        kiem("kiểm tra, rà soát toàn diện" in rev, "sua: nội dung thay nằm trong tracked change")

        t2 = text_of(str(ban_thao))
        kiem("2.300 m2" in t2, "sua: số liệu user sửa TAY vẫn còn")
        kiem("NGƯỜI DÙNG ĐÃ VIẾT LẠI" in t2, "sua: đoạn user viết LẠI vẫn còn")
        kiem("3. Về nguồn kinh phí bảo trì" in t2, "sua: tiêu đề mới đã thêm")
        kiem("2,5 tỷ đồng" in t2, "sua: đoạn mới đã thêm")
        kiem(t2.count("3. Về nguồn kinh phí") == 1, "sua: hai --them cùng neo không bị ngược thứ tự/nhân đôi")
        i_kf, i_nd = t2.find("3. Về nguồn kinh phí"), t2.find("Kinh phí bảo trì năm 2026")
        kiem(-1 < i_kf < i_nd, "sua: tiêu đề đứng trước nội dung (thứ tự --them đúng)")

        # ── xoa tracked ────────────────────────────────────────────────────────
        print("[5] vn-vb.py sua --xoa")
        p = paths_of(str(ban_thao))
        out = run(*VN, "sua", str(ban_thao), "--xoa", f"/body/p[@paraId={p[1]}]", "--tacgia", "Agent")
        kiem("run)" in out, "xoa: có run được đánh dấu")
        rev = oc("query", str(ban_thao), "revision[revision.author=Agent]")
        kiem("revision.type=del" in rev, "xoa: có tracked deletion")

        # ── soat ───────────────────────────────────────────────────────────────
        print("[6] vn-vb.py soat")
        out = run(*VN, "soat", str(ban_thao))
        kiem("RÀ SOÁT" in out and "Validation passed" in out, "soat: chạy được, có validate")
        kiem("21cm × 29.7cm" in out, "soat: báo khổ A4")
        # lề dưới của khung = 2cm → trong khoảng NĐ30, không được báo lệch
        kiem("lề dưới 2" not in out, "soat: không báo nhầm lề đúng chuẩn thành lệch")
        kiem("không thấy phông" not in out,
             "soat: không báo thiếu Times New Roman khi phông khai ở styles.xml")
        kiem("field PAGE" not in out,
             "soat: không báo thiếu số trang khi field PAGE nằm trong content control")

        # ── soat phải BẮT được lệch thật ───────────────────────────────────────
        print("[7] soat phải phát hiện lệch thể thức")
        lech = tmp / "lech.docx"
        shutil.copy(ban_thao, lech)
        oc("open", str(lech)); oc("set", str(lech), "/section[1]", "--prop", "marginBottom=0.8cm")
        oc("set", str(lech), "/section[1]", "--prop", "pageWidth=29.7cm")
        oc("save", str(lech)); oc("close", str(lech))
        out = run(*VN, "soat", str(lech))
        kiem("ngoài khoảng" in out and "lề dưới" in out, "soat: bắt được lề dưới lệch NĐ30")
        kiem("khổ giấy" in out or "≠ A4" in out, "soat: bắt được khổ giấy không phải A4")

        # ── từ chối file trùng tên ─────────────────────────────────────────────
        print("[8] tao phải từ chối ghi đè file đã tồn tại")
        out = run(*VN, "tao", str(mau), str(dany), str(kq), check=False)
        kiem("đã tồn tại" in out, "tao: không âm thầm ghi đè file có sẵn")

        # ── vòng 6–7 lặp: người dùng đổi lại đúng chỗ vòng trước ──────────────
        # "À khoan, đổi lại thành X" là chuyện thường, và nó rơi đúng vào chỗ ta
        # vừa đánh dấu. officecli từ chối find/replace đè lên revision wrapper →
        # phải ghi đè run ins của CHÍNH MÌNH, không cần user accept vòng trước.
        print("[9] sua vòng 2: đổi lại đúng chỗ vòng 1 còn treo")
        vong = tmp / "vong.docx"
        shutil.copy(kq, vong); oc("close", str(vong), check=False)
        run(*VN, "sua", str(vong), "--thay", "12 vị trí=20 vị trí", "--tacgia", "Agent")
        p = paths_of(str(vong))
        out2 = run(*VN, "sua", str(vong), "--thay", "20 vị trí=25 vị trí",
                   "--them", f"/body/p[@paraId={p[-1]}]|## 9. Mục thêm ở vòng hai",
                   "--tacgia", "Agent", check=False)
        kiem("chưa accept/reject" in out2, "vòng 2: có cảnh báo tracked change còn treo")
        kiem("25 vị trí" in text_of(str(vong)),
             "vòng 2: yêu cầu mới CÓ hiệu lực (không dead-end chờ user accept)")
        kiem("20 vị trí" not in text_of(str(vong)), "vòng 2: giá trị trung gian đã bị thay hẳn")
        # Gộp sạch: del duy nhất = chữ GỐC; giá trị trung gian 20 không còn dấu
        # vết nào. (--them cũng tạo ins, nên không đếm ins == 1.)
        rev2 = oc("query", str(vong), "revision[revision.author=Agent]")
        kiem(rev2.count("revision.type=del") == 1,
             "vòng 2: đúng 1 tracked deletion — gộp sạch, không xếp chồng 2 lớp")
        kiem("20 vị trí" not in rev2, "vòng 2: giá trị trung gian biến mất khỏi revision")
        kiem("12 vị trí" in rev2, "vòng 2: chữ gốc vẫn nằm trong tracked deletion")
        kiem("9. Mục thêm ở vòng hai" in text_of(str(vong)),
             "vòng 2: phần thêm mới vẫn thực hiện được")
        kiem("Validation passed" in oc("validate", str(vong)), "vòng 2: file vẫn hợp lệ")
        kiem("Không có ghi đè âm thầm" in out2, "vòng 2: không ghi đè tay người dùng")

        # ── an toàn: KHÔNG được tự động accept thay đổi của tác giả khác ───────
        print("[9b] không tự accept tracked change không phải của mình")
        nguoi = tmp / "nguoi.docx"
        shutil.copy(kq, nguoi); oc("close", str(nguoi), check=False)
        oc("open", str(nguoi))
        oc("set", str(nguoi), "/", "--find", "12 vị trí", "--replace", "19 vị trí",
           "--prop", "revision.author=NguoiDung")
        oc("save", str(nguoi)); oc("close", str(nguoi), check=False)
        out3 = run(*VN, "sua", str(nguoi), "--thay", "19 vị trí=30 vị trí",
                   "--tacgia", "Agent", check=False)
        rev_nguoi = oc("query", str(nguoi), "revision[revision.author=NguoiDung]")
        kiem(rev_nguoi.count("(revision)") == 2,
             "9b: tracked change của NguoiDung VẪN CÒN (không bị accept thay họ)")
        kiem("BỎ QUA" in out3, "9b: chỗ của tác giả khác bị bỏ qua và báo rõ")
        kiem("19 vị trí" in text_of(str(nguoi)) or "19 vị trí" in rev_nguoi,
             "9b: bản sửa của người dùng không bị đè")

        # ── phạm vi revision.action: gõ sai author KHÔNG được ăn revision ─────
        # officecli in cùng một dòng "Updated … accept" kể cả khi không khớp gì;
        # nếu tin dòng đó mà không đếm lại thì có thể đã xoá bản sửa tay của user.
        print("[9c] phạm vi revision.action — đo, không đoán")
        sel = tmp / "sel.docx"
        shutil.copy(kq, sel); oc("close", str(sel), check=False)
        oc("open", str(sel))
        oc("set", str(sel), "/", "--find", "12 vị trí", "--replace", "19 vị trí",
           "--prop", "revision.author=NguoiDung")
        oc("save", str(sel)); oc("close", str(sel), check=False)
        truoc_sel = oc("query", str(sel), "revision").count("(revision)")
        kiem(truoc_sel == 2, f"9c: dựng được 2 revision của NguoiDung (thấy {truoc_sel})")
        oc("set", str(sel), "/revision[@author=KhongTonTai]", "--prop", "revision.action=accept",
           check=False)
        oc("save", str(sel)); oc("close", str(sel), check=False)
        sau_sel = oc("query", str(sel), "revision").count("(revision)")
        kiem(sau_sel == 2, f"9c: author KHÔNG khớp → no-op, revision còn nguyên (thấy {sau_sel})")
        # Còn trần /revision thì xoá MỌI tác giả — đúng cảnh báo trong SKILL.md.
        oc("set", str(sel), "/revision", "--prop", "revision.action=accept", check=False)
        oc("save", str(sel)); oc("close", str(sel), check=False)
        sau_tran = oc("query", str(sel), "revision").count("(revision)")
        kiem(sau_tran == 0, f"9c: trần /revision xoá hết mọi tác giả (còn {sau_tran})")


        # ── Mẫu 1.4: văn bản CÓ tên loại (tờ trình) ────────────────────────────
        print("[10] Đường tờ trình (Mẫu 1.4): TÊN LOẠI + trích yếu nằm ở đoạn thân")
        mau14 = tmp / "mau14.docx"
        run("bash", KHUNG, str(mau14), "--ten-loai", "TỜ TRÌNH", "--trich-yeu", "Về việc X",
            "--chu-quan", "ỦY BAN NHÂN DÂN TỈNH ĐỒNG THÁP", "--co-quan", "SỞ XÂY DỰNG",
            "--ky-hieu", "Số: ……/TTr-SXD", "--quyen-han", "GIÁM ĐỐC")
        source14 = body_children_oc(str(mau14))
        kq14 = tmp / "ket-qua14.docx"
        out = run(*VN, "tao", str(mau14), str(dany), str(kq14),
                  "--ten-loai", "TỜ TRÌNH",
                  "--trich-yeu", "Về việc xin chủ trương đầu tư nâng cấp hệ thống camera",
                  "--quyen-han", "GIÁM ĐỐC", "--ho-ten", "Nguyễn Văn A")
        kiem("Validation passed" in out, "1.4: validate sạch")
        kiem("không ghi được" not in out and "Cần sửa tay" not in out,
             "1.4: mọi trường định vị được trong mẫu (không phải sửa tay)")
        t14 = text_of(str(kq14))
        kiem("TỜ TRÌNH" in t14, "1.4: TÊN LOẠI giữ nguyên")
        kiem("Về việc xin chủ trương đầu tư nâng cấp hệ thống camera" in t14,
             "1.4: trích yếu mới đã ghi")
        kiem("Về việc X" not in t14, "1.4: trích yếu cũ của mẫu đã bị thay")
        kiem("1. Về hiện trạng công tác bảo trì" in t14, "1.4: thân văn bản đã dựng")
        kiem("Đoạn mở đầu của văn bản mẫu" not in t14, "1.4: đoạn thân mẫu cũ đã bị thay")

        # Donor KHÔNG được lấy đoạn canh giữa (TÊN LOẠI / trích yếu). Đường `tao`
        # đã loại chúng qua `cau_truc`; đường `sua` gọi chon_donor TRỰC TIẾP nên
        # đó mới là chỗ lỗi xảy ra thật — đoạn thêm mới bị canh giữa, mất lùi đầu
        # dòng (đã gặp khi thêm mục vào tờ trình). Kiểm bằng `sua`, không bằng `tao`.
        print("[11] sua: đoạn thêm mới không bị canh giữa dù mẫu có tiêu đề canh giữa")
        for nhan, src in (("Mẫu 1.5 công văn", str(kq)), ("Mẫu 1.4 tờ trình", str(kq14))):
            f11 = tmp / f"them-{'15' if '1.5' in nhan else '14'}.docx"
            shutil.copy(src, f11); oc("close", str(f11), check=False)
            p11 = paths_of(str(f11))
            run(*VN, "sua", str(f11), "--them",
                f"/body/p[@paraId={p11[-1]}]|## 4. Mục mới thêm", "--tacgia", "Agent")
            rj = oc("query", str(f11), "revision[revision.author=Agent]", "--json")
            i, j = rj.find("{"), rj.rfind("}")
            dd = json.loads(rj[i:j + 1]) if i >= 0 else {"data": {"results": []}}
            np = next((r["format"].get("revision.nativePath") for r in dd["data"]["results"]
                       if r["format"].get("revision.type") == "ins"), None)
            al = (re.search(r"align=(\w+)", oc("get", str(f11), np or "/body")) or [None, ""])[1]
            kiem(np is not None and al == "justify",
                 f"11: {nhan} — đoạn thêm mới canh đều (align={al or 'không có'})")
        # tao must keep the original first paragraph, clone each requested role
        # from its matching donor, and preserve donor formatting and template.
        tao_paras = body_children_oc(str(kq14))
        tao_paras = [p for p in tao_paras if p.get("type") == "paragraph"]
        tao_texts = [p.get("text", "") for p in tao_paras]
        tao_heading = next((p for p in tao_paras
                            if p.get("text", "").startswith("1. Về hiện trạng")), None)
        tao_body = next((p for p in tao_paras
                         if p.get("text", "").startswith("Công tác phát quang")), None)
        body_items = [
            "Ban A nhận được Công văn số 4001/UBND-ĐTQH ngày 28/9/2026 của UBND tỉnh. Ban A báo cáo như sau:",
            "1. Về hiện trạng công tác bảo trì",
            "Đã hoàn thành sửa chữa 12 vị trí hư hỏng mặt đường với tổng diện tích 1.850 m2.",
            "Công tác phát quang được thực hiện định kỳ hằng quý.",
            "2. Đề xuất, kiến nghị",
            "Kính đề nghị UBND tỉnh chỉ đạo Sở Xây dựng phối hợp kiểm tra hiện trường.",
            "Trân trọng./.",
        ]
        kiem([p.get("text", "") for p in tao_paras if p.get("text", "") in body_items]
             == body_items, "tao batch: thân văn bản đúng thứ tự từ dàn ý")
        def source_donor(prefix: str) -> dict | None:
            return next((p for p in source14 if p.get("type") == "paragraph"
                         and p.get("text", "").startswith(prefix)), None)
        heading_donor = source_donor("1. Tiêu đề mục thứ nhất")
        body_donor = source_donor("Đoạn mở đầu")
        kiem(tao_heading is not None and heading_donor is not None
             and tao_heading.get("format", {}).get("bold") is True
             and tao_heading.get("format", {}).get("align")
             == heading_donor.get("format", {}).get("align"),
             "tao batch: tiêu đề nhận role donor đậm và giữ căn lề donor")
        kiem(tao_body is not None and body_donor is not None
             and tao_body.get("format", {}).get("align")
             == body_donor.get("format", {}).get("align")
             and tao_body.get("format", {}).get("firstLineIndent")
             == body_donor.get("format", {}).get("firstLineIndent"),
             "tao batch: lời văn giữ căn lề và thụt dòng donor")
        kiem("Đoạn mở đầu của văn bản mẫu" not in text_of(str(kq14))
             and "TỜ TRÌNH" in text_of(str(kq14)),
             "tao batch: thay thân mẫu, giữ tên loại cấu trúc")
        kiem("1. Tiêu đề mục thứ nhất" in text_of(str(mau14))
              and "Đoạn mở đầu" in text_of(str(mau14)),
              "tao batch: donor và template nguồn không bị sửa")

        # ── nhánh copy: bản sao + thay cụm tại chỗ phải giữ khung mẫu ───────────
        print("[12] copy: giữ cấu trúc và bố cục mẫu khi thay chữ")
        chep = tmp / "chep.docx"
        shutil.copy(mau, chep)
        oc("open", str(chep))
        cu, moi_chu = "Đoạn mở đầu của văn bản.", "Đoạn mở đầu của văn bản mới."
        oc("set", str(chep), "/", "--find", cu, "--replace", moi_chu)
        oc("save", str(chep)); oc("close", str(chep)); oc("open", str(chep))
        goc = body_children_oc(str(mau))
        moi = body_children_oc(str(chep))
        goc_p = [c for c in goc if c.get("type") == "paragraph"]
        moi_p = [c for c in moi if c.get("type") == "paragraph"]
        kiem(len(goc_p) == len(moi_p), "copy: số đoạn thân không đổi")
        kiem([c.get("path", "").split("/")[-1] for c in goc if c.get("type") == "table"] ==
             [c.get("path", "").split("/")[-1] for c in moi if c.get("type") == "table"],
             "copy: số bảng không đổi")
        dong_goc = [p.get("text", "") for p in goc_p]
        dong_moi = [p.get("text", "") for p in moi_p]
        doi = [(a, b) for a, b in zip(dong_goc, dong_moi) if a != b]
        kiem(len(doi) == 1 and doi[0][0] == cu and doi[0][1] == moi_chu,
             "copy: chỉ thay cụm đúng chỗ, không dựng lại thân")
        kiem(all(a == b for a, b in zip(dong_goc, dong_moi)
                 if a not in (cu, moi_chu)), "copy: phần còn lại của từng đoạn giữ nguyên")
        # Định dạng so theo VỊ TRÍ đoạn, không theo chữ: chữ đã đổi là đúng ý.
        i_goc = next(i for i, p in enumerate(goc_p) if p.get("text", "") == cu)
        f_goc = goc_p[i_goc].get("format", {})
        f_moi = moi_p[i_goc].get("format", {})
        kiem(all(f_goc.get(k) == f_moi.get(k)
                 for k in ("align", "spaceBefore", "firstLineIndent", "size")),
             "copy: định dạng đoạn giữ nguyên sau thay chữ")

    finally:
        for f in tmp.glob("*.docx"):
            oc("close", str(f), check=False)
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if loi:
        print(f"TỰ KIỂM TRA THẤT BẠI — {len(loi)} mục:")
        for x in loi:
            print("  ✗", x)
        return 1
    print("TỰ KIỂM TRA ĐẠT: mọi assert đều đúng.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
