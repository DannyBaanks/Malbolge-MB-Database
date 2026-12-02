#!/usr/bin/env python3
"""crypto/ks_counter.py — keystream por contador para la maquina LOOP (M6).

Sustituye la cadena `ks = crazy(c, ks); c = crazy(ONE, c)`, que cae a periodo
1-2 en ~3 pasos. Cota medida (2026-12-02): toda composicion de las tres
biyecciones de una palabra (rot, crazy(59048, x), crazy(x, 29524)) tiene
ciclo <= 30, y las no biyectivas colapsan; sin acarreo no hay periodo largo.

Estado: dos palabras (x, c). Por vuelta:

    k  = crazy(x, MASK)        ; MASK = trit 1 en 0..8, trit 0 en 9
    out = (input + k) % 256    ; cipher   (k <= 39365: add sin desborde)
    out = (input + DEC - k)    ; decipher (DEC = 39424 = 154*256 >= k)
    x' = add(left(x, 3), c)    ; acumulador ARX alimentado por el contador
    c' = add(c, 1)

`add` es el sumador del kit (kit_add): exacto sin desborde y mod 59048
(acarreo circular) al desbordar; el modelo usa el mismo kit_add, asi que el
modelo es la semantica del IR (lo comprueba la autoverificacion simbolica de
machine_loop sobre estados muestreados, incluidos los de desborde).

MASK: en las posiciones con trit 1 crazy(x, 1) es la permutacion 0<->1
(biyectiva); en la posicion 9 crazy(x, 0) lleva el trit a {0,1}, de modo que
k <= 39365 y la suma/resta con el byte nunca desborda.

Uso: python3 crypto/ks_counter.py   (imprime estadisticas del keystream)
"""
from __future__ import annotations

import pathlib
import sys
from collections import Counter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from machine_hell import crazy, kit_add, left  # noqa: E402

MASK = sum(3 ** i for i in range(9))   # 9841
DEC = 154 * 256                        # 39424
STEP = 1
ROT = 3
KMAX = 39365


def ks_word(x):
    return crazy(x, MASK)


def step(x, c):
    return kit_add(left(x, ROT), c), kit_add(c, STEP)


def keystream(x0, c0, n):
    x, c, out = x0, c0, []
    for _ in range(n):
        out.append(ks_word(x))
        x, c = step(x, c)
    return out


def model(data, mode, x0, c0):
    ks = keystream(x0, c0, len(data))
    if mode == "cipher":
        return bytes((b + k) % 256 for b, k in zip(data, ks))
    return bytes((b - k) % 256 for b, k in zip(data, ks))


def _chi(xs, k=256):
    e = len(xs) / k
    h = Counter(xs)
    return sum((h.get(i, 0) - e) ** 2 / e for i in range(k))


def stats(x0, c0, max_cycles=12):
    """Periodo del estado (multiplo de 59048, el ciclo del contador) y
    chi^2 (gl=255, esperado ~255) del byte, y de las diferencias a 1 y 2."""
    x, c = x0, c0
    for _ in range(59048):          # calentamiento: el contador entra en su ciclo 1..59048
        x, c = step(x, c)
    seen, j, period = {}, 0, None
    bs = []
    while j < max_cycles:
        if x in seen:
            period = (j - seen[x]) * 59048
            break
        seen[x] = j
        for _ in range(59048):
            if j == 0:
                bs.append(ks_word(x) % 256)
            x, c = step(x, c)
        j += 1
    d1 = [(bs[i] - bs[i + 1]) % 256 for i in range(len(bs) - 1)]
    d2 = [(bs[i] - bs[i + 2]) % 256 for i in range(len(bs) - 2)]
    return {"x0": x0, "c0": c0, "period": period, "period_lower_bound": None if period else max_cycles * 59048,
            "chi2_byte": round(_chi(bs)), "chi2_diff1": round(_chi(d1)), "chi2_diff2": round(_chi(d2)),
            "max_k": max(ks_word(w) for w in range(59049))}


if __name__ == "__main__":
    import json
    print(json.dumps(stats(42, 15), indent=1))
