#!/usr/bin/env python3
"""One-shot patcher: Fenrir first, then Tachikoma.

Usage:
    python3 unified_patch.py [device] <lk_image> [-o output] [--payload-dir DIR]

Default device is kj7. Default output is <image>-fastboot.img next to the input.
The bundled prebuilt KJ7 payloads are used unless --payload-dir is given.
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# The Fenrir injector and the Tachikoma patcher are plain modules, so both can
# run in one process. This also works inside the Pyodide launcher shipped in
# tools/python3, where subprocess is unavailable.
sys.path.insert(0, str(ROOT / "fenrir" / "injector"))
sys.path.insert(0, str(ROOT / "tachikoma"))

from devices import DEVICES as FENRIR_DEVICES
import patch_lk_fastboot as tachikoma


# Tachikoma has its own device keys. Map the H895 profile to the Fenrir
# profile that matches the same LK binary layout.
FENRIR_ALIAS = {"x6853": "KJ7", "h895": "KJ7"}


def find_fenrir_device(name):
    name = FENRIR_ALIAS.get(name.lower(), name)
    for dev in FENRIR_DEVICES:
        if dev.name.lower() == name.lower():
            return dev
    raise SystemExit(
        "Device %r not in Fenrir DEVICES. Available: %s"
        % (name, ", ".join(d.name for d in FENRIR_DEVICES))
    )


def run_fenrir(device, image, intermediate, payload_dir):
    args = argparse.Namespace(
        image=str(image),
        output=str(intermediate),
        payload_dir=str(payload_dir),
        config=None,
        list_stages=False,
    )
    return find_fenrir_device(device).execute(args)


def run_tachikoma(device, intermediate, output):
    old_argv = sys.argv
    sys.argv = [
        "patch_lk_fastboot.py",
        device.lower(),
        str(intermediate),
        "-o",
        str(output),
    ]
    try:
        return tachikoma.main()
    finally:
        sys.argv = old_argv


def verify(output):
    raw = output.read_bytes()
    off, sz, pad_end, c2_range, bl2_range = tachikoma.parse_lk_container(raw)
    lk = raw[off : off + sz]
    block = tachikoma.verify_and_locate_fenrir(
        raw, lk, off, sz, pad_end, c2_range, bl2_range
    )
    if not block:
        raise SystemExit("Final verification failed")
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("device", nargs="?", default="kj7")
    parser.add_argument("image")
    parser.add_argument("-o", "--output")
    parser.add_argument(
        "--payload-dir",
        default=str(ROOT / "prebuilt"),
        help="Directory containing <device>/<stage>/payload.bin",
    )
    args = parser.parse_args()

    image = Path(args.image).resolve()
    if not image.is_file():
        raise SystemExit("Image not found: %s" % image)

    output = (
        Path(args.output).resolve()
        if args.output
        else image.with_name(image.stem + "-fastboot" + (image.suffix or ".img"))
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    intermediate = output.with_name(output.stem + ".fenrir" + (output.suffix or ".img"))

    print("[1/3] Fenrir -> %s" % intermediate)
    rc = run_fenrir(args.device, image, intermediate, args.payload_dir)
    if rc:
        raise SystemExit("Fenrir failed with code %s" % rc)

    print("[2/3] Tachikoma -> %s" % output)
    rc = run_tachikoma(args.device, intermediate, output)
    if rc:
        raise SystemExit("Tachikoma failed with code %s" % rc)

    print("[3/3] Verify")
    digest = verify(output)
    print("OK: %s (%d bytes, sha256=%s)" % (output, output.stat().st_size, digest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
