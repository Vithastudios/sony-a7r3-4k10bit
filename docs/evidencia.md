# Evidencia de las pruebas

No se publican clips. Solo los datos que `ffprobe` devolvió sobre los archivos grabados.

## Advertencia

Las pruebas de stream salen bien. Las de imagen, no: en grabaciones largas se ven artefactos, también en la reproducción de la cámara. Ver la sección "El problema" del README.


## Antes del parche (referencia)

| Archivo | Modo | Perfil | pix_fmt |
|---|---|---|---|
| C0028 | 4K 29.97 | High | yuv420p |

## Solo el byte de perfil

Prueba intermedia: se cambió únicamente `0x64 → 0x7A` en `0x03e24ef5`.

| Archivo | Modo | Perfil | pix_fmt |
|---|---|---|---|
| C0029 | 4K 29.97 | **High 4:2:2** | yuv420p |

Conclusión: el contenedor declara el perfil nuevo, pero el encoder sigue entregando 4:2:0 de 8 bits. El perfil solo no alcanza.

## Los seis bytes

Se cambió `64 33 01 00 05 07 → 7a 33 02 01 04 04` en las filas 0 a 5.

| Archivo | Modo | Perfil | pix_fmt | Bitrate |
|---|---|---|---|---|
| C0029 | 4K 29.97 | High 4:2:2 | **yuv422p10le** | ~101 Mbps |
| C0037 | 4K 23.98 | High 4:2:2 | **yuv422p10le** | ~103 Mbps |

Salida completa de C0029:

```
codec_name=h264
profile=High 4:2:2
level=51
width=3840
height=2160
pix_fmt=yuv422p10le
r_frame_rate=30000/1001
bit_rate=101530198
```

## Análisis de la muestra

Un fotograma extraído como `gray10le`:

```
muestras            8 294 400
valores distintos   1024
rango               0 - 1023
bits bajos          0: 24,48 %   1: 25,72 %   2: 24,97 %   3: 24,82 %
```

Los dos bits menos significativos no están muertos ni muestran patrón de peine. Es compatible con 10 bits reales en el stream, aunque no demuestra que el ISP entregue 10 bits nativos: para eso hace falta una prueba de banding con escena controlada, que no se hizo.

## Descartado: la tarjeta

La tarjeta fue una **V60** (60 MB/s sostenidos garantizados).

1. La grabación usa ~96–100 Mbps, es decir **12,5 MB/s**. Cinco veces menos de lo que la tarjeta garantiza.
2. El síntoma no corresponde: una tarjeta lenta corta la grabación o deja el archivo incompleto. Aquí el archivo está entero, con 87 228 cuadros y decodificación sin errores.
3. **La prueba que lo cierra**: clips de 1080p 120p, con bitrate equivalente, grabados en la misma tarjeta, salieron perfectos. Misma escritura por segundo, mismo lector, mismo cable. Lo único distinto es la carga sobre el encoder.

## Modos que fallaron

| Modo | Resultado |
|---|---|
| 1080p 119.88 | el encoder se cuelga al iniciar la grabación |
| Open Gate | no se intentó |
| 4K 50/60p | la cámara no tiene ese modo |

## Grabación larga: el caso que descarta el parche

Clip de 60,6 minutos, 4K 23.98, High 4:2:2, `yuv422p10le`, 44,4 GB, 87 228 cuadros.

```
ffmpeg -v error -i C0001.MP4 -f null -
exit=0
```

Sin errores de decodificación. Un solo aviso de demuxeo al final (`Invalid argument`), típico del último paquete.

Pero **la imagen tiene artefactos, y se ven también en la pantalla de la cámara**. No es un problema de reproductor ni de GPU: el encoder entregó un stream sintácticamente válido con imagen degradada.

Esto coincide con la advertencia del proyecto de la A7 III: el hardware no está hecho para sostener estas combinaciones. Que el stream diga 4:2:2 de 10 bits no significa que el encoder pueda producirlo con calidad.

