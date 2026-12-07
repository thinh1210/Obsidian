---
title: "Track 03: Linux Kernel & Driver Development (Bootlin)"
track: "03_Linux_Kernel_Bootlin"
order: 0
type: "index"
layer: "kernel"
hardware_ready: true
status: "canonical"
tags:
  - beaglebone
  - moc
  - linux-kernel
  - bootlin
---

# Track 03: Linux Kernel & Driver Development (Giáo Trình Bootlin)

> [!abstract] Mục tiêu Track
> Hệ thống hóa 12 bài giảng Linux Kernel & Device Driver của Bootlin, gắn cờ rõ bài nào **chạy thực hành trực tiếp được trên phần cứng BBB + SD + UART hiện có** (`hardware_ready: true`) và bài nào là lý thuyết / tham khảo ngoại vi ngoài (`hardware_ready: false`).

## Lộ trình đọc

| STT | Bài học | Phần cứng BBB | Trạng thái | Ghi chú |
| :---: | :--- | :---: | :---: | :--- |
| 01 | [01_Linux_Kernel_Introduction.md](./01_Linux_Kernel_Introduction.md) | Lý thuyết | `reference` | User space vs Kernel space, System Call |
| 02 | [02_Linux_Kernel_Sources.md](./02_Linux_Kernel_Sources.md) | Lý thuyết | `reference` | Cấu trúc cây nguồn Linux & vòng đời LTS |
| 03 | [03_Kernel_Config_Build_Boot.md](./03_Kernel_Config_Build_Boot.md) | Lý thuyết (QEMU ARM64) | `reference` | Kconfig, cross-build, `insmod`/`modprobe` |
| 04 | [04_Developing_Kernel_Modules.md](./04_Developing_Kernel_Modules.md) | **Chạy được trên BBB** | `canonical` | Out-of-tree LKM, `__init`/`__exit`, `Kbuild` |
| 05 | [05_Hardware_Description_Device_Tree.md](./05_Hardware_Description_Device_Tree.md) | **Chạy được trên BBB** | `canonical` | `.dts`/`.dtsi` AM335x, Pinmux `pinctrl`, `dtc` |
| 06 | [06_Device_Driver_Model.md](./06_Device_Driver_Model.md) | Lý thuyết | `reference` | Bus/Device/Driver, `of_device_id`, `probe()` |
| 07 | [07_Kernel_Frameworks_Char_Drivers.md](./07_Kernel_Frameworks_Char_Drivers.md) | Lý thuyết (Cần Wii Nunchuk) | `reference` | Char Driver `file_operations`, Input Subsystem |
| 08 | [08_Memory_Management_IO_Memory.md](./08_Memory_Management_IO_Memory.md) | **Chạy được trên BBB** | `canonical` | `kmalloc`, `ioremap()`, `ioread32()`/`iowrite32()` |
| 09 | [09_Clock_Power_Misc_Subsystem.md](./09_Clock_Power_Misc_Subsystem.md) | Lý thuyết | `reference` | Common Clock Framework, Runtime PM, `miscdevice` |
| 10 | [10_Processes_Interrupts_Concurrency.md](./10_Processes_Interrupts_Concurrency.md) | **Chạy được trên BBB** | `canonical` | Threaded IRQ, Wait Queue, `spinlock` vs `mutex` |
| 11 | [11_Direct_Memory_Access_DMA.md](./11_Direct_Memory_Access_DMA.md) | Lý thuyết | `reference` | Coherent vs Streaming DMA, Cache coherency |
| 12 | [12_Kernel_Debugging_Useful_APIs.md](./12_Kernel_Debugging_Useful_APIs.md) | **Chạy được trên BBB** | `canonical` | `debugfs`, `ftrace`, giải mã Oops, KGDB, `container_of` |

## Tài liệu gốc & Sơ đồ liên quan
- **Slides gốc:** [linux-kernel-slides.pdf](../../assets/linux-kernel-slides.pdf) | [extracted_slides.txt](../../assets/extracted_slides.txt)
- **Code Examples:** [04_linux_kernel_module_mmio](../../code_examples/04_linux_kernel_module_mmio), [07_vscode_remote_debugging](../../code_examples/07_vscode_remote_debugging)
- **Sơ đồ Draw.io:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio) (Các tab `17` đến `28`)
- **Điều hướng:** [← Track 02: Yocto & Debug](../02_Yocto_Build_And_Debug/00_Index.md) | [Master MOC (README.md)](../../README.md) | [Track 04: Hands-on Labs →](../04_HandsOn_Labs/00_Index.md)
