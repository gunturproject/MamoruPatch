# h895-bootchain-kit

Fenrir + Tachikoma in one repo, with a single command that runs both. Built and verified against an Infinix X6853 / H895 (MT6789) using the KJ7 bootloader layout.

## What is inside

- `fenrir/` - Fenrir injector from `RapliVx/fenrir`, the fork that supports KJ7.
- `tachikoma/` - `RapliVx/Tachikoma`, the power + volume-down fastboot patcher.
- `prebuilt/kj7/` - compiled KJ7 payload stages. No ARM GNU toolchain needed.
- `tools/python3` - Pyodide-based Python launcher for running the kit inside the Shelby VibeCode container.
- `unified_patch.py` - one-shot CLI: Fenrir first, then Tachikoma, then verify.

## One-shot usage

On a normal Linux/macOS/Windows machine with Python 3.8+:

```sh
pip install -r fenrir/requirements.txt
python3 unified_patch.py kj7 lk_a.img -o lk_a_fastboot.img
```

Inside the phone container, use the bundled launcher:

```sh
./tools/python3 unified_patch.py kj7 /host/uploads/lk_a.img \
  -o /host/work/lk_a_fastboot.img
```

The output SHA256 for the supplied `lk_a.img` is:

```
d4ed4105cf106740b651e333bad7ee812d12e20759a7d33afd623b4fb01f1626
```

## Running the tools separately

```sh
python3 fenrir/injector/inject.py KJ7 lk_a.img \
  -o lk_a_fenrir.img -p prebuilt
python3 tachikoma/patch_lk_fastboot.py kj7 lk_a_fenrir.img \
  -o lk_a_fastboot.img
```

## Why the KJ7 profile on an Infinix X6853

The device reports `Infinix-X6853 / H895 / mt6789`, build `X6853-H895QSUV-U-BASE-240518V2743`. The bootloader image matches the KJ7 profile byte-for-byte for the relevant patches. The X6886 profile does not: its `force_green_state` pattern is absent from this image. Both devices share the H895 LK base, so the KJ7 profile is the correct binary profile despite the different marketing name.

Tachikoma has a dedicated `x6853` profile. It uses an explicit pattern instead of
auto-scan because this build calls `enable_factory()` at `0x6e090`, one byte
different from the generic KJ7 pattern. `unified_patch.py` maps `x6853` and
`h895` to Fenrir's `KJ7` profile automatically.

```sh
python3 unified_patch.py x6853 lk_a.img -o lk_a_fastboot.img
```

The key mapping was verified from `dtbo_a.img`, not assumed:

- `mediatek,hw-init-map[0] = 0x73` (Volume Up)
- `mediatek,hw-init-map[1] = 0x72` (Volume Down)
- `mediatek,hw-factory-key = 1`
- `mediatek,hw-recovery-key = 0`

## Rebuilding the payloads

The prebuilt payloads were compiled with Zig 0.15.2 using `fenrir/payload/build-zig.sh`. On a machine with an ARM GNU toolchain, the original Makefile also works:

```sh
cd fenrir/payload
make DEVICE=kj7 all
```

The injector expects payloads at `prebuilt/<device>/<stage>/payload.bin`.

## Scope

The patcher verifies structure, Fenrir signatures, cert2 override, and the updated hash. It cannot verify runtime state. Two things remain outside the image:

- whether `seccfg` is actually unlocked, which decides if preloader skips `bl2_ext` verification;
- the contents of `lk_b`, since only slot A was supplied.

A UART boot log with `[PART] img_auth_required = 0` and `cert vfy(0 ms)` closes the first point.

## License

AGPL-3.0 for Fenrir, GPL-3.0 for Tachikoma. See the LICENSE files in each directory.
