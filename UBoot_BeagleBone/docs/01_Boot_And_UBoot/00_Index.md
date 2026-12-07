---
title: "Track 01: Kiến Trúc Phần Cứng AM335x & U-Boot"
track: "01_Boot_And_UBoot"
order: 0
type: "index"
layer: "bootloader"
hardware_ready: true
status: "canonical"
tags:
  - beaglebone
  - moc
  - u-boot
---

# Track 01: Kiến Trúc Phần Cứng AM335x & U-Boot

> [!abstract] Mục tiêu Track
> Nắm vững toàn bộ chuỗi khởi động từ phần cứng ROM Code AM335x $\rightarrow$ SPL (`MLO`) $\rightarrow$ U-Boot Proper (`u-boot.img`), giải phẫu cây mã nguồn Das U-Boot, cấu hình `uEnv.txt`, Device Tree Overlays và viết lệnh CLI tùy biến trong U-Boot.

## Lộ trình đọc

| STT | Bài học | Loại | Trạng thái | Ghi chú |
| :---: | :--- | :---: | :---: | :--- |
| 01 | [01_Boot_Flow_AM335x.md](./01_Boot_Flow_AM335x.md) | `theory` | `canonical` | Boot Flow 4 giai đoạn, SRAM, nút S2 (`SYSBOOT`) |
| 02 | [02_UBoot_Source_Anatomy.md](./02_UBoot_Source_Anatomy.md) | `theory` | `canonical` | Giải phẫu `board/ti/am335x/board.c`, `defconfig` |
| 03 | [03_Build_UBoot_And_SD_Manual.md](./03_Build_UBoot_And_SD_Manual.md) | `lab` | `legacy-manual` | Build thuần & tạo thẻ thủ công (Yocto dùng `.wic` ở Track 2) |
| 04 | [04_uEnv_And_UBoot_CLI.md](./04_uEnv_And_UBoot_CLI.md) | `theory` | `canonical` | `uEnv.txt` & từ điển lệnh `mmc`, `md`, `mw`, `fdt` |
| 05 | [05_UBoot_Overlays_And_Troubleshooting.md](./05_UBoot_Overlays_And_Troubleshooting.md) | `troubleshooting` | `canonical` | Repo mẫu BeagleBoard, Overlays, boot thủ công UART |
| 06 | [06_Custom_UBoot_Development.md](./06_Custom_UBoot_Development.md) | `theory` | `canonical` | Macro `U_BOOT_CMD`, Driver Model, patch U-Boot |

## Mã nguồn & Sơ đồ liên quan
- **Code Examples:** [02_uboot_custom_cmd_and_porting](../../code_examples/02_uboot_custom_cmd_and_porting), [06_sdcard_flasher_and_uart_scripts](../../code_examples/06_sdcard_flasher_and_uart_scripts)
- **Sơ đồ Draw.io:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio) (Các tab `01`, `02`, `05`, `06`)
- **Điều hướng:** [Master MOC (README.md)](../../README.md) | [Track 02: Yocto & Debug →](../02_Yocto_Build_And_Debug/00_Index.md)
