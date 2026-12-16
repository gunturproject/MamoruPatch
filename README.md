# MamoruPatch

Guard the bootchain.

MamoruPatch runs Fenrir and Tachikoma in one pass. Fenrir breaks the MediaTek verification chain, Tachikoma binds Power + Volume Down to fastboot. The kit was built and checked against an Infinix X6853 / H895 on MT6789 firmware `X6853-H895QSUV-U-BASE-240518V2743`.

## Verified device

| Field | Value |
| --- | --- |
| Model | Infinix X6853 |
| Board | `H895` |
| Chipset | `mt6789` |
| Build | `X6853-H895QSUV-U-BASE-240518V2743` |
| Build string in LK | `b5186bf51_202405180427` |
| Active slot | `_a` |
| Fenrir profile | `KJ7` |
| Tachikoma profile | `x6853` |

The device reports a shared LK layout with KJ7. The `X6886` profile does not match this image because its `force_green_state` pattern is absent here.

`dtbo_a.img` settles the key mapping, so no guessing:

- `mediatek,hw-init-map[0] = 0x73` for Volume Up
- `mediatek,hw-init-map[1] = 0x72` for Volume Down
- `mediatek,hw-factory-key = 1`
- `mediatek,hw-recovery-key = 0`

## Downloads (tested working build)

The old `release/` assets and the old GitHub release have been removed. They injected the stage1/2/3 demo payloads, and stage1 overwrote a live `emmc_init()` body. That build booted into a payload recursion and crashed.

Use the verified no-payload build in [`verified/`](verified/):

| File | Size | SHA256 |
| --- | --- | --- |
| `verified/lk_a_tested.img` | 4194304 | `5478b3a4057d69cb70f775aa7761df98ce5fe1ad99494b91ba0c8c24b7ffb164` |
| `verified/h895-lk-fastboot-no-payloads.zip` | 1012575 | `5780e4847b3e717d5afb56fb25da8cc3a2b77dc2352d76cde68b49dffe22f056` |

`verified/lk_a_tested.img` is the exact image that was flashed and boot-tested successfully. It keeps every Fenrir verification bypass, the Fenrir cert2 OVERRIDE, and the Tachikoma fastboot hook, with no payload stages.

The flashable zip carries this image and an `update-binary` script. It saves the old partition to `/sdcard/lk_a_backup_before_patch.img`, finds the `lk_a` block device, writes exactly 4194304 bytes with `dd bs=4096`, and syncs. Flash it from OrangeFox or TWRP. Fastboot is not required for flashing.

## Quick start

The tested image in `verified/` is already patched — flash it directly. The CLI below reproduces a patched image but still injects the demo payloads by default; disable stage1/2/3 before using it on this device.

On a computer with Python 3.8 or newer:

```sh
pip install -r fenrir/requirements.txt
python3 unified_patch.py x6853 lk_a.img -o lk_a_fastboot.img
```

Inside the Shelby VibeCode container, use the bundled launcher:

```sh
./tools/python3 unified_patch.py x6853 /host/uploads/lk_a.img \
  -o /host/work/lk_a_fastboot.img
```

`x6853` and `h895` both map to Fenrir's `KJ7` profile. The Tachikoma profile `x6853` uses an explicit pattern because this firmware calls `enable_factory()` at `0x6e090`. The generic KJ7 pattern expects `0x6e3ac` and misses this build.

## What lands in the image

| Step | Result |
| --- | --- |
| Fenrir payload | `stage1`, `stage2`, `stage3` disabled in the tested build; the payload regions were live code on this firmware |
| `sec_get_vfy_policy` | 3 hits, verification policy forced to success |
| `force_green_state` | 1 hit, boot state reported as green |
| `bypass_security_control` | 2 hits |
| `spoof_get_sboot_state` | 3 hits |
| `spoof_lock_state` | 3 hits |
| `dont_relock_seccfg` | 1 hit |
| cert2 | OVERRIDE block, prefix `0xa0`, hashes recalculated for `lk`, `bl2_ext`, `aee` |
| Tachikoma | `lk+0xa68c` becomes `b 0xa678`, `lk+0xa690` becomes `nop`, cert2 hash updated |

Final verification reports `PASS`, with `SEC_VFY_STOCK` gone from `lk` and `bl2_ext` and `SEC_VFY_FENRIR` present in both.

`stage1` and `stage3` are code-execution demos. `stage2` adds fastboot commands: `oem status`, `oem read32`, `oem lklog`, `oem reboot-recovery`, and `oem reboot-fastboot`. None of the three is required for the exploit. A build without them also passes Tachikoma:

```sh
./tools/python3 fenrir/injector/inject.py KJ7 lk_a.img \
  -o lk_a_fenrir.img -p prebuilt
./tools/python3 tachikoma/patch_lk_fastboot.py x6853 lk_a_fenrir.img \
  -o lk_a_fastboot.img
```

## Repo layout

```text
fenrir/                 Fenrir injector from RapliVx/fenrir
  injector/             Device profiles and binary patch engine
  payload/              C source, Makefile, build-zig.sh
tachikoma/              Fastboot key patcher
  patch_lk_fastboot.py  DEVICES includes kj7 and x6853
prebuilt/kj7/           Compiled stage1, stage2, stage3 payloads
tools/python3           Pyodide launcher for the phone container
unified_patch.py        One-shot Fenrir, then Tachikoma, then verify
```

Payloads were compiled with Zig 0.15.2. On a machine with an ARM GNU toolchain, `make DEVICE=kj7 all` inside `fenrir/payload` also works. The injector reads payloads from `prebuilt/<device>/<stage>/payload.bin`.

## Other devices

Fenrir carries 16 device profiles. Adding one means editing three places:

- `fenrir/injector/devices.py`: patterns, patch addresses, pivot addresses, cert mode
- `fenrir/payload/devices/<codename>.h`: absolute addresses used by the payload
- `tachikoma/patch_lk_fastboot.py`: an explicit pattern when auto-scan misses

A device is only a candidate when its preloader skips `bl2_ext` verification while `seccfg` is unlocked. Pattern edits cannot create that behavior.

## Status

| Item | State |
| --- | --- |
| Patched slot A, static verification | Passed |
| Verified no-payload image, zip structure | Passed |
| Runtime boot test on the device | Passed — user flashed `verified/lk_a_tested.img` and booted successfully |
| `lk_b` | Not available; the supplied file was 4 MB of zeros |
| `img_auth_required = 0` from UART log | Not captured |

Flash the patched `lk_a` and hold Power + Volume Down. If fastboot appears, the runtime preconditions are met. A UART line `[PART] img_auth_required = 0` with `cert vfy(0 ms)` proves the same thing on paper.

To restore, flash the backup written by the zip (`/sdcard/lk_a_backup_before_patch.img`) or the stock `lk_a` from your firmware package.

## License

Fenrir is AGPL-3.0. Tachikoma is GPL-3.0. See the LICENSE files in each directory.
