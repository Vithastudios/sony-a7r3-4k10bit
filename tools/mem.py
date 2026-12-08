#!/usr/bin/env python3
"""Lectura y escritura de memoria de la camara por modo servicio (SENSer).

Requiere Sony-PMCA-RE (MIT) accesible en SONY_PMCA_RE o en ..\\Sony-PMCA-RE.

Uso:
  python mem.py read  <direccion> <bytes>
  python mem.py write <direccion> <hex> --confirm [--force]
  python mem.py patch-rows <primera> <ultima> --confirm

La escritura siempre relee y compara.
"""

import argparse
import io
import os
import sys
import time

_pmca = os.environ.get("SONY_PMCA_RE")
if _pmca and _pmca not in sys.path:
    sys.path.insert(0, _pmca)

try:
    from pmca.commands.usb import importDriver, getDevice, listDevices
    from pmca.usb.sony import (
        SonyMscExtCmdDevice,
        SonySenserDevice,
        SonySenserAuthDevice,
        SonySenserCamera,
    )
except ImportError:
    raise SystemExit(
        "No encuentro Sony-PMCA-RE. Define SONY_PMCA_RE con la ruta del repo clonado."
    )

MAX_READ = 4096

TABLE_BASE = 0x03E24ED0
ROW_SIZE = 100
PROF_OFF = 0x25
NEW_PATTERN = bytes.fromhex("7a3302010404")
STOCK_TAIL = bytes.fromhex("01000507")


def connect():
    driver = importDriver(None)
    driver.__enter__()

    device = getDevice(driver)
    if device is None:
        driver.__exit__(None, None, None)
        raise SystemExit("No se encontro ninguna camara.")

    if isinstance(device, SonyMscExtCmdDevice):
        print("Pasando a modo servicio...")
        dev = SonySenserAuthDevice(device.driver)
        dev.start()
        dev.authenticate()
        device = None
        for _ in range(20):
            time.sleep(0.5)
            try:
                found = list(listDevices(driver, True))
            except Exception:
                found = []
            if len(found) == 1 and isinstance(found[0], SonySenserDevice):
                device = found[0]
                break
        if device is None:
            driver.__exit__(None, None, None)
            raise SystemExit("La camara no reaparecio en modo servicio.")

    if not isinstance(device, SonySenserDevice):
        driver.__exit__(None, None, None)
        raise SystemExit("La camara no esta en modo servicio.")

    print("Autenticando...")
    dev = SonySenserAuthDevice(device.driver)
    dev.start()
    dev.authenticate()

    return driver, dev, SonySenserCamera(device)


def do_read(cam, addr, size):
    buf = io.BytesIO()
    cam.readMemory(addr, size, buf)
    data = buf.getvalue()
    for i in range(0, len(data), 16):
        chunk = data[i:i + 16]
        hexpart = " ".join("%02x" % b for b in chunk)
        print("%08x  %-47s" % (addr + i, hexpart))
    return data


def patch_rows(cam, first, last):
    for idx in range(first, last + 1):
        addr = TABLE_BASE + idx * ROW_SIZE + PROF_OFF
        cur = io.BytesIO()
        cam.readMemory(addr, 6, cur)
        cur = cur.getvalue()
        mark = "ya parcheada" if cur == NEW_PATTERN else ""
        print("fila %2d  0x%08x  %s  %s" % (idx, addr, cur.hex(), mark))
        if cur == NEW_PATTERN:
            continue
        if cur[2:] != STOCK_TAIL:
            print("            se omite: el patron no es el esperado")
            continue
        cam.writeMemory(addr, NEW_PATTERN)
        time.sleep(0.15)
        chk = io.BytesIO()
        cam.readMemory(addr, 6, chk)
        ok = chk.getvalue() == NEW_PATTERN
        print("            escrito -> %s  %s" % (NEW_PATTERN.hex(), "OK" if ok else "FALLO"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["read", "write", "patch-rows"])
    ap.add_argument("addr")
    ap.add_argument("value", nargs="?")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    if args.action != "patch-rows":
        args.addr = int(args.addr, 0)

    driver, dev, cam = connect()
    try:
        if args.action == "patch-rows":
            if not args.confirm:
                raise SystemExit("Agrega --confirm para escribir.")
            patch_rows(cam, int(args.addr, 0), int(args.value, 0))
            return

        if args.action == "read":
            size = int(args.value, 0)
            if size > MAX_READ:
                raise SystemExit("Maximo %d bytes por lectura." % MAX_READ)
            do_read(cam, args.addr, size)
            return

        data = bytes.fromhex(args.value.replace(" ", ""))
        before = do_read(cam, args.addr, len(data))
        print("")
        print("actual :", before.hex())
        print("nuevo  :", data.hex())
        if before == data and not args.force:
            print("Ya tienen ese valor. No se escribe nada. Usa --force para probar el camino de escritura.")
            return
        if not args.confirm:
            print("")
            print("Simulacion. Repetir con --confirm para escribir.")
            return
        print("")
        print("Escribiendo...")
        cam.writeMemory(args.addr, data)
        time.sleep(0.2)
        after_buf = io.BytesIO()
        cam.readMemory(args.addr, len(data), after_buf)
        after = after_buf.getvalue()
        print("despues:", after.hex())
        if after == data:
            print("OK: escritura verificada.")
        else:
            print("FALLO: la relectura no coincide.")
            sys.exit(2)
    finally:
        try:
            dev.stop()
        except Exception:
            pass
        driver.__exit__(None, None, None)


if __name__ == "__main__":
    main()
