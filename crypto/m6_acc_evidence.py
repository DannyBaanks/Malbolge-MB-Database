#!/usr/bin/env python3
"""crypto/m6_acc_evidence.py — regenera evidence/m6_acc_emitter.json.

1. Emite las maquinas M6 (cipher/decipher) con el emisor original y con --acc.
2. Mide celdas de layout (LMAO) y llamadas (emitter_profile).
3. EJECUTA cada maquina desde su layout (layout_run: estado post-instalador)
   y compara contra el modelo de la cadena que la maquina implementa de verdad
   (ks = crazy(c, ks); c = crazy(ONE, c)).
4. Mide el periodo estacionario de las cadenas de keystream candidatas.

Uso: python3 crypto/m6_acc_evidence.py   (escribe en crypto/.build y evidence/)
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emitter_profile import BUILD, layout_cells, text_profile  # noqa: E402
from layout_run import layout_of, run  # noqa: E402
from machine_hell import ONE, crazy, rot  # noqa: E402
from machine_loop import build_loop_machine  # noqa: E402

SEED_KS, SEED_C = 42, 15


def model(data, mode):
    ks, c, out = SEED_KS, SEED_C, bytearray()
    for x in data:
        out.append((x + ks) % 256 if mode == "cipher" else (x - ks) % 256)
        ks, c = crazy(c, ks), crazy(ONE, c)
    return bytes(out)


def chain_stats():
    chains = {
        "maquina: ks=crazy(c,ks); c=crazy(ONE,c)": lambda k, c: (crazy(c, k), crazy(ONE, c)),
        "host (evidencia previa): ks=crazy(ks,rot(c)); c=rot(c)": lambda k, c: (crazy(k, rot(c)), rot(c)),
        "nativa alternativa: ks=crazy(c,ks); c=rot(c)": lambda k, c: (crazy(c, k), rot(c)),
    }
    rng = random.Random(1)
    seeds = [(SEED_KS, SEED_C)] + [(rng.randrange(59049), rng.randrange(59049)) for _ in range(20)]
    out = {}
    for name, f in chains.items():
        steady = []
        for k, c in seeds:
            seq = []
            for _ in range(3000):
                seq.append(k)
                k, c = f(k, c)
            steady.append(len(set(seq[1000:])))
        out[name] = {"seeds": len(seeds), "steady_distinct_min": min(steady), "steady_distinct_max": max(steady)}
    return out


def main():
    prof = BUILD / "evidence"
    prof.mkdir(parents=True, exist_ok=True)
    machines = {}
    small = bytes([0, 1, 0x41, 0x7F, 0x80, 0xFE, 0xFF, 0x10])
    for acc in (False, True):
        for mode in ("cipher", "decipher"):
            name = f"m6{'acc' if acc else ''}_{mode}"
            hell = prof / f"{name}.hell"
            hell.unlink(missing_ok=True)
            build_loop_machine(mode, SEED_KS, SEED_C, hell, verbose=False, acc=acc)
            row = {k: v for k, v in text_profile(hell).items() if k in ("trace_ops", "calls", "flags")}
            row.update(layout_cells(hell))
            row["hell_sha256"] = hashlib.sha256(hell.read_bytes()).hexdigest()
            entry, cells = layout_of(hell)
            data = bytes(range(256)) if (acc and mode == "cipher") else small
            out, steps, st = run(entry, cells, data)
            exp = model(data, mode)
            row["exec"] = {"input_bytes": len(data), "status": st, "steps": steps,
                           "match": out == exp,
                           "mismatches": sum(1 for a, b in zip(out, exp) if a != b) + abs(len(out) - len(exp))}
            if acc and mode == "cipher":
                out2, _, st2 = run(entry, cells, data, a0=1234, fill_seed=(98, 40))
                row["exec"]["fill_and_a0_invariant"] = (out2 == out and st2 == st)
            machines[name] = row
            print(name, json.dumps(row["exec"]), row.get("layout_cells"))
    ev = {
        "claim_status": "DEMONSTRATED (cipher) / FAILED (decipher, spec)",
        "milestone": "M6 emisor por acumulador + primera ejecucion real de la maquina LOOP",
        "date": "2026-12-02",
        "machines": machines,
        "fixes": [
            "boolean_operands trataba toda constante a como booleana: TWO no lo es y la copia f1(b) "
            "corrompia gate(2, b_vivo). La M6 original nunca habia ejecutado (solo verificacion simbolica).",
            "LOOP_HEAD se alcanzaba por MOVED sin R_MOVED: la vuelta del bucle rompia la celda MOVED.",
        ],
        "decipher_spec_issue": "sub256 = x + 256 - ks sobre palabras de 10 trits: con ks >= 257 se "
                               "envuelve mod 59049 (no multiplo de 256). La autoverificacion solo probaba ks=semilla.",
        "keystream_chains": chain_stats(),
        "keystream_note": "La evidencia previa (machine_loop_circuits.json, distinct_in_16=16) midio la "
                          "cadena de host, no la que emite la maquina (T24: operandos cruzados). Toda cadena "
                          "crazy/rot de dos palabras tiene periodo estacionario corto.",
        "method": "layout_run.py: layout LMAO cargado en memoria, estado post-instalador (d=ENTRY, JMP). "
                  "No es una imagen Classic instalable: el layout aun excede el presupuesto del instalador.",
    }
    path = HERE / "evidence/m6_acc_emitter.json"
    path.write_text(json.dumps(ev, indent=1, ensure_ascii=False) + "\n")
    print("escrito", path)


if __name__ == "__main__":
    main()
