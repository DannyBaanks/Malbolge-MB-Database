#!/usr/bin/env python3
"""crypto/acc_emitter.py — Emitter con gadgets "por acumulador" (acc_programs.json).

Mismo IR que machine_hell.Emitter (('gate', dst, a, b) / ('rotate', ...)), asi
que el emisor HeLL y la autoverificacion simbolica no cambian. Solo cambia la
forma de los gadgets: los valores vivos (input, ks, G, P, el selector del
ripple) entran siempre como operando a, y el operando b es una cadena propia,
por lo que el emisor no tiene que copiar ningun operando vivo.

Gramatica de programa (acc_search.py):
  prog := g(A_OP,prog) | copy(Cn) | NAME
  A_OP := A | Cn | NAME | T[prog]
  A      = el propio valor de la cadena ya en el acumulador -> gate(v, v)
  T[...] = cadena lateral (vive en su slot, se calcula una vez por enlace)
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from machine_hell import Emitter  # noqa: E402

PROGRAMS = json.loads((pathlib.Path(__file__).resolve().parent / "acc_programs.json").read_text())


def _split_args(s):
    depth = 0
    for i, ch in enumerate(s):
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        elif ch == "," and depth == 0:
            return s[:i], s[i + 1:]
    raise ValueError(s)


class AccEmitter(Emitter):
    def __init__(self):
        super().__init__()
        self._side = {}

    def _prog(self, p, env):
        if p.startswith("g(") and p.endswith(")"):
            a, b = _split_args(p[2:-1])
            bv = self._prog(b, env)
            av = bv if a == "A" else self._aop(a, env)
            return self.gate(av, bv)
        if p.startswith("copy(C"):
            return int(p[6])
        return env[p]

    def _aop(self, a, env):
        if a in ("C0", "C1", "C2"):
            return int(a[1])
        if a.startswith("T[") and a.endswith("]"):
            key = (a, tuple(sorted(env.items())))
            if key not in self._side:
                self._side[key] = self._prog(a[2:-1], env)
            return self._side[key]
        return env[a]

    def _gadget(self, name, x, y):
        prog = PROGRAMS[name]["program"]
        if prog is None:
            return getattr(super(), name)(x, y)
        return self._prog(prog, {"x": x, "y": y})

    def D(self, x, y):
        return self._gadget("D", x, y)

    def G(self, x, y):
        return self._gadget("G", x, y)

    def P(self, x, y):
        return self._gadget("P", x, y)

    def ripple(self, g, p, steps=9):
        prog = PROGRAMS["ripple_step"]["program"]
        c = g
        for _ in range(steps):
            c = self._prog(prog, {"t": self.lrot(c, 1), "g": g, "p": p})
        return self.lrot(c, 1)
