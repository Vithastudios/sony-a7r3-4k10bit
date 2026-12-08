# La tabla del encoder

Análisis estático de `av-cam.bin` (18 268 416 bytes, base virtual `0x635c6000`, Thumb-2) del firmware 3.10, más verificación en el cuerpo con lecturas de RAM por modo servicio.

## Ubicación

| Dato | Valor |
|---|---|
| Virtual | `0x63e24ed0` |
| Física | `0x03e24ed0` |
| Paso de fila | 100 bytes (`0x64`) |
| Filas | 95 |
| Resolución | `+0x04` (`uint16` ancho, `uint16` alto, little-endian) |
| Perfil AVC | `+0x25` |
| Nivel | `+0x26` |
| Tasa | `+0x29` (`uint32`) |

Las direcciones físicas son las virtuales menos `0x60000000`, que es el desplazamiento que usa este RTOS para su imagen.

## Los seis bytes del perfil

```
+0x25  perfil_idc      0x64 = High (8 bits)      0x7A = High 4:2:2
+0x26  level_idc       0x33 = 5.1                0x2A = 4.2   0x29 = 4.1
+0x27  chroma_format   0x01 = 4:2:0              0x02 = 4:2:2
+0x28  bit_depth       0x00 = 8 bits             0x01 = 10 bits
+0x29  sin interpretar
+0x2A  sin interpretar
```

La interpretación de croma y profundidad se apoya en la coincidencia con el parche publicado para la A7 III, donde `01 00` pasó a `02 01` junto con el cambio de perfil. En la A7R III el resultado observado lo confirma: cambiar solo el perfil dejó `yuv420p`; cambiar además esos dos bytes produjo `yuv422p10le`.

Los dos últimos bytes no están interpretados. En las filas de 4K valen `05 07` y el parche de la A7 III los llevó a `04 04`. En las filas de 1080p de alta tasa valen `01 07`.

## Perfiles presentes de fábrica

| Perfil | Filas | Resoluciones |
|---|---|---|
| `0x64` High | 57 | 4K, 1080p, 720p, 1440x540 |
| `0x7A` High 4:2:2 | 23 | 1080p, 1080x540, 720p |
| `0x4D` Main | 15 | 1080p, 720p, 800x480 |

Es decir: **la ruta de 4:2:2 ya existía en el firmware**. El menú nunca la usaba. Las filas 43 a 65 vienen con perfil `0x7A` de fábrica, pero para modos HD.

## Mapa de filas

| Filas | Resolución | Nivel | Modo | Estado |
|---|---|---|---|---|
| 0–5 | 3840x2160 | 5.1 | 4K 23.98 / 29.97 | **10 bits verificado** |
| 6–9 | 1920x1080 | 5.1 | 1080p 119.88 (candidatas) | parche aplicado: cuelga al grabar |
| 10–30 | 1920x1080 | 4.0–4.2 | 1080p 24/25/30/50/60 | sin probar |
| 31–36 | 1280x720 | 4.2–5.1 | 720p | sin probar |
| 37–42 | 3840x2160 | 5.1 | 4K, variante sin identificar | sin probar |
| 43–65 | 1080p / 720p | 4.1–4.2 | ya en 4:2:2 de fábrica | sin usar por el menú |
| 66–79 | 1080p / 720p / 1440x540 | 4.0–4.2 | varios | sin probar |
| 80–94 | 1080p / 720p / 800x480 | 4.0–4.2 | perfil Main | sin probar |

## Cómo se localizó

1. Búsqueda del patrón de fila de la A7 III (`64 29 01 00 05 07`) dentro del binario. Aparecieron 21 coincidencias con paso de 100 bytes, con niveles 4.0, 4.1, 4.2 y 5.1.
2. Lectura de la fila en RAM por modo servicio y comparación byte a byte con el archivo: coincidencia exacta.
3. Escritura de prueba (mismo valor) para validar el camino de escritura.
4. Cambio del byte de perfil solo: el contenedor pasó a declarar `High 4:2:2` pero `pix_fmt` seguía en `yuv420p`.
5. Cambio de los seis bytes: `pix_fmt=yuv422p10le`.

## Selector de modo

`FUN_639e2608` recorre descriptores de 24 bytes comparando el modo pedido (campos `+0x6f8`, `+0x6ee`, `+0x6ec`, `+0x704`, `+0x700`, `+0x718`) y resuelve la fila con `iVar2 * 0x60 + base`. Esa segunda tabla, de paso 96 bytes, es distinta de la de perfiles. La relación entre ambas no está resuelta.

## Reproducir el análisis

```
ghidra analyzeHeadless <proj> a7r3 -import av-cam.bin \
  -processor ARM:LE:32:v7 \
  -loader BinaryLoader -loader-baseAddr 0x635c6000
```

El código es Thumb-2, no ARM puro. Las funciones empiezan con `2d e9 ...` (`push.w`).
