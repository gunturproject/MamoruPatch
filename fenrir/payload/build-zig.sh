#!/bin/sh
# Build KJ7 payload stages with Zig's bundled clang/lld instead of ARM GNU toolchain.
set -e
cd "$(dirname "$0")"
Z=../../zig-aarch64-linux-0.15.2/zig
DEV=kj7
CC="$Z cc -target aarch64-linux-musl -Os -ffreestanding -fno-stack-protector -fno-pic -fno-pie -mcmodel=large -Icommon -Idevices -DDEVICE_$DEV"
COMMON=$(ls common/*.c)

for s in 1 2 3; do
  out="build/$DEV/stage$s"
  rm -rf "$out"
  mkdir -p "$out"
  objs=""
  for src in common/*.c stage$s/*.c; do
    o="$out/$(basename "$src" .c).o"
    $CC -DSTAGE=$s -c "$src" -o "$o"
    objs="$objs $o"
  done
  base=$(grep '^#define STAGE'"$s"'_BASE' devices/$DEV.h | awk '{print $3}')
  sed "s/BASE_ADDRESS/$base/g" common/linker.x > "$out/linker.x"
  $Z cc -target aarch64-linux-musl -nostdlib -static -no-pie -Wl,-e,main -Wl,-T,"$out/linker.x" -o "$out/payload.elf" $objs
  $Z objcopy -O binary "$out/payload.elf" "$out/payload.bin"
  echo "stage$s: $(wc -c < "$out/payload.bin") bytes @ $base"
done
