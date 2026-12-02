#!/usr/bin/env python3
"""crypto/emitter_profile.py — desglose de celdas de layout por emisor HeLL.

Mide con LMAO (layout dump, sin instalador) cuantas celdas cuesta cada .hell y
cuenta, en el propio texto HeLL, de donde salen: llamadas (call), bucles
CLEAR/LOAD, flags, retornos en .DATA. Sirve para decidir que palanca del
emisor ataca de verdad el coste por gate antes de optimizar.

Uso: python3 crypto/emitter_profile.py file.hell [file2.hell ...]
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LMAO = ROOT / "third_party/lmao"
BUILD = HERE / ".build/lmao_layout"

sys.path.insert(0, str(HERE))
from machine_compile import patch_layout_extractor  # noqa: E402


def lmao_bin() -> Path:
    exe = BUILD / "bin/lmao"
    if exe.exists():
        return exe
    if BUILD.exists():
        shutil.rmtree(BUILD)  # solo nuestra cache de build
    src = BUILD / "src"
    shutil.copytree(LMAO / "src", src)
    (BUILD / "bin").mkdir()
    main = src / "main.c"
    main.write_text(patch_layout_extractor(main.read_text()))
    subprocess.run(["make", "-C", str(src)], check=True, capture_output=True)
    return exe


def layout_cells(hell: Path) -> dict:
    dump = BUILD / f"layout_{hell.stem}.txt"
    env = dict(os.environ, DUMP_LAYOUT=str(dump))
    p = subprocess.run([str(lmao_bin()), "-f", "-o", str(BUILD / "unused.mb"), str(hell)],
                       capture_output=True, text=True, env=env, cwd=ROOT, timeout=300)
    if p.returncode or not dump.exists():
        return {"lmao_rc": p.returncode, "lmao_err": p.stderr.strip()[-300:]}
    lines = dump.read_text().splitlines()[1:]
    addrs = [int(l.split()[0]) for l in lines]
    return {"layout_cells": len(addrs), "min_addr": min(addrs), "max_addr": max(addrs)}


def text_profile(hell: Path) -> dict:
    s = hell.read_text()
    code, _, rest = s.partition("\n.DATA\n")
    return {
        "calls": len(re.findall(r"^ MOVED \w+_(crazy|rot)$", s, re.M)),
        "calls_crazy": len(re.findall(r"^ MOVED \w+_crazy$", s, re.M)),
        "calls_rot": len(re.findall(r"^ MOVED \w+_rot$", s, re.M)),
        "clear_loops": len(re.findall(r"^CLEAR\d+:", s, re.M)),
        "load_loops": len(re.findall(r"^LOAD\d+:", s, re.M)),
        "constants": len(re.findall(r"^ ROT C[012] R_ROT$", s, re.M)),
        "flags": len(re.findall(r"^F\d+: Nop/MovD$", code, re.M)),
        "data_return_entries": len(re.findall(r"^ F\d+ RET\d+ R_F\d+$", rest, re.M)),
        "variables": len(re.findall(r"^\w+_crazy: U_CRAZY", rest, re.M)),
        "trace_ops": len(re.findall(r"^TRACE[\d_]+:", s, re.M)),
    }


def main():
    rows = {}
    for arg in sys.argv[1:]:
        h = Path(arg)
        r = text_profile(h)
        r.update(layout_cells(h))
        if "layout_cells" in r and r["trace_ops"]:
            r["cells_per_op"] = round(r["layout_cells"] / r["trace_ops"], 1)
            r["cells_per_call"] = round(r["layout_cells"] / max(r["calls"], 1), 2)
        rows[h.name] = r
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
