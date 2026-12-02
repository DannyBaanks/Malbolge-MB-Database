#!/usr/bin/env python3
"""crypto/layout_run.py — ejecuta un .hell sin instalador: carga el layout de
LMAO directamente en memoria y arranca en el estado que deja el instalador
BolgeForge (resynthesize.py: d == ENTRY, luego JMP => c = mem[ENTRY]).

Sirve para probar la semantica de maquinas cuyo layout aun no cabe en el
presupuesto del instalador. NO es una imagen Classic: mide la maquina, no la
instalacion. Celdas fuera del layout = relleno crazy estandar (no deberian
leerse; --fill-check ejecuta con dos rellenos distintos y exige igualdad).

Uso: python3 crypto/layout_run.py file.hell --hex 00ff41 [--a0 N] [--fill-check]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emitter_profile import BUILD, lmao_bin  # noqa: E402
from machine_hell import crazy  # noqa: E402

XLAT1 = ("+b(29e*j1VMEKLyC})8&m#~W>qxdRp0wkrUo[D7,XTcA\"lI"
         ".v%{gJh4G\\-=O@5`_3i<?Z';FNQuY]szf$!BS/|t:Pn6^Ha")
XLAT2 = ("5z]&gqtyfr$(we4{WP)H-Zn,[%\\3dL+Q;>U!pJS72FhOA1C"
         "B6v^=I_0/8|jsb9m<.TVac`uY*MK'X~xDl}REokN:#?G\"i@")


def layout_of(hell: Path):
    dump = BUILD / f"run_{hell.stem}.txt"
    env = dict(os.environ, DUMP_LAYOUT=str(dump))
    subprocess.run([str(lmao_bin()), "-f", "-o", str(BUILD / "unused.mb"), str(hell)],
                   check=True, capture_output=True, env=env, timeout=300)
    lines = dump.read_text().splitlines()
    entry = int(lines[0].split()[1])
    return entry, {int(a): int(v) for a, v in (l.split() for l in lines[1:])}


def run(entry, cells, data: bytes, a0=0, fill_seed=(33, 34), max_steps=200_000_000):
    mem = [0] * 59049
    mem[0], mem[1] = fill_seed
    for i in range(2, 59049):
        mem[i] = crazy(mem[i - 1], mem[i - 2])
    for addr, v in cells.items():
        mem[addr] = v
    a, d = a0, entry
    c = mem[d]  # JMP del instalador
    # tras el JMP: cifrado de la celda destino e incremento (semantica Classic)
    if 33 <= mem[c] <= 126:
        mem[c] = ord(XLAT2[mem[c] - 33])
    c = (c + 1) % 59049
    d = (d + 1) % 59049
    inp = list(data)
    out = bytearray()
    x1, x2 = XLAT1, XLAT2
    for steps in range(max_steps):
        m = mem[c]
        if not 33 <= m <= 126:
            return out, steps, f"NONPRINTABLE@{c}"
        ins = x1[(m - 33 + c) % 94]
        if ins == "j":
            d = mem[d]
        elif ins == "i":
            c = mem[d]
        elif ins == "*":
            v = mem[d]
            a = mem[d] = v // 3 + v % 3 * 19683
        elif ins == "p":
            a = mem[d] = crazy(a, mem[d])
        elif ins == "<":
            out.append(a % 256)
        elif ins == "/":
            a = inp.pop(0) if inp else 59048
        elif ins == "v":
            return out, steps, "HALT"
        if 33 <= mem[c] <= 126:
            mem[c] = ord(x2[mem[c] - 33])
        c = 0 if c == 59048 else c + 1
        d = 0 if d == 59048 else d + 1
    return out, max_steps, "STEP_LIMIT"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("hell", type=Path)
    ap.add_argument("--hex", default="")
    ap.add_argument("--a0", type=int, default=0)
    ap.add_argument("--fill-check", action="store_true")
    args = ap.parse_args()
    entry, cells = layout_of(args.hell)
    data = bytes.fromhex(args.hex)
    out, steps, st = run(entry, cells, data, args.a0)
    res = {"entry": entry, "cells": len(cells), "status": st, "steps": steps, "out_hex": out.hex()}
    if args.fill_check:
        out2, _, st2 = run(entry, cells, data, args.a0 + 7, fill_seed=(98, 40))
        res["fill_check_equal"] = (out2 == out and st2 == st)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
