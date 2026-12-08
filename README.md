# Sony A7R III — 4K en 10 bits 4:2:2 por parche en RAM

Habilitar grabación interna **4K 10 bits 4:2:2** en la Sony α7R III (ILCE-7RM3, firmware 3.10), una cámara que nunca lo soportó oficialmente.

> **Estado: resultado negativo.** El stream sale con el perfil y la profundidad correctos, pero la imagen se degrada. No sirve para grabar. Ver [Veredicto final](#veredicto-final).


Diciembre de 2026. Probado en un solo cuerpo físico.

---

## Veredicto final

**El 4K en 10 bits 4:2:2 no es viable en este cuerpo.** El stream sale con el perfil y la profundidad correctos, pero la imagen se degrada con artefactos visibles, también en la pantalla de la cámara. El encoder no tiene ancho de banda para sostener el formato a 4K.

En 1080p el hardware sí lo aguanta, pero 1080p no era el objetivo, así que la línea se cierra.

**Lo que sí quedó funcionando es la eliminación del límite de 29:50**, validada con 60,6 minutos continuos. Ese es el aporte práctico de este trabajo: [procedimiento completo](docs/limite-grabacion.md).

Este repositorio se publica como **resultado negativo documentado** y como registro del método: dónde está la tabla, cómo se leyó, cómo se verificó y por qué falla.

## Qué quedó sin probar

Ninguna de estas variantes se llegó a grabar. Se listan para que quien retome el tema sepa dónde quedó la frontera y no asuma que ya se descartaron por prueba:

- **4K en 10 bits 4:2:0** (perfil High 10, `6e 33 01 01 04 04`). Es el formato 10 bits estándar de las cámaras actuales y el que menos exige al encoder. Es la variante con más chance.
- **4K en 8 bits 4:2:2** (perfil High 4:2:2, croma 4:2:2, 8 bits). Duplica el croma sin subir la profundidad.
- **4K en 10 bits 4:2:2 con bitrate mayor**, subiendo el campo de tasa en `+0x29` de la fila.
- **1080p en 10 bits**. En 1080p el hardware sí parece aguantar, pero no era el objetivo.

Lo que sí se probó y falló está en [`docs/evidencia.md`](docs/evidencia.md).

## Qué se logró

| Modo | De fábrica | Con el parche | Veredicto |
|---|---|---|---|
| 4K 29.97p | High, 8 bits, 4:2:0 | High 4:2:2, 10 bits | **No viable: imagen degradada** |
| 4K 23.98p | High, 8 bits, 4:2:0 | High 4:2:2, 10 bits | **No viable: imagen degradada** |
| 1080p 119.88p | High, 8 bits, 4:2:0 | — | El encoder se cuelga |
| Límite de 29:50 | 29 min 50 s | 13 h 01 min | **Funciona, validado con 60,6 min** |

Evidencia del clip grabado:

```
codec_name=h264
profile=High 4:2:2
level=51
width=3840  height=2160
pix_fmt=yuv422p10le
r_frame_rate=30000/1001
bit_rate=101530198
```

Y a nivel de datos: 1024 valores distintos de luma, rango 0–1023, bits bajos repartidos 24,5 / 25,7 / 25,0 / 24,8 %. No es un 8 bits expandido con relleno.

---

## El problema: la imagen se parte

**Esto no es apto para producción.** En 4K, la imagen sale partida en bandas horizontales donde el contenido aparece desplazado y repetido. Se ve también al reproducir en la propia cámara.

La causa no es falta de bitrate: es un **desajuste de stride**. En 4:2:2 el plano de croma mide el doble por línea que en 4:2:0. El camino de 4K del encoder parece tener el paso de línea fijado en hardware para 4:2:0, así que al forzar 4:2:2 en el SPS el encoder lee el búfer con el paso equivocado y la imagen se peina en bandas.

Por eso el proyecto de la A7 III funcionó en 1080p y aquí no en 4K: el camino de 1080p es más flexible; el de 4K se comporta como un bloque fijo que solo sabe 4:2:0.

No se corrige con los seis bytes del perfil. Habría que cambiar el paso de línea del búfer, que vive en el front end y el camera core, y en el camino de 4K probablemente está cableado.

Medición sobre un clip de 60,6 minutos (4K 23.98, 10 bits 4:2:2, ~96 Mbps, 44,4 GB):

- El archivo decodifica **sin un solo error** de stream (`ffmpeg -v error -f null -`, exit 0).
- Duración completa, 87 228 cuadros, índice correcto.
- Y sin embargo cada cuadro está partido.

Que el stream sea sintácticamente válido y la imagen esté rota es exactamente lo esperable cuando el problema es de layout de memoria y no de sintaxis.

Por eso este repositorio documenta un **resultado de ingeniería inversa**, no una mejora recomendada.


---

## Qué NO es esto

- **No es permanente.** El parche vive en RAM. Se pierde al sacar la batería (apagar y encender es suspensión, eso sí lo conserva).
- **No es Open Gate.** No se intentó; el sensor de 42 MP y el pipeline ya partido en dos tiras lo hacen poco viable.
- **No está probada la precisión nativa de 10 bits.** Está probado que el stream transporta 10 bits reales; que el ISP entregue 10 bits y no 8 expandidos requiere una prueba de banding controlada, que no se hizo.
- **No hay 120p en 10 bits.** El encoder no lo sostiene.
- **No modifica flash.** Nada de lo que hace queda en el firmware.

---

## Cómo funciona

La cámara guarda una tabla de configuración del encoder con 95 filas de 100 bytes, una por modo. En cada fila, seis bytes declaran el perfil AVC, el formato de croma y la profundidad:

```
offset +0x25:  64 33 01 00 05 07
                 │  │  │  │  └─┴─ sin interpretar
                 │  │  │  └─ bit_depth (00 = 8 bits, 01 = 10 bits)
                 │  │  └─ chroma_format_idc (01 = 4:2:0, 02 = 4:2:2)
                 │  └─ level_idc (0x33 = 5.1)
                 └─ profile_idc (0x64 = High, 0x7A = High 4:2:2)
```

El parche cambia esos seis bytes en las filas de 4K:

```
0x03e24ef5:  64 33 01 00 05 07  →  7a 33 02 01 04 04
```

Las filas 0 a 5 son todos los modos de 4K; el perfil está en `0x03e24ef5 + 100·n`.

Detalle completo en [`docs/encoder.md`](docs/encoder.md).

---

## Requisitos

- Sony α7R III (ILCE-7RM3) con **firmware 3.10**. En otra versión las direcciones no sirven.
- Windows con Python y [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) (MIT).
- [Zadig](https://zadig.akeo.ie/) 2.8 para el driver libusb.
- Batería cargada. Cable USB directo, sin hubs.

Procedimiento paso a paso en [`docs/procedimiento.md`](docs/procedimiento.md).

---

## Riesgos

- Escribir en RAM del RTOS de imagen puede colgar el encoder. Se recupera sacando la batería.
- Un valor incoherente con el nivel puede producir un stream inválido.
- Cambiar el driver USB deja la cámara sin montarse como disco hasta revertirlo.
- Modificar el comportamiento de la cámara puede afectar la garantía.

Nada de esto toca flash, así que el estado de fábrica se recupera siempre sacando la batería.

---

## Lo que este repositorio NO incluye

Ningún binario de Sony. Ni firmware, ni `av-cam.bin`, ni volcados, ni clips de muestra. Solo direcciones, hashes, análisis y herramientas propias.

---

## Créditos

- [ma1co / Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) — protocolo de servicio y tweaks. MIT.
- [Arcane Lantern](https://github.com/ArcaneLantern) — kits de open gate y 10 bits de la A7 III, que establecieron el método. GPL-3.0.
- [sony-a7r3-research](https://github.com/sony-a7r3-research) — investigación previa sobre la A7R III en 3.10.

Este trabajo no está afiliado a Sony.

---

## Licencia

MIT para el código. Documentación bajo CC BY 4.0.
