# BeagleBone Black, U-Boot, Yocto & Linux Kernel — Master MOC

> [!tip] Lộ trình thực chiến nhanh (Dành cho bộ phần cứng hiện có: **BBB + MicroSD + UART J1**)
> 1. **Hiểu kiến trúc Boot & Nạp ảnh Yocto chuẩn:** [Track 01: Boot Flow AM335x](./docs/01_Boot_And_UBoot/01_Boot_Flow_AM335x.md) $\rightarrow$ [Sổ tay `bbb-debug-image` & Lỗi 5 tầng](./docs/02_Yocto_Build_And_Debug/08_BBB_Debug_Image_Handbook_And_Errors.md)
> 2. **Debug nhanh bằng Terminal GDB (`-tui`) / VS Code:** [Remote Debug GDB & VS Code](./docs/02_Yocto_Build_And_Debug/09_Remote_Debug_GDB_Terminal_And_VSCode.md)
> 3. **Chạy Lab phần cứng thực tế:** [Lab Phần 1 (Userspace & U-Boot)](./docs/04_HandsOn_Labs/01_Lab_Part1_Userspace_And_UBoot_CLI.md) $\rightarrow$ [Lab Phần 2 (Kernel MMIO, Falcon & PRU)](./docs/04_HandsOn_Labs/02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md)

---

## 1. Kiến trúc tổng thể thư mục (5 Tracks + Code + Assets)

| Track | Thư mục | Mục lục | Số bài | Trọng tâm |
| :---: | :--- | :--- | :---: | :--- |
| **01** | `docs/01_Boot_And_UBoot/` | [00_Index.md](./docs/01_Boot_And_UBoot/00_Index.md) | 6 | AM335x ROM/SPL/U-Boot, `uEnv.txt`, Overlays, Custom `U_BOOT_CMD` |
| **02** | `docs/02_Yocto_Build_And_Debug/` | [00_Index.md](./docs/02_Yocto_Build_And_Debug/00_Index.md) | 9 | Poky/BitBake, Custom Layer, DEB Packaging, `bbb-debug-image`, GDB Terminal/VS Code |
| **03** | `docs/03_Linux_Kernel_Bootlin/` | [00_Index.md](./docs/03_Linux_Kernel_Bootlin/00_Index.md) | 12 | 12 bài Bootlin Linux Kernel & Driver (đã gắn thẻ `hardware_ready`) |
| **04** | `docs/04_HandsOn_Labs/` | [00_Index.md](./docs/04_HandsOn_Labs/00_Index.md) | 2 | Thực hành BBB + MicroSD + UART từ C Userspace đến Kernel & PRU |
| **99** | `docs/99_Ideas_And_Reference/` | [00_Index.md](./docs/99_Ideas_And_Reference/00_Index.md) | 2 | Khảo sát ứng dụng công nghiệp & Ý tưởng DIY/Home Lab |

---

## 2. Bản đồ toàn bộ 31 bài học theo từng Track

### Track 01 — Bootloader & Phần cứng AM335x ([00_Index.md](./docs/01_Boot_And_UBoot/00_Index.md))
1. [01_Boot_Flow_AM335x.md](./docs/01_Boot_And_UBoot/01_Boot_Flow_AM335x.md) — Chuỗi boot 4 giai đoạn ROM $\rightarrow$ SPL $\rightarrow$ U-Boot $\rightarrow$ Kernel
2. [02_UBoot_Source_Anatomy.md](./docs/01_Boot_And_UBoot/02_UBoot_Source_Anatomy.md) — Giải phẫu mã nguồn Das U-Boot & `am335x_evm`
3. [03_Build_UBoot_And_SD_Manual.md](./docs/01_Boot_And_UBoot/03_Build_UBoot_And_SD_Manual.md) — *(Manual/Legacy)* Build U-Boot thuần & tạo thẻ thủ công
4. [04_uEnv_And_UBoot_CLI.md](./docs/01_Boot_And_UBoot/04_uEnv_And_UBoot_CLI.md) — Kịch bản `uEnv.txt` & Từ điển lệnh U-Boot CLI
5. [05_UBoot_Overlays_And_Troubleshooting.md](./docs/01_Boot_And_UBoot/05_UBoot_Overlays_And_Troubleshooting.md) — Capes Overlays, Boot thủ công UART & Lỗi U-Boot
6. [06_Custom_UBoot_Development.md](./docs/01_Boot_And_UBoot/06_Custom_UBoot_Development.md) — Viết lệnh `U_BOOT_CMD`, Driver Model & Patch trong Yocto

### Track 02 — Yocto Project, `bbb-debug-image` & Debugging ([00_Index.md](./docs/02_Yocto_Build_And_Debug/00_Index.md))
1. [01_Yocto_Architecture_Core.md](./docs/02_Yocto_Build_And_Debug/01_Yocto_Architecture_Core.md) — Kiến trúc Poky, OE-Core, BitBake & `meta-*` Layers
2. [02_Yocto_local_conf_bblayers.md](./docs/02_Yocto_Build_And_Debug/02_Yocto_local_conf_bblayers.md) — Giải phẫu `local.conf` & `bblayers.conf`
3. [03_Yocto_Standard_Images.md](./docs/02_Yocto_Build_And_Debug/03_Yocto_Standard_Images.md) — So sánh các Image tiêu chuẩn của Poky
4. [04_BitBake_Task_Flow.md](./docs/02_Yocto_Build_And_Debug/04_BitBake_Task_Flow.md) — Quy trình `do_fetch` $\rightarrow$ `do_rootfs`
5. [05_Build_Image_QEMU_And_BBB.md](./docs/02_Yocto_Build_And_Debug/05_Build_Image_QEMU_And_BBB.md) — Thực hành build & chạy QEMU / BeagleBone Black
6. [06_Custom_Layer_Recipe_Image.md](./docs/02_Yocto_Build_And_Debug/06_Custom_Layer_Recipe_Image.md) — Tạo Custom Layer, Recipe `.bb` & `.bbappend`
7. [07_Yocto_DEB_Packaging_RootFS.md](./docs/02_Yocto_Build_And_Debug/07_Yocto_DEB_Packaging_RootFS.md) — Đóng gói `.deb` & Chèn vào RootFS Image
8. [08_BBB_Debug_Image_Handbook_And_Errors.md](./docs/02_Yocto_Build_And_Debug/08_BBB_Debug_Image_Handbook_And_Errors.md) — **Sổ tay chuẩn `bbb-debug-image`**, Flash `.wic` & Lỗi 5 tầng
9. [09_Remote_Debug_GDB_Terminal_And_VSCode.md](./docs/02_Yocto_Build_And_Debug/09_Remote_Debug_GDB_Terminal_And_VSCode.md) — Remote Debug với **Terminal GDB (`-tui`)**, VS Code & KGDB

### Track 03 — Linux Kernel & Drivers (Bootlin 12 Bài) ([00_Index.md](./docs/03_Linux_Kernel_Bootlin/00_Index.md))
- **Chạy thực hành ngay trên BBB (`hardware_ready: true`):**
  - [04_Developing_Kernel_Modules.md](./docs/03_Linux_Kernel_Bootlin/04_Developing_Kernel_Modules.md)
  - [05_Hardware_Description_Device_Tree.md](./docs/03_Linux_Kernel_Bootlin/05_Hardware_Description_Device_Tree.md)
  - [08_Memory_Management_IO_Memory.md](./docs/03_Linux_Kernel_Bootlin/08_Memory_Management_IO_Memory.md)
  - [10_Processes_Interrupts_Concurrency.md](./docs/03_Linux_Kernel_Bootlin/10_Processes_Interrupts_Concurrency.md)
  - [12_Kernel_Debugging_Useful_APIs.md](./docs/03_Linux_Kernel_Bootlin/12_Kernel_Debugging_Useful_APIs.md)
- **Lý thuyết nền tảng / Cần ngoại vi ngoài (`hardware_ready: false`):**
  - [01_Linux_Kernel_Introduction.md](./docs/03_Linux_Kernel_Bootlin/01_Linux_Kernel_Introduction.md), [02_Linux_Kernel_Sources.md](./docs/03_Linux_Kernel_Bootlin/02_Linux_Kernel_Sources.md), [03_Kernel_Config_Build_Boot.md](./docs/03_Linux_Kernel_Bootlin/03_Kernel_Config_Build_Boot.md), [06_Device_Driver_Model.md](./docs/03_Linux_Kernel_Bootlin/06_Device_Driver_Model.md), [07_Kernel_Frameworks_Char_Drivers.md](./docs/03_Linux_Kernel_Bootlin/07_Kernel_Frameworks_Char_Drivers.md), [09_Clock_Power_Misc_Subsystem.md](./docs/03_Linux_Kernel_Bootlin/09_Clock_Power_Misc_Subsystem.md), [11_Direct_Memory_Access_DMA.md](./docs/03_Linux_Kernel_Bootlin/11_Direct_Memory_Access_DMA.md)

### Track 04 — Hands-on Labs ([00_Index.md](./docs/04_HandsOn_Labs/00_Index.md))
1. [01_Lab_Part1_Userspace_And_UBoot_CLI.md](./docs/04_HandsOn_Labs/01_Lab_Part1_Userspace_And_UBoot_CLI.md) — UART J1, `bbb_diag` (MMIO + I2C0 EEPROM), Custom `bbb_hwinfo` & SD Script
2. [02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md](./docs/04_HandsOn_Labs/02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md) — `bbb_mmio_kmod`, Falcon Mode `< 2s`, Bypass EEPROM Patch & PRU RPMsg

### Track 99 — Ý tưởng & Tài liệu tham khảo ([00_Index.md](./docs/99_Ideas_And_Reference/00_Index.md))
1. [01_Industrial_Applications_Survey.md](./docs/99_Ideas_And_Reference/01_Industrial_Applications_Survey.md) — Hệ sinh thái công nghiệp & SCADA/EtherCAT
2. [02_Maker_DIY_HomeLab_Ideas.md](./docs/99_Ideas_And_Reference/02_Maker_DIY_HomeLab_Ideas.md) — Ý tưởng Maker, DIY & Home Lab

---

## 3. Kho Mã Nguồn Thực Hành (`code_examples/`)

| STT | Thư mục | Nội dung chính | Bài hướng dẫn liên quan |
| :---: | :--- | :--- | :--- |
| 01 | [01_userspace_c_diag](./code_examples/01_userspace_c_diag) | Chương trình C `/dev/mem` + I2C0 EEPROM + LED `USR0..3` | [Lab Phần 1](./docs/04_HandsOn_Labs/01_Lab_Part1_Userspace_And_UBoot_CLI.md) |
| 02 | [02_uboot_custom_cmd_and_porting](./code_examples/02_uboot_custom_cmd_and_porting) | Lệnh `cmd_bbb_hwinfo.c`, `uEnv.txt` & patch bypass EEPROM | [Lab Phần 1](./docs/04_HandsOn_Labs/01_Lab_Part1_Userspace_And_UBoot_CLI.md) |
| 03 | [03_falcon_mode_fastboot](./code_examples/03_falcon_mode_fastboot) | Kconfig & lệnh UART cho U-Boot Falcon Mode `< 2s` | [Lab Phần 2](./docs/04_HandsOn_Labs/02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md) |
| 04 | [04_linux_kernel_module_mmio](./code_examples/04_linux_kernel_module_mmio) | Driver LKM `bbb_mmio_kmod.c` + `/proc/bbb_mmio` | [Lab Phần 2](./docs/04_HandsOn_Labs/02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md) |
| 05 | [05_pru_realtime_rpmsg](./code_examples/05_pru_realtime_rpmsg) | Firmware C PRU0 200MHz & test `/dev/rpmsg_pru30` | [Lab Phần 2](./docs/04_HandsOn_Labs/02_Lab_Part2_Kernel_MMIO_Falcon_PRU.md) |
| 06 | [06_sdcard_flasher_and_uart_scripts](./code_examples/06_sdcard_flasher_and_uart_scripts) | Script `prepare_bbb_sdcard.sh` flash `.wic` / manual SD | [Sổ tay `bbb-debug-image`](./docs/02_Yocto_Build_And_Debug/08_BBB_Debug_Image_Handbook_And_Errors.md) |
| 07 | [07_vscode_remote_debugging](./code_examples/07_vscode_remote_debugging) | `hello_debug.c`, `arm-gdb-wrapper.sh` & `.vscode/` | [Remote Debug GDB & VS Code](./docs/02_Yocto_Build_And_Debug/09_Remote_Debug_GDB_Terminal_And_VSCode.md) |
| 08 | [08_yocto_deb_packaging](./code_examples/08_yocto_deb_packaging) | Đóng gói `.deb` và nhúng vào Yocto RootFS | [Đóng Gói DEB & RootFS](./docs/02_Yocto_Build_And_Debug/07_Yocto_DEB_Packaging_RootFS.md) |

---

## 4. Templates & Tài Nguyên (`_templates/`, `assets/`)
- **Templates viết bài mới:**
  - [tpl_theory_note.md](./_templates/tpl_theory_note.md) — Khung chuẩn cho bài Lý thuyết / Kiến trúc
  - [tpl_lab_note.md](./_templates/tpl_lab_note.md) — Khung chuẩn cho bài Thực hành / Lab / Debug
- **Tài nguyên đính kèm (`assets/`):**
  - [UBoot_BeagleBone_Diagrams.drawio](./assets/UBoot_BeagleBone_Diagrams.drawio) — Tổng hợp 47 sơ đồ kiến trúc
  - [linux-kernel-slides.pdf](./assets/linux-kernel-slides.pdf) — Bộ slide Bootlin Linux Kernel (bản PDF gốc)
  - [extracted_slides.txt](./assets/extracted_slides.txt) — Text trích xuất từ bộ slide Bootlin
