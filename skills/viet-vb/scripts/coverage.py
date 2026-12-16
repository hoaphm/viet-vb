#!/usr/bin/env python3
"""Kiểm tên lệnh trong skill có tồn tại trong officecli/vn-vb.py. In cảnh báo, exit 0."""
import re, subprocess, sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
text = "\n".join(p.read_text(encoding="utf-8") for p in
                 [root / "SKILL.md", *sorted((root / "references").glob("*.md"))])
oc_help = subprocess.run(["officecli"], capture_output=True, text=True).stdout
oc_verbs = set(re.findall(r"^\s{2}([a-z][a-z-]*) ", oc_help, re.M))
vn_help = subprocess.run([sys.executable, str(root / "scripts/vn-vb.py"), "--help"],
                         capture_output=True, text=True).stdout
vn_cmds = set(re.findall(r"\{([a-z,]+)\}", vn_help)) or set()
vn_cmds = {c for grp in vn_cmds for c in grp.split(",")}
miss = []
for m in re.finditer(r"officecli\s+([a-z][a-z-]*)\b(?=[^\w\u00C0-\u1EF9]|$)", text):
    v=m.group(1)
    if v in oc_verbs or v in {"load_skill"}: continue
    # từ tiếng Việt ngay sau tên lệnh là văn xuôi, không phải subcommand
    if not text[m.start(1):m.end(1)+1].isascii() or text[m.end(1):m.end(1)+1] not in (" ", "\n", "\t"): continue
    miss.append(f"officecli {v}")
for m in re.finditer(r"vn-vb\.py\s+([a-z]+)", text):
    if vn_cmds and m.group(1) not in vn_cmds:
        miss.append(f"vn-vb.py {m.group(1)}")
for u in sorted(set(miss)):
    print("WARN không thấy trong help:", u)
print(f"{len(set(miss))} cảnh báo; officecli {len(oc_verbs)} verb, vn-vb {sorted(vn_cmds)}")
