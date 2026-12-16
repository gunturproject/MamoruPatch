# Audit mendalam lk_a.img (patch work, no payload)

File: `/data/user/0/com.shelby.vcode/files/native/home/uploads/lk_a.img`
Ukuran 4.194.304 byte, SHA256 `5478b3a4057d69cb70f775aa7761df98ce5fe1ad99494b91ba0c8c24b7ffb164`.
Identik bit-demi-bit dengan `lk_a_no_payloads_4m.img` yang dibuat sebelumnya, dan dengan image di dalam `h895-lk-fastboot-no-payloads.zip`.

## Kesimpulan
Tidak ditemukan error. Semua pemeriksaan lolos. Build ini sudah dipakai sehari-hari di perangkat dan berjalan normal.

## Identitas dan struktur
- 12 partisi: `lk, cert1, cert2, bl2_ext, cert1, cert2, aee, cert1, cert2, lk_main_dtb, cert1, cert2`.
- Header MTK magic `0x58881688`, `lk` mulai di file `0x200`, load address `0xFFFF000050F00000`.
- Tidak ada tumpang tindih partisi; sisa setelah partisi terakhir semuanya nol.

## Yang diverifikasi

### Fenrir
Enam patch hadir dengan hit count benar:
- `sec_get_vfy_policy`: 4 di `lk`, 3 di `bl2_ext`, 3 di `aee` (stok 0).
- `force_green_state`: 1 di `lk`, disassembly `adrp x8; str wzr,[x8,#1016]; ret`.
- `bypass_security_control`: 1 di `lk` + 1 di `aee`.
- `spoof_sboot_state`: 1/1/1.
- `spoof_lock_state`: 1/1/1.
- `dont_relock_seccfg`: 1 di `lk`.

Semua situs patch terdisassembli sebagai instruksi valid (misal `sec_get_vfy_policy` -> `mov w0,#0; ret`).

### Tachikoma
Pola ada di virtual `0x50F0A678`; hook di `0x50F0A68C` = `b 0x50F0A678` (ke `mov w8,#99` = fastboot), `0x50F0A690` = NOP. enable_factory tidak lagi dipanggil. Ini jalur Power + Volume Down.

### Cert2 OVERRIDE
Tiga partisi (`lk`, `bl2_ext`, `aee`) memakai awalan `0xa0`. Struktur DER `a0 58` valid dan berisi dua hash:
- header hash = SHA256 dari header 512-byte partisi bersangkutan — cocok untuk ketiganya.
- image hash = SHA256 dari data partisi yang sudah di-pad — cocok untuk ketiganya.
`lk_main_dtb` sengaja tetap RSA stok (`0x30`) karena tidak dimodifikasi.

### Payload stage1/2/3
Semuanya dinonaktifkan:
- tidak ada byte payload KJ7 di image;
- region `0x249B0..0x24C7F`, `0x207E0..0x213CF`, `0x21B30..0x21DEF` identik dengan LK ori;
- `emmc_init()` utuh: `0x50F247AC = stp x29,x30,[sp,#-32]!`, `0x50F247B0` bukan payload;
- ketiga pivot kembali ke ori: `bl 0x50F024D0`, `bl 0x50F0572C`, `bl 0x50F677B0`.

Akibatnya siklus rekursi `platform_init -> emmc_init -> stage1 -> platform_init` tidak mungkin terjadi.

## Diff terhadap release lama
Hanya 6 region yang berubah + 240 byte trailing nol yang dibuang: pivot stage1 (4B), pivot stage2/3 (31B), payload stage2 (3056B), payload stage3 (704B), payload stage1 (720B), hash cert2 (32B). Tidak ada perubahan di luar itu.

## Flashable zip
- Image di dalam zip SHA256 sama persis dengan file ini.
- `update-binary` mengekspektasi 4194304 byte, `dd bs=4096` = tepat 1024 blok, tidak overflow partisi.
- Backup `/sdcard/lk_a_backup_before_patch.img` masih ada.

## Catatan
Tidak ada yang perlu diperbaiki. Jika suatu hari fastboot tidak muncul, kirim log UART; itu satu-satunya data yang tidak bisa diverifikasi secara statis di sini.
