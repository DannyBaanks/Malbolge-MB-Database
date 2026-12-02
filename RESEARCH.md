# Investigación — índice de resultados

> **English summary.** Malbolge-MB-Database is a research project on computation
> over a hostile ternary machine: Malbolge Classic has 10-trit words, a
> non-linear tritwise operator (`crazy`), self-encrypting code and no native
> arithmetic. The question running through the repo is how far reliable
> abstractions (exact stores, loops, calls and returns, adders, a counter-mode
> keystream) can be built on that substrate, and where they stop. Every row
> below links to a pre-registered gate file and/or a `VERDICT.md` with raw
> output and SHA-256 hashes. Refuted and blocked hypotheses are kept on purpose
> and listed in their own section.

Este documento es un mapa, no una fuente nueva: cada fila resume un veredicto que
ya existe en el repo y enlaza a él. Si una fila y su `VERDICT.md` no coinciden,
manda el `VERDICT.md`. Vocabulario de estados en
[`docs/EVIDENCE_MODEL.md`](docs/EVIDENCE_MODEL.md).

**Cómo se valida un resultado aquí:** puertas escritas antes de medir
(`GATES.md`), ejecución en la máquina real (cargador estricto de Olmstead 1998 y
runners independientes en Python, C y Zig), control negativo que debe fallar y
evidencia cruda con hashes. Un resultado que solo se sostiene en un motor, o sin
control, queda como `CONDITIONAL_PASS` o `NOT_DEMONSTRATED`.

---

## 1. Álgebra ternaria: qué palabras se pueden construir

| Hipótesis | Resultado | Evidencia |
|---|---|---|
| Las palabras `29524` (diez trits 1) y `59048` (diez trits 2) se pueden fabricar desde constantes imprimibles y las operaciones reales, sin introducirlas a escondidas | **PASS.** Lema exhaustivo por trit: un trit 2 nunca aparece donde ningún operando tenía un 2. La dependencia circular existe, pero se puede satisfacer: el acumulador `a` aporta trits 2 y `ROT` los recoloca. `54 = 2000₃` cubre las 10 posiciones | [`torus_reach_v1`](vm_malbolge/evidence/torus_reach_v1/VERDICT.md) |
| Una imagen Classic autónoma (sin stdin) fabrica `29524` y `59048` en runtime | **PASS** | [`epoch_mask_native_v1`](vm_malbolge/evidence/epoch_mask_native_v1/VERDICT.md) |
| Las celdas JMP no necesitan restaurador; el resto de instrucciones se rearma por su órbita de cifrado (fase), sin código extra | **PASS** (lemas comprobados contra el C original de Olmstead) | [`g5b_orbit_lemmas_v1`](vm_malbolge/evidence/g5b_orbit_lemmas_v1/VERDICT.md), [`g5b_o3_sites_v1`](vm_malbolge/evidence/g5b_o3_sites_v1/VERDICT.md) (Zig, exploratorio) |

## 2. Memoria: escritura exacta y rearme

| Hipótesis | Resultado | Evidencia |
|---|---|---|
| Escribir un byte desconocido en una celda y recuperarlo exacto | **CONDITIONAL_PASS** (0..255, un disparo, dos motores) | [`epoch_exact_store_v0`](vm_malbolge/evidence/epoch_exact_store_v0/VERDICT.md) |
| Una petición por stdin elige la celda de época, escribe el valor exacto y salta a ejecutarlo | **PASS** en las tres épocas, tres motores | [`epoch_algebra_v3`](vm_malbolge/evidence/epoch_algebra_v3/VERDICT.md) |
| Con la máscara `29524` fabricada en runtime, escribir **cualquier** palabra de 10 trits (antes solo 7776/59049) | **PASS** | [`epoch_resolver_word_v1`](vm_malbolge/evidence/epoch_resolver_word_v1/VERDICT.md), [`epoch_resolver_request_v1`](vm_malbolge/evidence/epoch_resolver_request_v1/VERDICT.md), [`epoch_resolver_epoch_select_v1`](vm_malbolge/evidence/epoch_resolver_epoch_select_v1/VERDICT.md) |
| Rearmar la máscara dentro de la misma ejecución (dos escrituras exactas) | **PASS** | [`epoch_rearm_primitive_v1`](vm_malbolge/evidence/epoch_rearm_primitive_v1/VERDICT.md), [`epoch_rearm_cost_v1`](vm_malbolge/evidence/epoch_rearm_cost_v1/VERDICT.md) |
| Almacén reutilizable: varias peticiones seguidas, escritura, lectura y vuelta | **CONDITIONAL_PASS** (0..255 y 255..0 completos) | [`epoch_reusable_store_v1`](vm_malbolge/evidence/epoch_reusable_store_v1/VERDICT.md) |
| Restaurar celdas con primitivas `ROT`/`MOVD`/`CRAZY` compartidas, 1, 2 y 3 invocaciones | **PASS** | [`shared_restore_one_v1`](vm_malbolge/evidence/shared_restore_one_v1/VERDICT.md), [`two`](vm_malbolge/evidence/shared_restore_two_v1/VERDICT.md), [`three`](vm_malbolge/evidence/shared_restore_three_v1/VERDICT.md) |

## 3. Control: bucles, selectores y E/S

| Hipótesis | Resultado | Evidencia |
|---|---|---|
| Bucle `IN → DLOAD → OUT` con tabla de saltos constante | **PASS** (10 000 vueltas) | [`epoch_dload_inout_v1`](vm_malbolge/evidence/epoch_dload_inout_v1/VERDICT.md), [`epoch_dload_reset_v1`](vm_malbolge/evidence/epoch_dload_reset_v1/VERDICT.md), [`epoch_dload_compose_v1`](vm_malbolge/evidence/epoch_dload_compose_v1/VERDICT.md) |
| Selector reutilizable de dos valores (`01→50`, `02→52`) que vuelve a su entrada | **CONDITIONAL_PASS** (nueve flujos, 128 peticiones aleatorias) | [`epoch_selector_reusable_v1`](vm_malbolge/evidence/epoch_selector_reusable_v1/VERDICT.md), [`epoch_selector_store_v1`](vm_malbolge/evidence/epoch_selector_store_v1/VERDICT.md) |
| Reloj de iteración y celdas de código compartidas por fase | **PASS** | [`g5_clock_audit_v1`](vm_malbolge/evidence/g5_clock_audit_v1/VERDICT.md), [`g5_iter_loop_v1`](vm_malbolge/evidence/g5_iter_loop_v1/VERDICT.md), [`g5_iter3_loop_v1`](vm_malbolge/evidence/g5_iter3_loop_v1/VERDICT.md), [`g5_phase_loop_20261112`](vm_malbolge/evidence/g5_phase_loop_20261112/VERDICT.md) |
| Incremento `(byte+1) mod 256` en streaming, con acarreo y HALT propio en EOF | **PASS** (10 000 bytes en una ejecución, sin tabla de 256 entradas) | [`increment_circuit_loop_v1`](vm_malbolge/evidence/increment_circuit_loop_v1/VERDICT.md), [`increment_rearm_invariant_v1`](vm_malbolge/evidence/increment_rearm_invariant_v1/VERDICT.md) |
| Movimiento de cinta Brainfuck (`>` `<`) sobre memoria desacoplada | **PASS** | [`tape_circuit_loop_v1`](vm_malbolge/evidence/tape_circuit_loop_v1/VERDICT.md) |
| Relocalización del bucle de eco bajo el cargador estricto | **PASS parcial**: el eco es exacto, pero la variante relocalizada no detecta EOF | [`unieco_strict_relocation_v1`](vm_malbolge/evidence/unieco_strict_relocation_v1/VERDICT.md) |

## 4. Llamadas y retornos reales (línea G5b)

Cada paso parte del anterior. Todas las imágenes son Classic estrictas (39 932 bytes) y se ejecutan en Olmstead nativo, un trazador local y REA.

| Paso | Qué se añade | Evidencia |
|---|---|---|
| P1–P5c | Una variable con varios llamadores y retorno por bandera. Barrido exhaustivo de órdenes: 24/24 con cuatro llamadores, 120/120 con cinco | [`v1`](vm_malbolge/evidence/g5b_flag_return_v1/VERDICT.md) · [`v4`](vm_malbolge/evidence/g5b_flag_return_v4/VERDICT.md) · [`v5b`](vm_malbolge/evidence/g5b_flag_return_v5b_rea_window/VERDICT.md) · [`v5c`](vm_malbolge/evidence/g5b_flag_return_v5c_perm_sweep/VERDICT.md) |
| P6–P7 | Un único sitio `crazy` compartido, retornos repetidos, dos variables | [`v6`](vm_malbolge/evidence/g5b_flag_return_v6_reusable_crazy/VERDICT.md) · [`v7`](vm_malbolge/evidence/g5b_flag_return_v7_two_variables/VERDICT.md) |
| P8–P10 | Llamadas anidadas, continuaciones interiores y reentrada de la misma rutina | [`v8`](vm_malbolge/evidence/g5b_flag_return_v8_nested_calls/VERDICT.md) · [`v9`](vm_malbolge/evidence/g5b_flag_return_v9_inner_continuations/VERDICT.md) · [`v10`](vm_malbolge/evidence/g5b_flag_return_v10_reentrant/VERDICT.md) |
| P11–P13 | Pila de tokens, retornos gobernados por la pila y dirección de retorno **numérica** completa en un slot | [`v11`](vm_malbolge/evidence/g5b_flag_return_v11_token_stack/VERDICT.md) · [`v12`](vm_malbolge/evidence/g5b_flag_return_v12_stack_returns/VERDICT.md) · [`v13`](vm_malbolge/evidence/g5b_flag_return_v13_numeric_slot/VERDICT.md) |
| P14 | `def saludar(): print("Hola"); saludar()` con llamada y retorno reales | [`v14`](vm_malbolge/evidence/g5b_flag_return_v14_saludar/VERDICT.md) |

## 5. Compilador Python → Malbolge Classic

| Hipótesis | Resultado | Evidencia |
|---|---|---|
| Un subconjunto de Python (funciones literales, llamadas anidadas) compila a imágenes Classic autónomas cuya salida es idéntica byte a byte a CPython | **DEMONSTRATED** para el corpus: ocho fixtures, 12 pares CALL/RET por corrida, builds deterministas | [`classic_compiler_v0`](python/evidence/classic_compiler_v0/VERDICT.md) |
| Saludo oficial `Hola Tontos :P Jajajaja` | **DEMONSTRATED** (6904 pasos, CALL 20048→20069, RET 20606→20050) | [`classic_hola_tontos_v1`](python/evidence/classic_hola_tontos_v1/VERDICT.md) |
| Cadena Python → Brainfuck → Malbolge → REA | Acotada y exploratoria | [`python_clasesbolge_rea_v1`](vm_malbolge/evidence/python_clasesbolge_rea_v1/VERDICT.md), [`unieco_bf_compile_v1`](vm_malbolge/evidence/unieco_bf_compile_v1/VERDICT.md) |

## 6. Aritmética y cifrado sobre trits (BOLGE-CRYPT)

Diseño y límites en [`crypto/SPEC.md`](crypto/SPEC.md); operación en [`crypto/GUIA.md`](crypto/GUIA.md).

| Hito | Resultado | Evidencia |
|---|---|---|
| M1: cadena de acarreo, oráculo host, dominio 3⁶ | **DEMONSTRATED**: 1 062 882 casos add/sub, 0 fallos | [`adder_host.json`](crypto/evidence/adder_host.json) |
| M2: sumador/restador solo con puertas `crazy`, Kogge-Stone en 3 pasos | **DEMONSTRATED**: 65 536 + 65 536 casos de 8 bits, 0 fallos; puertas mínimas de 6 a 13 `crazy` | [`adder_full.json`](crypto/evidence/adder_full.json), [`gadget_min.json`](crypto/evidence/gadget_min.json), [`adder_netlist.json`](crypto/evidence/adder_netlist.json) |
| v0 → v0.6: cifrar y descifrar dentro de una máquina Classic real | **DEMONSTRATED**. Por lotes de 9,27 M pasos/byte (v0) se baja a ~1,9 ms/byte (v0.6, span 16) | [`bolgecrypt_v0.json`](crypto/evidence/bolgecrypt_v0.json), [`v0_5`](crypto/evidence/bolgecrypt_v0_5.json), [`v0_6`](crypto/evidence/bolgecrypt_v0_6.json) |
| M6: emisor por acumulador | Cifrado **DEMONSTRATED** con 47 % menos celdas. El descifrado de la cadena anterior **FAILED** (7/8 bytes mal), se conserva | [`m6_acc_emitter.json`](crypto/evidence/m6_acc_emitter.json) |
| M6: keystream por contador (`--ks ctr`) | **DEMONSTRATED**: ida y vuelta máquina→máquina 1024/1024 bytes, 141 642 / 293 465 pasos por byte, invariante al relleno y a `a0` | [`m6_ctr_keystream.json`](crypto/evidence/m6_ctr_keystream.json), [SPEC §7c](crypto/SPEC.md) |

**Por qué hizo falta un contador.** Toda composición de las tres biyecciones de
una palabra (`rot`, `crazy(59048, x)`, `crazy(x, 29524)`) tiene un ciclo ≤ 30
(búsqueda exhaustiva hasta longitud 6), y las no biyectivas colapsan. Para un
periodo largo hace falta acarreo. `kit_add` suma mod 59 048 al desbordar, así
que `c = c + 1` recorre 1..59 048. El estado `(x, c)` tiene periodo medido
**590 480 = 10 × 59 048** con semillas `x=42, c=15`: el contador completa 10
vueltas antes de que el par `(x, c)` se repita.

**Límites declarados de M6:**
- **Correlación serial.** χ² del byte = 162 (gl = 255, uniforme), pero las diferencias a 1 y 2 pasos dan 1 550 y 801. Está medida y sin corregir. No es un cifrado con garantías criptográficas.
- **Sin imagen instalable** (`NOT_DEMONSTRATED`). M6 corre sobre el layout LMAO cargado en memoria (`layout_run.py`), no como imagen Classic instalable. El layout (7 322 / 10 306 celdas) excede el presupuesto del instalador (~1 000 celdas). Ver [`machine_loop_wall.json`](crypto/evidence/machine_loop_wall.json).

## 7. Resultados negativos y muros medidos

Se conservan a propósito: delimitan qué funciona.

| Hipótesis | Estado | Evidencia |
|---|---|---|
| Restaurar el resolvedor completo para atender una segunda petición | `BLOCKED(REGRESS)` en las 7 instancias: el restaurador necesita a su vez restauración | [`epoch_rearm_budget_v1`](vm_malbolge/evidence/epoch_rearm_budget_v1/VERDICT.md) |
| Rearmar in situ una celda de código ya ejecutada (barrera) | PASS parcial con la causa medida | [`epoch_rearm_barrier_v1`](vm_malbolge/evidence/epoch_rearm_barrier_v1/VERDICT.md) |
| Selector `A → B → A` en una ejecución (primer intento) | `NOT_DEMONSTRATED`. Tres variantes fallidas, primera divergencia localizada | [`epoch_selector_rearm_v0`](vm_malbolge/evidence/epoch_selector_rearm_v0/VERDICT.md), [`epoch_selector_divergence_v1`](vm_malbolge/evidence/epoch_selector_divergence_v1/VERDICT.md) |
| Divergencia del runner C en el resolvedor | Explicada: guarda de celdas no imprimibles del propio runner, no semántica de Malbolge | [`c_printable_guard_v1`](vm_malbolge/evidence/c_printable_guard_v1/VERDICT.md) |
| Rearme in situ del CLOCK | `NOT_DEMONSTRATED` (bloqueo estructural) | [`g5_loop_v1`](vm_malbolge/evidence/g5_loop_v1/VERDICT.md), [`g5_same_t_v1`](vm_malbolge/evidence/g5_same_t_v1/VERDICT.md), [`g5_rr_min_v1`](vm_malbolge/evidence/g5_rr_min_v1/redesign_20261112/VERDICT.md) |
| UNIECO completo (eco compacto + EOF bajo el cargador estricto) | `NOT_DEMONSTRATED`. Subobjetivos de preparación sí demostrados | [`unieco_v1`](vm_malbolge/evidence/unieco_v1/VERDICT.md), [`strict_bootstrap_phase_v1`](vm_malbolge/evidence/strict_bootstrap_phase_v1/VERDICT.md), [`inout_loader_eof_v1`](vm_malbolge/evidence/inout_loader_eof_v1/VERDICT.md) |
| Máquina LOOP de M6 como imagen Classic instalable | `MEASURED_WALL`. El instalador cuesta ~287k operaciones frente a ~51,5k de presupuesto. Barridos de semillas y parámetros planos (~53 ops/celda inherentes) | [`machine_loop_wall.json`](crypto/evidence/machine_loop_wall.json) |

## 8. Preguntas abiertas

- Eliminar la correlación serial del keystream de M6 sin perder el periodo.
- Bajar M6 al presupuesto del instalador (≈ 1 000 celdas) o romper el muro de ~53 ops/celda.
- Caracterizar qué combinaciones de operadores reversibles con acarreo dan periodos largos.
- EOF limpio en el bucle compacto relocalizado (UNIECO).

---

Estado general y cifras vivas: [`STATUS.md`](STATUS.md) · plan: [`ROADMAP.md`](ROADMAP.md) ·
cómo reproducir: [`REPRODUCING.md`](REPRODUCING.md).
