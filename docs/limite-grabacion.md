# Eliminar el límite de grabación de 29:50

Esto sí funciona y es permanente. Es el aporte práctico de este trabajo.

## Qué hace

La α7R III corta la grabación a los 29 minutos 50 segundos por normativa de cámara/videocámara. El ajuste se cambia a **13 h 01 min**. Después de eso, lo que detiene una toma larga es la batería, la tarjeta o la temperatura.

Validado con una grabación continua de **60,6 minutos** en 4K: 87 228 cuadros, archivo íntegro, sin errores de decodificación.

## Cómo

Se hace con [Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE) por el modo servicio. No es un parche de memoria: es un ajuste de configuración, equivalente a tocar un ítem del menú.

### 1. Preparación

- Cámara con **firmware 3.10**.
- Batería al 100 %. Cable USB directo, sin hubs.
- **Conexión USB → Almacenamiento masivo**.
- [Zadig 2.8](https://github.com/pbatard/libwdi/releases/download/v1.5.0/zadig-2.8.exe). No la 2.9.

### 2. Driver libusb

1. Zadig como administrador → `Options → List All Devices`.
2. Elegir **ILCE-7RM3** (`054C` `0BFF`).
3. Driver **libusb-win32** (1.2.7.3 con Zadig 2.8).
4. `Replace Driver`.

### 3. Entrar al modo servicio

```bat
python pmca-console.py serviceshell
```

La primera vez falla con `Only libusb drivers are supported for service mode`. Es correcto: la cámara ya cambió de modo y apareció un dispositivo nuevo.

Zadig → **Sony USB Device** (`054C` `0336`, driver `(NONE)`) → **libusb-win32** → `Install Driver`.

Repetir el comando hasta llegar a:

```
Welcome to platform shell.
```

### 4. Verificar antes de tocar

```
bk r 0x003c0373
bk r 0x003c0374
bk r 0x003c0375
```

Debe devolver, en orden: `00`, `1d`, `32`. Es 0 h 29 min 50 s.

**Si devuelve otra cosa, no sigas.** Significa que esos identificadores apuntan a otros ajustes en este cuerpo.

### 5. Aplicar

```
tweak
```

Aparece un menú:

```
1: [ ] Disable video recording limit
       0h 29m 50s
```

Escribir `1` (se marca y pasa a `13h 01m 00s`), después `0` para aplicar, y `exit`.

### 6. Revertir

Mismo `tweak`, destildar el ítem 1, aplicar.

### 7. Devolver el driver de Windows

Administrador de dispositivos → `libusb-win32 devices` → **ILCE-7RM3** → desinstalar marcando "eliminar el software del controlador". Igual con **Sony USB Device**.

## Para tomas largas

- **Tmp HORS tens. aut. → Elevado**. El límite ya no corta, ahora corta la temperatura.
- **Tarjeta V60 o V90**. A 100 Mbps sostenidos, una V30 va al límite.
- **Batería dummy** conectada a red: la batería se calienta y calienta el cuerpo.
- Unos **45 GB por hora** en 4K a 100 Mbps.

## Nota

Es una modificación no oficial. No toca el firmware; cambia el archivo de configuración, igual que un ajuste del menú. Una actualización de firmware puede revertirla.
