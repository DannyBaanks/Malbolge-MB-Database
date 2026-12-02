# BOLGE-CRYPT v0 — sistema de cifrado cuyo backend corre en Malbolge Classic

> Milestone `malbolge-mb-db/bolge-crypt-v0`. Trabajo en `crypto/`, rama
> `feat/bolge-crypt-v0`. MBIR v0 sigue congelado: codec/dispatcher/backends
> son consumidores, nunca al revés.

## 1. Objetivo y forma

Un sistema de cifrado donde **las operaciones criptográficas ocurren dentro de
la máquina Malbolge Classic**, ejecutadas por intérpretes independientes:

- El **frontend Python** solo orquesta: empaqueta entradas, invoca al runner,
  verifica round-trip. **No cifra ni descifra** (gate G06).
- El **backend** son imágenes `.mb` Malbolge Classic puras, generadas por
  compiladores de este repo (ruta HeLL/LMAO + circuito + instalador).
- Cifrador y descifrador son **privados** (decisión del operador: seguridad
  por obscuridad + clave; queda documentado como tal, no como criptografía
  auditada). La clave viaja separada del .mb (nunca incrustada en el
  programa): el generador la consume, el .mb resultante es el artefacto.

## 2. Estado auditado (hechos medidos, no recuerdos)

| Pieza | Estado | Evidencia |
|---|---|---|
| Runner rápido | Zigbolge con stdin arreglado hoy: **~667M pasos/s** (100M pasos en 0.15 s), paridad bit-exact vs Engine: hello 4475 pasos, lifo 59752 pasos + salida `41` | PR DannyBaanks/Zigbolge#1 |
| Runner de referencia | Olmstead/Engine, ~31,3k pasos/s | `runners/malbolge-original` |
| Intérpretes cruzados | 15 runners registrados (`runners/*/manifest.json`) para G03 | repo |
| **Incremento de byte mod 256 con carry paralelo** | **YA DEMOSTRADO**: `increment_circuit_loop_v1` (517 casos, paridad oráculo Python/BF16/Olmstead, 10.000 bytes en una ejecución, HALT autónomo en EOF Olmstead). Imagen `run02/increment.mb`, reverificada hoy también con Zigbolge: `ABCD`→`BCDE` HALTED | `vm_malbolge/evidence/increment_circuit_loop_v1/` |
| Suma de dos operandos (a+b) | **NO demostrada**: kernels P0(ADD)/P1(SUB) y ALU operan sobre dominio chico; medido hoy: 1/10 pares de bytes correctos, hasta 4+4 falla | `vm_malbolge/P0_STATUS.md`, medición propia |
| Primitivas de circuito | `circuit.py`: `bool_and/or`, `add_bit(x,y)` (medio sumador), carry paralelo CRAZY+ROT | `vm_malbolge/tools/increment_bf/circuit.py` |
| Coste del incremento | ~78-80k pasos / 4 bytes (init + stream) | medición propia hoy |

## 3. Diseño del cifrador v0

Esquema simétrico autoinverso sobre bytes:

```
cifrado:   out_i = (data_i + ks_i) mod 256
descifrado: data_i = (out_i - ks_i) mod 256
```

- `ks` = keystream derivado de (clave, nonce). En v0 el keystream vive en la
  sección DATA por posición: el generador (privado, con la clave) especializa
  una imagen .mb concreta. Extensión siguiente: ks derivado en runtime.
- El cifrado de bytes se transporta en un **contenedor** estilo `.b2t`
  (magic, versión, nonce, longitud, CRC-32) cuya carga útil va codificada en
  ASCII 33..126 — por eso el artefacto distribuido es además un programa
  **sintácticamente válido** (gate G05) sin que el transporte toque la
  criptografía (G06 sigue intacto).
- HALT en EOF Olmstead (a=59048), como la máquina de incremento ya hace.

## 4. Plan de construcción (milestones verificables)

- **M1 — sumador de dos bytes** (`crypto/gen_adder.py` + host oracle):
  extender `increment(x)` a `add(x, y)` con carry chain sobre el ancho del
  byte; verificación exhaustiva 256×256 = 65.536 pares en host. Salida:
  `crypto/evidence/adder_host.json`.
- **M2 — emisión de imagen**: circuito → HeLL → LMAO → layout → instalador →
  check del loader estricto. Paridad Olmstead vs Zigbolge vs oráculo;
  `steps` por byte medidos. `crypto/evidence/adder_image.json`.
- **M3 — máquina cifradora** stream+ks(DATA)+HALT-EOF: round-trip contra
  oráculo Python, pasos/byte, tamaño de imagen (< 59.049 palabras).
- **M4 — máquina restadora** (descifrador, privada): misma estructura con SUB.
- **M5 — contenedor + CLI + probe de evidencia** con los gates G01..G08 de
  GPT explícitos (G01/G02 cifrado/descifrado en Classic; G03 intérpretes
  independientes; G04 vectores de referencia; G05 artefacto ASCII válido;
  G06 Python no cifra; G07 pasos/byte reproducibles; G08 seguridad = clave,
  aquí por obscuridad documentada) + job CI.

## 5. Límites honestos (por escrito, no por omisión)

- Seguridad por obscuridad + clave: no sustituye criptografía auditada; un
  reversing del .mb revela el keystream. Elegido por el operador con ese
  conocimiento.
- Rendimiento estimado v0: ~20k pasos/byte → ~30 KB/s con Zigbolge. Mensajes
  pequeños (credenciales, tokens, instrucciones), no streaming masivo.
- Tope duro de Classic: imagen < 59.049 palabras; el ks incrustado acota el
  número de posiciones cifrables por .mb (streams largos ⇒ ks derivado en
  runtime, milestone posterior).
- Los `steps` entre Olmstead y Zigbolge pueden diferir en una constante de
  arranque (medido hoy: 80.745 vs 77.999 en la misma imagen de incremento);
  la paridad funcional byte a byte es la que se exige.

## 6. Arquitectura v0 DESPLEGADA (con evidencia)

El plan original (imagen especializada por mensaje, keystream en .DATA por
posicion, netlist completo de suma/resta) quedo **bloqueado por un muro medido**:

| Ruta | Resultado medido |
|---|---|
| Emision straight-line N=1 (machine_hell.py, netlist verificado) | 5.397 celdas de layout (140 ops) |
| Instalador BolgeForge (seed 14 y barrido 0..2024) | ~287k ops vs presupuesto ~51,5k (53 ops/celda, plano en semillas) |
| Capacidad implícita del instalador | ~1.050 celdas de programa |
| LMAO nativo sobre el mismo .hell | "Memory usage conflict while generating initialization code" |

Con ese presupuesto no cabe un sumador completo (~53 gates minimos, closure
completo demostrado: 19.683/19.683 tablas alcanzables por crazy; gadgets
minimales D=9, G=6, P=11, DS=13, B=6, Q=12; ripple Kogge-Stone de 3 pasos
verificado exhaustivo 65.536 casos add + sub256, 0 fallos).

**v0 desplegado (todo medido, evidencia en evidence/bolgecrypt_v0.json):**
la operacion criptograica de cada byte la ejecuta la maquina Classic
**verificada** `vm_malbolge/evidence/increment_circuit_loop_v1/run02/
increment.mb` (incremento mod 256 con acarreo paralelo; 517 casos de paridad
en su evidencia; reverificada hoy tambien contra Zigbolge). Sumar k a un
byte = aplicar la maquina k veces; restar k = aplicarla (256-k) veces. La
suma modular la hace Malbolge en cada paso (G01/G02/G06); Python solo
deriva el keystream (splitmix64 sobre SHA-256(clave||nonce), experimental
y documentado) y orquesta. Contenedor BLC1 con nonce por mensaje, CRC-32
del claro y payload base-94 ASCII 33..126 (G05, sintacticamente valido).

Coste medido: ~9,3M pasos por byte de mensaje (~144 pasadas de maquina por
byte, ~64,5k pasos por pasada incluyendo init); ~0,2 s/byte con Zigbolge
(667M pasos/s), ~30 s/byte con el Olmstead original (~31k pasos/s).
Mensajes pequenos (credenciales, tokens): un bloque de 64 B tarda ~13 s.

## 6b. v0.5 — orquestacion por lotes (desplegado, medido)

El cuello de v0 no era la VM: era el spawn de proceso por pasada. La maquina
incrementa TODO un stream por pasada, asi que en la pasada p viajan juntos
todos los bytes con k_i >= p: coste max(k) procesos en vez de sum(k).
La aritmetica sigue siendo 100% Malbolge (cada +1 lo hace la maquina).

Medido (Zigbolge, ~667M pasos/s):

| Pasos de la maquina | valor |
|---|---|
| init por ejecucion | ~59k pasos |
| por byte de stream | ~5,5k pasos |
| pasadas por mensaje | max(k) ~ 255 (independiente de N) |

| Mensaje | wall | ms/byte |
|---|---|---|
| 64 B | 0,5 s | 8,6 |
| 256 B | 1,0 s | 4,0 |
| 1024 B | 2,8 s | 2,7 |
| 4096 B | 9,7 s | 2,4 (asintota: spawn + VM) |

Correcto y round-trip verificado en todos los tamanos; presupuesto del runner
escalado a 150k + 7k·N pasos (la maquina TIMEOUTea con presupuesto fijo).

## 6c. v0.6 — span del keystream acotado (opcional, medido)

El numero de pasadas de un mensaje es max(k). Con el keystream acotado a un
span S, las pasadas caen a S-1: el trade-off (documentado, opt-in via
`--span`) es mas filtraje estadistico por byte a cambio de velocidad; el
modelo de seguridad no cambia (sigue descansando en el PRNG + la clave).

| span | ms/byte (256 B) | pasadas |
|---|---|---|
| 256 (default) | 4,06 | 255 |
| 32 | 0,49 | 31 |
| 16 | 0,24 | 15 |

Contenedor BLC2 (lleva el byte de span; BLC1 se sigue leyendo como span=256).

## 7. M6 — MAQUINA LOOP propia: muro completamente caracterizado

| Ruta medida | Resultado |
|---|---|
| Especializacion finita (netlist por posicion) | 5.397 celdas; instalador 287k ops vs ~51,5k |
| Maquina LOOP (mismo cuerpo de netlist) | 5.457 celdas; el loop NO reduce el cuerpo |
| Semillas del sintetizador (8 valores) | plano ~53 ops/celda |
| Parametros (direct_gap 60..300, borrow 0/1) | plano |
| LMAO nativo sobre la maquina LOOP | ensambla; "Memory usage conflict" al inicializar |

Presupuesto implicado: ~1.000 celdas de programa. Para caber haria falta un
cuerpo de ~45 gates (el de la maquina de incremento verificada); la aritmetica
general verificada cuesta 65-140 gates.

**Artefactos verificados y entregados** (evidence/machine_loop_circuits.json,
evidence/machine_loop_wall.json): inc del repo verificado 0..510; dec =
neg∘inc∘neg (728 casos, 0 fallos, con el invariante del loop documentado);
cadena de keystream in-place (reproducible, 16 valores distintos en 16 pasos);
emisor machine_loop.py con autoverificacion simbolica y LMAO OK.

**Palancas siguientes** (numeradas en la evidencia del muro): despacho EOF con
bloques propios (+~19k ops de presupuesto); emisor con flags compartidos (mi
emisor gasta 39 celdas/gate vs 22 del de referencia); sumador de ancho byte.


Con el emisor listo y el netlist verificado (adder_netlist/adder_full/
gadget_min + el emisor machine_hell/machine_compile), lo que falta para la
maquina especializada es resolver el presupuesto del instalador:
  (a) maquina de encapsulation LOOP con estado (keystream crazy-chain en una
      celda, avance = 1 crazy/byte) en vez de especializacion por mensaje;
  (b) despacho EOF con bloques propios (sin las @ fijas) para recuperar
      ~19k ops de presupuesto;
  (c) o acceptance de imagenes multi-imagen por contenedor.
Estimacion: ~39-45 gates de encapsulación (circuitos +1/-1 duales + test de
contador) => ~1.000-1.300 celdas, en el filo del presupuesto medido.

## 7b. M6 — emisor por acumulador y primera ejecucion real (2026-12-02)

Evidencia: `evidence/m6_acc_emitter.json` (regenerable: `python3 crypto/m6_acc_evidence.py`).

**Correccion de la palanca del muro.** El emisor de referencia no gasta 22
celdas/gate: medido con LMAO gasta 35,2 celdas/op (1.090 celdas / 31 ops). Los
dos emisores pagan lo mismo por llamada (~12 celdas); el coste lo decide
cuantas llamadas se emiten por op, y eso lo deciden las COPIAS: `gate(a, b)`
escribe sobre b, asi que cada b todavia vivo se copia (3-5 llamadas extra).
Compartir flags no ataca eso (la referencia usa el mismo esquema de flags).

**Emisor por acumulador** (`acc_search.py` -> `acc_programs.json`,
`acc_emitter.py`, `machine_loop.py --acc`): Dijkstra exacto sobre tablas de
verdad por trit con el modelo de coste del emisor; los valores vivos (input,
ks, G, P, selector del ripple) solo entran como operando a. El selector del
ripple depende solo de (G, P) y se comparte entre los 9 pasos.

| Maquina M6 | celdas | llamadas | ejecucion real |
|---|---|---|---|
| cipher, emisor original | 5.565 | 468 | 8/8 bytes, HALT (759.526 pasos) |
| cipher, `--acc` | **2.960** (-47 %) | 253 | **256/256 bytes**, HALT (7,2M pasos; 3,3x menos pasos/byte) |
| decipher, emisor original | 9.710 | 835 | 1/8 bytes (ver abajo) |
| decipher, `--acc` (resta con kit original) | 6.082 | 526 | 1/8 bytes (ver abajo) |

Ejecucion: `layout_run.py` carga el layout de LMAO en memoria y arranca en el
estado post-instalador (d=ENTRY, JMP). No es una imagen Classic instalable:
2.960 celdas siguen por encima del presupuesto (~1.000).

**Bugs encontrados al ejecutar por primera vez** (la M6 solo tenia
verificacion simbolica del IR, que no ve la emision):
1. `boolean_operands` daba por booleana toda constante a; TWO no lo es y la
   copia f1(b) corrompia `gate(2, b_vivo)` (tambien en `machine_hell.py`).
2. `LOOP_HEAD` se alcanzaba por MOVED sin `R_MOVED`.

**NOT_DEMONSTRATED / FAILED:**
- decipher: `x + 256 - ks` sobre palabras de 10 trits se envuelve mod 59049
  (no multiplo de 256) con ks >= 257. La autoverificacion solo probaba
  ks=semilla. Falla igual con ambos emisores: es de especificacion.
- keystream en VM: la cadena que emite la maquina
  (`ks = crazy(c, ks); c = crazy(ONE, c)`) cae a periodo 1-2 en ~3 pasos
  (21 semillas). El `distinct_in_16 = 16` de `machine_loop_circuits.json`
  midio la cadena de host (`crazy(ks, rot(c))`, T24: operandos cruzados), que
  a su vez cae a 10 valores estacionarios (rot tiene periodo 10). BOLGE-CRYPT
  v0.6 desplegado NO se ve afectado: su keystream lo deriva Python.
- DS/B/Q por acumulador: la busqueda no termina en 10 min con side_cap>=12.

## 7c. M6 — keystream por contador (2026-12-02, `--ks ctr`)

Sustituye la cadena de §7b (periodo 1-2). Por que hace falta acarreo: toda
composicion de las tres biyecciones de una palabra (`rot`, `crazy(59048, x)`,
`crazy(x, 29524)`) tiene ciclo <= 30 (busqueda exhaustiva hasta longitud 6); las
no biyectivas colapsan. `kit_add` es exacto sin desborde y suma mod 59048
(acarreo circular) al desbordar.

Estado `(x, c)` en las celdas `ks` y `c`. Por byte (`crypto/ks_counter.py`):

    k   = crazy(x, MASK)          MASK = 9841 (trit 1 en 0..8, 0 en 9) -> k <= 39365
    out = in + k                  (cipher; sin desborde)
    out = in + 39424 - k          (decipher; 39424 = 154*256 >= k, sin desborde)
    x   = add(left(x, 3), c)
    c   = add(c, 1)

Esto arregla tambien el descifrado (§7b: `x + 256 - ks` se envolvia mod 59049).
La autoverificacion simbolica cubre 24 estados `(x, c)` x 257 entradas, incluidos
los de desborde (la anterior solo probaba la semilla).

Medido (`python3 crypto/m6_ctr_evidence.py`, `evidence/m6_ctr_keystream.json`,
`--acc`, semillas x=42 c=15):

| maquina | ops IR | celdas layout | pasos/byte |
|---|---|---|---|
| cipher ctr | 337 | 7.322 | 141.642 |
| decipher ctr | 454 | 10.306 | 293.465 |
| (§7b) cipher cadena | — | 2.960 | — |
| (§7b) decipher cadena | — | 6.082 | solo 1er byte correcto |

- Ejecucion real (layout_run): 8 bytes de borde OK en ambos modos; ida y vuelta
  maquina->maquina **1024/1024**; invariante a relleno y a0.
- Keystream (modelo = semantica del IR): periodo del estado **590.480**
  (10 x 59.048); chi^2 del byte 162 (gl=255, uniforme); diferencias a 1 y 2
  pasos 1.550 y 801: queda correlacion serial, medida y no corregida. No es un
  cifrado con garantias criptograficas.

**Coste / NOT_DEMONSTRATED:** el contador y la mezcla son dos sumas mas (~105
ops cada una) y dos copias de vuelta: cipher 2,5x celdas respecto a §7b. Sigue
muy por encima del presupuesto del instalador (~1.000 celdas): no hay imagen
Classic instalable de M6. La cadena antigua queda como `--ks chain` (por defecto)
para reproducir la evidencia de §7b.
