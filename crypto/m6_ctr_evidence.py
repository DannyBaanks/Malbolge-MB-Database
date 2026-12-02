#!/usr/bin/env python3
"""crypto/m6_ctr_evidence.py — regenera evidence/m6_ctr_keystream.json.

1. Emite las maquinas M6 --acc con keystream por contador (ks_counter.py),
   cipher y decipher; la autoverificacion simbolica cubre 24 estados (x, c)
   x 257 entradas, incluidos los de desborde.
2. Mide celdas de layout (LMAO) y llamadas.
3. EJECUTA desde el layout (layout_run): 8 bytes de borde en ambos modos,
   y una ida y vuelta maquina->maquina sobre N bytes aleatorios; mas el control
   de relleno/a0.
4. Mide el keystream del modelo: periodo del estado y chi^2 (byte, dif. 1 y 2).

Uso: python3 crypto/m6_ctr_evidence.py [--bytes 1024]   (~3-6 min)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ks_counter as KC  # noqa: E402
from emitter_profile import BUILD, layout_cells, text_profile  # noqa: E402
from layout_run import layout_of, run  # noqa: E402
from machine_loop import build_loop_machine  # noqa: E402

SEED_X, SEED_C = 42, 15


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bytes", type=int, default=1024)
    args = ap.parse_args()
    out_dir = BUILD / "evidence_ctr"
    out_dir.mkdir(parents=True, exist_ok=True)
    machines, layouts = {}, {}
    edge = bytes([0, 1, 0x41, 0x7F, 0x80, 0xFE, 0xFF, 0x10])
    for mode in ("cipher", "decipher"):
        hell = out_dir / f"m6acc_ctr_{mode}.hell"
        hell.unlink(missing_ok=True)
        meta = build_loop_machine(mode, SEED_X, SEED_C, hell, verbose=False, acc=True, ks="ctr")
        row = {"ir_ops": meta["ops"]}
        row.update({k: v for k, v in text_profile(hell).items() if k in ("trace_ops", "calls", "flags")})
        row.update(layout_cells(hell))
        row["hell_sha256"] = hashlib.sha256(hell.read_bytes()).hexdigest()
        entry, cells = layout_of(hell)
        layouts[mode] = (entry, cells)
        out, steps, st = run(entry, cells, edge)
        exp = KC.model(edge, mode, SEED_X, SEED_C)
        row["exec_edge"] = {"input_bytes": len(edge), "status": st, "steps": steps, "match": out == exp}
        machines[mode] = row
        print(mode, json.dumps(row["exec_edge"]), row.get("layout_cells"), flush=True)

    data = bytes(random.Random(7).randrange(256) for _ in range(args.bytes))
    t = time.time()
    ct, s1, st1 = run(*layouts["cipher"], data, max_steps=10**10)
    t1 = time.time() - t
    t = time.time()
    pt, s2, st2 = run(*layouts["decipher"], ct, max_steps=10**10)
    t2 = time.time() - t
    ct2, _, st3 = run(*layouts["cipher"], data[:64], a0=1234, fill_seed=(98, 40))
    roundtrip = {
        "bytes": len(data), "data_sha256": hashlib.sha256(data).hexdigest(),
        "cipher": {"status": st1, "steps": s1, "steps_per_byte": round(s1 / len(data)),
                   "match_model": ct == KC.model(data, "cipher", SEED_X, SEED_C), "wall_s": round(t1, 1)},
        "decipher": {"status": st2, "steps": s2, "steps_per_byte": round(s2 / len(data)), "wall_s": round(t2, 1)},
        "roundtrip_equal": pt == data,
        "fill_and_a0_invariant_64B": ct2 == ct[:64] and st3 == "HALT",
    }
    print(json.dumps(roundtrip), flush=True)
    ks_stats = KC.stats(SEED_X, SEED_C)
    print(json.dumps(ks_stats), flush=True)

    ok = all(m["exec_edge"]["match"] for m in machines.values()) and roundtrip["roundtrip_equal"] \
        and roundtrip["cipher"]["match_model"] and roundtrip["fill_and_a0_invariant_64B"]
    ev = {
        "claim_status": "DEMONSTRATED" if ok else "FAILED",
        "milestone": "M6 keystream por contador: periodo largo en la VM + descifrado correcto",
        "date": "2026-12-02",
        "design": {
            "state": "x (celda ks), c (celda c)",
            "per_byte": "k = crazy(x, MASK); out = in + k (cipher) | in + DEC - k (decipher); "
                        "x = add(left(x, 3), c); c = add(c, 1)",
            "MASK": KC.MASK, "DEC": KC.DEC, "k_max": KC.KMAX,
            "seeds": {"x": SEED_X, "c": SEED_C},
        },
        "why": "La cadena anterior (ks = crazy(c, ks); c = crazy(ONE, c)) cae a periodo 1-2. Toda "
               "composicion de las biyecciones de una palabra (rot, crazy(59048,x), crazy(x,29524)) "
               "tiene ciclo <= 30; hace falta acarreo. kit_add es exacto sin desborde y suma mod 59048 "
               "al desbordar, asi que el contador recorre 1..59048.",
        "machines": machines,
        "roundtrip_machine_to_machine": roundtrip,
        "keystream_model": ks_stats,
        "keystream_note": "chi2 con gl=255: ~255 es lo esperado para una fuente uniforme. El byte es "
                          "uniforme; las diferencias a 1-2 pasos conservan sesgo (correlacion serial), "
                          "medido y no corregido. No es un cifrado con garantias criptograficas.",
        "compare_chain_acc": "evidence/m6_acc_emitter.json (cadena anterior: cipher 2960 celdas 256/256; "
                             "decipher 6082 celdas, solo el primer byte correcto)",
        "method": "layout_run.py: layout LMAO cargado en memoria, estado post-instalador. No es una "
                  "imagen Classic instalable: el layout excede el presupuesto del instalador.",
    }
    path = HERE / "evidence/m6_ctr_keystream.json"
    path.write_text(json.dumps(ev, indent=1, ensure_ascii=False) + "\n")
    print("escrito", path, ev["claim_status"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
