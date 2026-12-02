#!/usr/bin/env python3
"""crypto/acc_search.py — sintesis de gadgets crazy "por acumulador".

Modelo de coste del emisor HeLL (machine_hell / build_hell), medido en
llamadas (call = ~12 celdas de layout, emitter_profile.py):

  gate(a, b): escribe crazy(a, mem[b]) EN EL SLOT de b  -> b se destruye.
    1 llamada por la gate
    +1 si a es una variable que no esta ya en el acumulador (load)
    +0 si a es constante (ROT C0/C1/C2, sin llamada)
  Si b sigue vivo despues, el emisor COPIA b antes (3-5 llamadas extra).

Por eso aqui los valores vivos (inputs protegidos: input, ks, g, p ...) solo
pueden entrar como operando a; el operando b es siempre una cadena propia que
arranca en un input consumible o en una constante (copy de constante: 2
llamadas). Los temporales laterales (cadenas previas) se pueden usar como a
cuantas veces se quiera (load no destruye).

Dijkstra exacto sobre vectores de tablas de verdad por trit (las gates son
tritwise), con 2 pasadas para permitir temporales laterales.
"""
from __future__ import annotations

import heapq
import itertools
import json
import sys

TBL = ((1, 0, 0), (1, 0, 2), (2, 2, 1))  # crazy(x=a, y=b) trit = TBL[b][a]


def gate_vec(a, b):
    return tuple(TBL[bb][aa] for aa, bb in zip(a, b))


def _dijkstra(a_all, seeds, target=None, max_cost=14):
    dist, prog, pq = {}, {}, list(seeds)
    heapq.heapify(pq)
    while pq:
        c, v, p = heapq.heappop(pq)
        if v in dist or c > max_cost:
            continue
        dist[v], prog[v] = c, p
        if v == target:
            break
        nv = gate_vec(v, v)  # a = el propio valor ya en el acumulador
        if nv not in dist:
            heapq.heappush(pq, (c + 1, nv, f"g(A,{p})"))
        for n, av, ac in a_all:
            nv = gate_vec(av, v)
            if nv not in dist:
                heapq.heappush(pq, (c + 1 + ac, nv, f"g({n},{p})"))
    return dist, prog


def search(inputs, consumable, target, max_cost=24, side_rounds=2, side_cap=10):
    """inputs: name->vector (vivos, solo como a). consumable: name->vector
    (arranca la cadena b; se destruye una sola vez). Devuelve (coste, programa)."""
    K = len(target)
    consts = {f"C{c}": tuple([c] * K) for c in range(3)}
    a_ops = [(n, v, 0) for n, v in consts.items()] + [(n, v, 1) for n, v in inputs.items()]
    const_seeds = [(2, v, f"copy({n})") for n, v in consts.items()]
    side = {}
    for _ in range(side_rounds):  # laterales: cadenas que NO tocan consumibles
        a_all = a_ops + [(f"T[{p}]", v, 1 + c) for v, (c, p) in side.items()]
        d, pr = _dijkstra(a_all, const_seeds, max_cost=side_cap)
        for v, c in d.items():
            if v not in side or c < side[v][0]:
                side[v] = (c, pr[v])
    a_all = a_ops + [(f"T[{p}]", v, 1 + c) for v, (c, p) in side.items()]
    seeds = [(0, v, n) for n, v in consumable.items()] + const_seeds
    d, pr = _dijkstra(a_all, seeds, target, max_cost)
    return (d[target], pr[target]) if target in d else None


def truth(fn, names, domain):
    combos = list(itertools.product(*[domain[n] for n in names]))
    vecs = {n: tuple(cb[i] for cb in combos) for i, n in enumerate(names)}
    return vecs, tuple(fn(*cb) for cb in combos)


def build_programs():
    """Programas por acumulador para los gadgets del kit (verificados aparte, end-to-end)."""
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
    import machine_hell as MH  # noqa: PLC0415
    combos = list(itertools.product(range(3), repeat=2))
    xs = tuple(a for a, _ in combos)
    ys = tuple(b for _, b in combos)
    out = {}
    # DS/B/Q (resta, descifrado): la busqueda no termina con side_cap>=12 en 10 min
    # (medido 2026-12-02); quedan pendientes y el descifrado sigue con el kit original.
    for n in ("D", "G", "P"):
        tt = tuple(MH._FNS[n](a * MH.ONE, b * MH.ONE) % 3 for a, b in combos)
        r = search({"x": xs, "y": ys}, {}, tt, max_cost=24, side_cap=12)
        if r is None:  # DS/B/Q: no cabe en este presupuesto de busqueda (medido); el kit original sigue
            out[n] = {"truth": tt, "cost_calls": None, "program": None,
                      "status": "NOT_FOUND max_cost=24 side_cap=12"}
            continue
        out[n] = {"truth": tt, "cost_calls": r[0], "program": r[1]}
    vecs, tgt = truth(lambda t, g, p: g | (t & p), ["t", "g", "p"], {k: (0, 1) for k in "tgp"})
    r = search({"g": vecs["g"], "p": vecs["p"]}, {"t": vecs["t"]}, tgt)
    out["ripple_step"] = {"truth": tgt, "cost_calls": r[0], "program": r[1],
                          "note": "t = lrot(c,1) consumible; T[...] depende solo de g,p: se comparte entre pasos"}
    return out


if __name__ == "__main__":
    progs = build_programs()
    path = __import__("pathlib").Path(__file__).resolve().parent / "acc_programs.json"
    path.write_text(json.dumps(progs, indent=1) + "\n")
    for k, v in progs.items():
        print(f"{k:12s} {v['cost_calls']:3d}  {v['program']}")
