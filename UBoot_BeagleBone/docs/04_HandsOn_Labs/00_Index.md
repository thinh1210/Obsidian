---
title: "Track 04: Thực Hành Toàn Diện Trên Phần Cứng BBB"
track: "04_HandsOn_Labs"
order: 0
type: "index"
layer: "fullstack"
hardware_ready: true
status: "canonical"
tags:
  - beaglebone
  - moc
  - labs
---

# Track 04: Thực Hành Toàn Diện Trên Phần Cứng BBB + SD + UART

> [!abstract] Mục tiêu Track
> Chạy kiểm chứng 100% trên đúng phần cứng bạn đang có (**BeagleBone Black + MicroSD + UART J1**) từ Userspace C (`bbb_diag`), Custom U-Boot Command (`bbb_hwinfo`) cho tới Kernel Module MMIO, Falcon Mode (`< 2s`) và nhân thời gian thực PRU0 200MHz (`RPMsg`).

## Danh sách Lab

| STT | Bài thực hành | Thư mục code liên kết | Nội dung cốt lõi |
| :---: | :--- | :--- | :--- |
| 01 | [01_Lab_Part1_Userspace_And_UBoot_CLI.md](./01_Lab_Part1_Userspace_And_UBoot_CLI.md) | [01_userspace_c_diag](../../code_examples/01_userspace_c_diag), [02_uboot_custom_cmd_and_porting](../../code_examples/02_uboot_custom_cmd_and_porting), [06_sdcard_flasher_and_uart_scripts](../../code_examples/06_sdcard_flasher_and_uart_scripts) | Đấu UART J1, `bbb_diag` (MMIO + I2C0 EEPROM + LED), `bbb_hwinfo` & script tạo SD |
| 02 | [02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md](./02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md) | [03_falcon_mode_fastboot](../../code_examples/03_falcon_mode_fastboot), [04_linux_kernel_module_mmio](../../code_examples/04_linux_kernel_module_mmio), [05_pru_realtime_rpmsg](../../code_examples/05_pru_realtime_rpmsg) | Driver `/proc/bbb_mmio`, Falcon Mode `spl export fdt`, Bypass EEPROM, PRU RPMsg |

## Điều hướng
- [← Track 03: Linux Kernel Bootlin](../03_Linux_Kernel_Bootlin/00_Index.md) | [Master MOC (README.md)](../../README.md) | [Track 99: Ý Tưởng & Tham Khảo →](../99_Ideas_And_Reference/00_Index.md)
