# Procedimiento

Todo lo que hay que hacer, en orden. Cada paso tiene un punto de control: si no da lo esperado, no se sigue.

## 0. Requisitos

- Cámara ILCE-7RM3 con **firmware 3.10** (Menú → Configuración → Versión).
- Windows 10/11.
- Python 3.10 o superior.
- [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) desde código fuente.
- [Zadig 2.8](https://github.com/pbatard/libwdi/releases/download/v1.5.0/zadig-2.8.exe) — no la versión 2.9, que instala libusb-win32 1.4.x y rompe los tweaks.
- Cable USB directo, sin hubs. Batería cargada.

Instalación de PMCA-RE:

```bat
git clone https://github.com/ma1co/Sony-PMCA-RE
cd Sony-PMCA-RE
python -m venv .venv
.venv\Scripts\pip install pyusb construct pycryptodomex tlslite-ng pyyaml asn1crypto certifi comtypes pywin32 axmlparserpy bytecode
```

Nota: `axmlparserpy` es código Python 2 y falla al importar. PMCA-RE lo carga al arrancar y revienta. Solo se usa para apps APK. Solución: un `sitecustomize.py` en `site-packages` que registre un sustituto inerte de `axmlparserpy.axmlprinter`.

Nota 2: pyusb necesita `libusb-1.0.dll` visible en `PATH`. Copiarlo junto a `.venv\Scripts\python.exe` y añadir esa carpeta al `PATH` al lanzar.

## 1. Driver libusb, primera ronda

Cámara encendida, **Almacenamiento masivo**, conectada.

1. Abrir Zadig como administrador.
2. `Options → List All Devices`.
3. Elegir **ILCE-7RM3** (USB ID `054C` `0BFF`).
4. Driver: **libusb-win32**. Con Zadig 2.8 ofrece 1.2.7.3, que sirve.
5. `Replace Driver`.

## 2. Entrar al modo servicio

```bat
python pmca-console.py serviceshell
```

La primera vez falla con:

```
Error: Only libusb drivers are supported for service mode.
```

Eso es correcto: la cámara ya cambió de modo. Aparece un dispositivo nuevo, `Sony USB Device` (`054C` `0336`).

## 3. Driver libusb, segunda ronda

1. Zadig → seleccionar **Sony USB Device** (`054C` `0336`, driver `(NONE)`).
2. **libusb-win32** → `Install Driver`.

## 4. Verificar el mapeo (solo lectura)

```bat
mem.cmd read 0x03e24ed0 100
```

Tiene que devolver exactamente:

```
03e24ed0  04 00 00 00 00 0f 70 08 ff ff ff ff 02 00 00 00
03e24ee0  00 00 00 00 0b 00 00 00 02 00 00 00 03 00 0f 00
03e24ef0  1e 00 00 08 01 64 33 01 00 05 07 00 00 01 00 00
```

Si sale otra cosa, parar: el espacio de direcciones no es el esperado.

## 5. Probar el camino de escritura sin cambiar nada

```bat
mem.cmd write 0x03e24ef5 64 --confirm --force
```

Escribe el valor que ya está. No altera comportamiento; solo confirma que la cámara acepta escrituras.

## 6. Aplicar el parche a los modos 4K

```bat
mem.cmd patch-rows 0 5 --confirm
```

Aplica `7a 33 02 01 04 04` en `0x03e24ef5 + 100·n` para n = 0 a 5, con guarda: omite cualquier fila cuyo patrón no sea `64 xx 01 00 05 07`.

## 7. Grabar y verificar

Desconectar el cable. Grabar en **XAVC S 4K** a 24p o 30p, unos 10 segundos.

Comprobar:

```bat
ffprobe -v error -select_streams v:0 ^
  -show_entries stream=profile,pix_fmt,width,height,r_frame_rate ^
  -of default=nw=1 clip.mp4
```

Esperado:

```
profile=High 4:2:2
width=3840
height=2160
pix_fmt=yuv422p10le
r_frame_rate=30000/1001
```

## 8. Revertir

```bat
mem.cmd write 0x03e24ef5 64 --confirm
```

O sacar la batería: la RAM se recarga de flash.

## 9. Devolver el driver de Windows

1. Administrador de dispositivos → `libusb-win32 devices`.
2. Clic derecho en **ILCE-7RM3** → Desinstalar dispositivo → marcar "eliminar el software del controlador".
3. Igual con **Sony USB Device** si aparece.
4. Desconectar y reconectar.

Por línea de comandos, con permisos de administrador:

```bat
pnputil /delete-driver oemXX.inf /uninstall
pnputil /remove-device "USB\VID_054C&PID_0BFF\<serie>"
pnputil /scan-devices
```

## Modos que no funcionan

- **1080p 119.88p**: con 4:2:2 de 10 bits el encoder se cuelga al empezar a grabar. Recuperar sacando la batería. Es límite de hardware.
- **Open Gate**: no se intentó. El sensor de 42 MP ya se lee en dos tiras para 4K; la altura completa exige más del pipeline.

## Persistencia

El parche vive en RAM. Apagar y encender **conserva** el parche (es suspensión). Sacar la batería lo borra.

Para que quede fijo hace falta escribir en flash, y eso requiere un cargador de arranque que se ejecute al encender. Es la parte peligrosa del proyecto: un loader defectuoso deja la cámara en un bucle de arranque sin recuperación por USB. No se incluye aquí.
