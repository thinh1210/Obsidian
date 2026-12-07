---
title: "Track 02: Yocto Project, bbb-debug-image & Remote Debugging"
track: "02_Yocto_Build_And_Debug"
order: 0
type: "index"
layer: "fullstack"
hardware_ready: true
status: "canonical"
tags:
  - beaglebone
  - moc
  - yocto
  - debug
---

# Track 02: Yocto Project, `bbb-debug-image` & Remote Debugging

> [!abstract] Mục tiêu Track
> Gom liền mạch toàn bộ quy trình Yocto Project (Scarthgap LTS): từ kiến trúc Layer/BitBake $\rightarrow$ tạo Custom Layer & gói `.deb` $\rightarrow$ làm chủ bản build chuẩn `bbb-debug-image` & bảng lỗi 5 tầng $\rightarrow$ Remote Debug Userspace & Kernel bằng **Terminal GDB** và VS Code.

## Lộ trình đọc

| STT | Bài học | Loại | Trạng thái | Ghi chú |
| :---: | :--- | :---: | :---: | :--- |
| 01 | [01_Yocto_Architecture_Core.md](./01_Yocto_Architecture_Core.md) | `theory` | `canonical` | Poky, OpenEmbedded-Core, BitBake, `meta-*` |
| 02 | [02_Yocto_local_conf_bblayers.md](./02_Yocto_local_conf_bblayers.md) | `theory` | `canonical` | Giải phẫu `local.conf` & `bblayers.conf` |
| 03 | [03_Yocto_Standard_Images.md](./03_Yocto_Standard_Images.md) | `theory` | `canonical` | So sánh 5 image chuẩn của Poky |
| 04 | [04_BitBake_Task_Flow.md](./04_BitBake_Task_Flow.md) | `theory` | `canonical` | Vòng đời recipe `do_fetch` $\rightarrow$ `do_package` |
| 05 | [05_Build_Image_QEMU_And_BBB.md](./05_Build_Image_QEMU_And_BBB.md) | `lab` | `canonical` | Cài host Ubuntu, build & chạy thử QEMU + BBB |
| 06 | [06_Custom_Layer_Recipe_Image.md](./06_Custom_Layer_Recipe_Image.md) | `lab` | `canonical` | Tạo `meta-myproject`, recipe C, `.bbappend`, image |
| 07 | [07_Yocto_DEB_Packaging_RootFS.md](./07_Yocto_DEB_Packaging_RootFS.md) | `lab` | `canonical` | Đóng gói `.deb` & chèn vào Yocto RootFS |
| 08 | [08_BBB_Debug_Image_Handbook_And_Errors.md](./08_BBB_Debug_Image_Handbook_And_Errors.md) | `troubleshooting` | `canonical` | **Sổ tay chuẩn**: Lỗi 5 tầng, flash `.wic` & lệnh UART |
| 09 | [09_Remote_Debug_GDB_Terminal_And_VSCode.md](./09_Remote_Debug_GDB_Terminal_And_VSCode.md) | `lab` | `canonical` | Remote Debug: **Terminal GDB (`-tui`)**, VS Code & KGDB |

## Mã nguồn & Sơ đồ liên quan
- **Code Examples:** [07_vscode_remote_debugging](../../code_examples/07_vscode_remote_debugging), [08_yocto_deb_packaging](../../code_examples/08_yocto_deb_packaging), [06_sdcard_flasher_and_uart_scripts](../../code_examples/06_sdcard_flasher_and_uart_scripts)
- **Sơ đồ Draw.io:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio) (Các tab `11`, `13`, `14`, `30`, `31`)
- **Điều hướng:** [← Track 01: Boot & U-Boot](../01_Boot_And_UBoot/00_Index.md) | [Master MOC (README.md)](../../README.md) | [Track 03: Linux Kernel Bootlin →](../03_Linux_Kernel_Bootlin/00_Index.md)
