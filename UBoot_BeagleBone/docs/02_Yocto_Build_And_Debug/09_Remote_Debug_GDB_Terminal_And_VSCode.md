---
title: "09. Remote Debug BeagleBone Black Với Terminal GDB & VS Code"
track: "02_Yocto_Build_And_Debug"
order: 9
type: "lab"
layer: "debug"
hardware_ready: true
status: "canonical"
code_examples:
  - "code_examples/07_vscode_remote_debugging"
diagram_tabs:
  - "assets/UBoot_BeagleBone_Diagrams.drawio#31 - Kiến Trúc Tổng Quan Về Remote Debugging Trong Hệ..."
  - "assets/UBoot_BeagleBone_Diagrams.drawio#31 - Hướng Dẫn Debug Linux Kernel & Driver Bằng VS Code"
tags:
  - beaglebone
  - debug
  - gdb
  - gdbserver
  - kgdb
  - vscode
---

# 09. Remote Debug BeagleBone Black Với Terminal GDB & VS Code

> [!info] Thông tin Lab
> - **Mục tiêu:** Gỡ lỗi từ xa Userspace & Kernel trên `bbb-debug-image`: ưu tiên luồng **Terminal GDB (`gdbserver` + `arm-gdb-wrapper.sh -tui`)** gọn nhẹ không cần config IDE phức tạp, kèm cấu hình tùy chọn cho **VS Code**.
> - **Phần cứng:** BeagleBone Black + MicroSD + UART (J1) + Cáp USB RNDIS (`192.168.7.2`) hoặc LAN
> - **Mã nguồn đi kèm:** [`07_vscode_remote_debugging`](../../code_examples/07_vscode_remote_debugging)
> - **Sơ đồ tham khảo:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)

---

## 1. Mục tiêu & Kiến trúc bài thực hành

Khi phát triển phần mềm nhúng trên **BeagleBone Black (AM335x ARM Cortex-A8)**, dùng `printf()` rất khó bắt các lỗi bộ nhớ phức tạp (`segfault`, `memory leak`, `race condition`). Phương pháp tiêu chuẩn công nghiệp là **Remote Debugging**: bo mạch chỉ chạy `gdbserver` siêu nhẹ (~400 KB), còn toàn bộ symbol DWARF & mã nguồn được giải mã ở Host.

```mermaid
sequenceDiagram
    autonumber
    participant Dev as Lập trình viên (Terminal GDB / VS Code Host)
    participant HostGDB as arm-poky-linux-gnueabi-gdb (Host x86_64)
    participant Net as Mạng TCP / SSH (USB RNDIS 192.168.7.2)
    participant TargetServer as gdbserver (BeagleBone Black)
    participant TargetApp as hello_debug (Tiến trình ARM)

    Dev->>HostGDB: Đặt Breakpoint tại main()
    Note over Dev,HostGDB: Host giữ Source Code (.c) & File ELF đầy đủ DWARF Symbols
    HostGDB->>Net: Gửi lệnh GDB Remote Serial Protocol (RSP)
    Net->>TargetServer: Chuyển tiếp gói tin qua cổng 2345 hoặc SSH pipe
    TargetServer->>TargetApp: Chèn mã ngắt ptrace (trap instruction)
    TargetApp-->>TargetServer: Dừng tại Breakpoint (SIGTRAP)
    TargetServer-->>Net: Phản hồi trạng thái thanh ghi CPU & bộ nhớ
    Net-->>HostGDB: Giải mã địa chỉ thành dòng code nguồn tương ứng
    HostGDB-->>Dev: Dừng tại dòng code, hiển thị biến số & Call Stack
```

### Tại sao không chạy GDB trực tiếp trên BeagleBone Black?
1. **Tiết kiệm RAM bo mạch (512 MB)**: GDB nạp file ELF kèm `.debug_info` DWARF có thể ngốn hàng trăm MB tới >1 GB RAM, dễ bị Linux Kernel kích hoạt **OOM Killer**.
2. **Tách biệt dữ liệu**: Target chỉ chạy `gdbserver` (~400 KB); Host PC giữ toàn bộ `.c`, `.h`, sysroot `.debug` và giải mã symbol tức thời.

---

## 2. Chuẩn bị trước khi chạy (Prerequisites)

- [ ] BeagleBone Black đang chạy `bbb-debug-image` (có sẵn `gdbserver`, `dropbear`, `debug-tweaks`, `debugfs`).
- [ ] Host kết nối được BBB qua mạng (`ping 192.168.7.2` hoặc IP LAN) và/hoặc UART (`/dev/ttyUSB0`).
- [ ] Mã nguồn mẫu: [hello_debug.c](../../code_examples/07_vscode_remote_debugging/src/hello_debug.c).

### 2.1. Recipe Image: `bbb-debug-image.bb`
Recipe chuẩn tại [`meta-myproject/recipes-core/images/bbb-debug-image.bb`](file:///home/thinh/yocto-bbb/meta-myproject/recipes-core/images/bbb-debug-image.bb):

```bitbake
SUMMARY = "BeagleBone Black Linux & Hardware Diagnostics with Remote Debugging"
DESCRIPTION = "Target rootfs with gdbserver, dropbear SSH, debugfs, and diagnostic utilities."
LICENSE = "MIT"

inherit core-image

# 1. Các tính năng cốt lõi cho gỡ lỗi
IMAGE_FEATURES += "\
    debug-tweaks \
    tools-debug \
    dbg-pkgs \
    ssh-server-dropbear \
"

# 2. Các gói phần mềm tiện ích chẩn đoán và điều khiển phần cứng
IMAGE_INSTALL += "\
    packagegroup-core-boot \
    bash \
    bash-completion \
    dropbear \
    nano \
    htop \
    strace \
    gdbserver \
    devmem2 \
    libgpiod-tools \
    i2c-tools \
    trace-cmd \
    bbb-diag \
    bbb-mmio-kmod \
"

# 3. Tinh chỉnh hệ thống: Bash làm shell mặc định và tự động mount debugfs
ROOTFS_POSTPROCESS_COMMAND += "customize_debug_rootfs; "

customize_debug_rootfs() {
    # Thiết lập Bash làm shell mặc định cho user root
    sed -i 's|root:x:0:0:root:/home/root:/bin/sh|root:x:0:0:root:/home/root:/bin/bash|' ${IMAGE_ROOTFS}/etc/passwd

    # Tự động mount debugfs và tracefs trong /etc/fstab
    if ! grep -q "debugfs" ${IMAGE_ROOTFS}/etc/fstab; then
        echo "debugfs /sys/kernel/debug debugfs defaults 0 0" >> ${IMAGE_ROOTFS}/etc/fstab
    fi
    if ! grep -q "tracefs" ${IMAGE_ROOTFS}/etc/fstab; then
        echo "tracefs /sys/kernel/tracing tracefs defaults 0 0" >> ${IMAGE_ROOTFS}/etc/fstab
    fi
}
```

### 2.2. Build Image, Cross-GDB & Khắc phục lỗi thư viện trên Host

```bash
cd /home/thinh/yocto-bbb/
source poky/oe-init-build-env build

# Build target rootfs image & cross-GDB cho máy host x86_64
bitbake bbb-debug-image
bitbake gdb-cross-arm
```

Khi chạy trực tiếp `arm-poky-linux-gnueabi-gdb` ngoài BitBake, Yocto có thể báo thiếu `libtinfo.so.5` hoặc `libpython3.12.so.1.0`. Tạo script wrapper `arm-gdb-wrapper.sh`:

```bash
#!/bin/bash
# Wrapper script for Yocto's arm-poky-linux-gnueabi-gdb
YOCTO_SYSROOT_X86="/home/thinh/yocto-bbb/build/tmp/sysroots-components/x86_64"
export LD_LIBRARY_PATH="${YOCTO_SYSROOT_X86}/python3-native/usr/lib:${YOCTO_SYSROOT_X86}/ncurses-native/usr/lib:${LD_LIBRARY_PATH}"

GDB_BIN="${YOCTO_SYSROOT_X86}/gdb-cross-arm/usr/bin/arm-poky-linux-gnueabi/arm-poky-linux-gnueabi-gdb"

if [ -f "$GDB_BIN" ]; then
    exec "$GDB_BIN" "$@"
elif which gdb-multiarch >/dev/null 2>&1; then
    exec gdb-multiarch "$@"
else
    echo "Error: Không tìm thấy gdb-cross-arm hoặc gdb-multiarch!" >&2
    exit 1
fi
```

```bash
chmod +x arm-gdb-wrapper.sh
```

> [!TIP] Phương án thay thế cực nhanh trên Ubuntu
> Cài `sudo apt install -y gdb-multiarch` để debug ARM trực tiếp trên terminal mà không cần thiết lập `LD_LIBRARY_PATH`.

---

## 3. Các bước thực hiện (Step-by-Step)

### Phương án 1 (Khuyên dùng — Gọn nhẹ): Remote Debug bằng Terminal GDB (`-tui`)

Không cần cài extension hay viết file JSON cho IDE; toàn bộ thao tác build, deploy và debug diễn ra trong 2 cửa sổ terminal (hoặc 1 lệnh qua SSH).

#### Bước 1.1: Biên dịch & Chép binary có debug symbol sang BBB (trên Host)
```bash
cd /home/thinh/Obsidian/UBoot_BeagleBone/code_examples/07_vscode_remote_debugging
make clean && make          # Biên dịch với cờ -g -O0 để giữ nguyên biến & dòng code
make deploy TARGET_IP=192.168.7.2
```

#### Bước 1.2: Mở `gdbserver` trên Target & Kết nối GDB từ Host
**Cách A — Qua TCP Socket `:2345` (Tách 2 terminal rõ ràng):**
```bash
# [Terminal 1 - Trên BeagleBone Black qua UART/SSH]
gdbserver :2345 /home/root/hello_debug 5
```
```bash
# [Terminal 2 - Trên máy Host Ubuntu, bật chế độ TUI chia đôi màn hình code + lệnh]
./scripts/arm-gdb-wrapper.sh -tui ./hello_debug \
  -ex "set solib-search-path /home/thinh/yocto-bbb/build/tmp/work/cortexa8hf-neon-poky-linux-gnueabi/my-app/1.0/recipe-sysroot/lib:/home/thinh/yocto-bbb/build/tmp/work/cortexa8hf-neon-poky-linux-gnueabi/my-app/1.0/recipe-sysroot/usr/lib" \
  -ex "target remote 192.168.7.2:2345"
```

**Cách B — 1 Lệnh qua SSH Pipe (Không cần gõ `gdbserver` thủ công bên BBB):**
```bash
./scripts/arm-gdb-wrapper.sh -tui ./hello_debug \
  -ex "target remote | ssh -o StrictHostKeyChecking=no root@192.168.7.2 gdbserver --once - /home/root/hello_debug 5"
```

#### Bước 1.3: Bộ lệnh Terminal GDB thực chiến hàng ngày
| Lệnh GDB | Phím tắt (TUI) | Chức năng |
| :--- | :--- | :--- |
| `b main` / `b hello_debug.c:91` | - | Đặt Breakpoint tại hàm hoặc số dòng |
| `c` (`continue`) | - | Chạy tiếp cho đến Breakpoint kế tiếp |
| `n` (`next`) | - | Step Over (bước qua hàm) |
| `s` (`step`) | - | Step Into (nhảy vào bên trong hàm con) |
| `fin` (`finish`) | - | Step Out (thoát khỏi hàm hiện tại) |
| `p var` / `p *ptr` | - | In giá trị biến hoặc giải tham chiếu struct |
| `bt` (`backtrace`) | - | Xem toàn bộ Call Stack |
| `info locals` / `info reg` | - | Xem biến cục bộ & thanh ghi CPU ARM |
| `layout src` / `layout regs` | `Ctrl+X A` | Bật/tắt giao diện xem mã nguồn & thanh ghi trong terminal |

---

### Phương án 2 (Tùy chọn — GUI): Remote Debug bằng VS Code

Nếu muốn click chuột đặt breakpoint và xem cây biến trên giao diện đồ họa, thư mục [`code_examples/07_vscode_remote_debugging/.vscode/`](../../code_examples/07_vscode_remote_debugging/.vscode) đã cấu hình sẵn 3 file:

#### 2.1. Cấu hình [`.vscode/launch.json`](../../code_examples/07_vscode_remote_debugging/.vscode/launch.json)
```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "1. [1-Click Auto] Debug C/C++ on BeagleBone (SSH Pipe)",
            "type": "cppdbg",
            "request": "launch",
            "program": "${workspaceFolder}/hello_debug",
            "args": ["5"],
            "stopAtEntry": true,
            "cwd": "${workspaceFolder}",
            "environment": [],
            "externalConsole": false,
            "MIMode": "gdb",
            "miDebuggerPath": "${workspaceFolder}/scripts/arm-gdb-wrapper.sh",
            "preLaunchTask": "Build & Deploy to BeagleBone",
            "pipeTransport": {
                "pipeCwd": "${workspaceFolder}",
                "pipeProgram": "/usr/bin/ssh",
                "pipeArgs": [
                    "-o", "StrictHostKeyChecking=no",
                    "root@192.168.7.2"
                ],
                "debuggerPath": "gdbserver --once - /home/root/hello_debug"
            },
            "sourceFileMap": {
                "/home/root": "${workspaceFolder}",
                "/usr/src/debug": "${workspaceFolder}"
            },
            "setupCommands": [
                {
                    "description": "Bật hiển thị biến dạng Pretty Printing cho GDB",
                    "text": "-enable-pretty-printing",
                    "ignoreFailures": true
                },
                {
                    "description": "Tắt phân trang GDB",
                    "text": "set pagination off",
                    "ignoreFailures": true
                },
                {
                    "description": "Cấu hình đường dẫn Sysroot để nạp symbol thư viện liên kết động",
                    "text": "set solib-search-path /home/thinh/yocto-bbb/build/tmp/work/cortexa8hf-neon-poky-linux-gnueabi/my-app/1.0/recipe-sysroot/lib:/home/thinh/yocto-bbb/build/tmp/work/cortexa8hf-neon-poky-linux-gnueabi/my-app/1.0/recipe-sysroot/usr/lib",
                    "ignoreFailures": true
                }
            ]
        },
        {
            "name": "2. [Manual TCP] Debug C/C++ on BeagleBone (:2345)",
            "type": "cppdbg",
            "request": "launch",
            "program": "${workspaceFolder}/hello_debug",
            "args": [],
            "stopAtEntry": true,
            "cwd": "${workspaceFolder}",
            "environment": [],
            "externalConsole": false,
            "MIMode": "gdb",
            "miDebuggerPath": "${workspaceFolder}/scripts/arm-gdb-wrapper.sh",
            "miDebuggerServerAddress": "192.168.7.2:2345",
            "sourceFileMap": {
                "/home/root": "${workspaceFolder}",
                "/usr/src/debug": "${workspaceFolder}"
            },
            "setupCommands": [
                { "text": "-enable-pretty-printing", "ignoreFailures": true },
                { "text": "set pagination off", "ignoreFailures": true }
            ]
        }
    ]
}
```

#### 2.2. Cấu hình [`.vscode/tasks.json`](../../code_examples/07_vscode_remote_debugging/.vscode/tasks.json)
```json
{
    "version": "2.0.0",
    "tasks": [
        {
            "label": "Build ARM Binary (Debug)",
            "type": "shell",
            "command": "make clean && make",
            "options": { "cwd": "${workspaceFolder}" },
            "group": { "kind": "build", "isDefault": true },
            "problemMatcher": ["$gcc"]
        },
        {
            "label": "Kill Remote GDBServer & Old App",
            "type": "shell",
            "command": "ssh -o StrictHostKeyChecking=no root@192.168.7.2 'killall -9 gdbserver hello_debug 2>/dev/null || true'",
            "problemMatcher": []
        },
        {
            "label": "Deploy to BeagleBone",
            "type": "shell",
            "command": "make deploy TARGET_IP=192.168.7.2",
            "options": { "cwd": "${workspaceFolder}" },
            "dependsOn": ["Kill Remote GDBServer"],
            "problemMatcher": []
        },
        {
            "label": "Build & Deploy to BeagleBone",
            "dependsOrder": "sequence",
            "dependsOn": ["Build ARM Binary (Debug)", "Deploy to BeagleBone"],
            "problemMatcher": []
        }
    ]
}
```

#### 2.3. Cấu hình [`.vscode/c_cpp_properties.json`](../../code_examples/07_vscode_remote_debugging/.vscode/c_cpp_properties.json)
```json
{
    "configurations": [
        {
            "name": "BeagleBone Black (ARM Cortex-A8)",
            "includePath": [
                "${workspaceFolder}/**",
                "/home/thinh/yocto-bbb/build/tmp/work/cortexa8hf-neon-poky-linux-gnueabi/my-app/1.0/recipe-sysroot/usr/include/**"
            ],
            "defines": ["_DEBUG", "UNICODE", "_UNICODE", "__ARM_ARCH_7A__"],
            "compilerPath": "${workspaceFolder}/scripts/arm-gcc-wrapper.sh",
            "cStandard": "c11",
            "cppStandard": "c++17",
            "intelliSenseMode": "linux-gcc-arm"
        }
    ],
    "version": 4
}
```

Mở bằng lệnh `code /home/thinh/Obsidian/UBoot_BeagleBone/code_examples/07_vscode_remote_debugging`, đặt Breakpoint tại dòng `91` của [hello_debug.c](../../code_examples/07_vscode_remote_debugging/src/hello_debug.c), nhấn `Ctrl + Shift + D` -> chọn `1. [1-Click Auto]` -> nhấn `F5` (phím điều hướng: `F10` Step Over, `F11` Step Into, `Shift+F11` Step Out).

---

### Phương án 3: Debug Linux Kernel & Driver bằng KGDB (Qua UART Serial)

```mermaid
graph LR
    subgraph Host["Máy Chủ Host (Ubuntu)"]
        HostDbg["Terminal GDB / VS Code"]
        CrossGDB["arm-poky-linux-gnueabi-gdb"]
        Vmlinux["vmlinux (ELF Symbol Table)"]
        HostDbg --> CrossGDB
        CrossGDB --> Vmlinux
    end

    subgraph Channel["Kết Nối Vật Lý"]
        TTY["Cáp USB-to-UART (/dev/ttyUSB0)"]
    end

    subgraph Target["BeagleBone Black"]
        UART0["UART0 Console (115200 bps)"]
        KGDBOC["KGDB over Console (Kernel Subsystem)"]
        Driver["Custom Driver (bbb_mmio_kmod)"]
        UART0 --> KGDBOC
        KGDBOC --> Driver
    end

    CrossGDB <==> TTY <==> UART0
```

1. **Bật trong Kernel `.config` (`bitbake -c menuconfig virtual/kernel`):**
   ```ini
   CONFIG_KGDB=y
   CONFIG_KGDB_SERIAL_CONSOLE=y
   CONFIG_DEBUG_KERNEL=y
   CONFIG_DEBUG_INFO=y
   CONFIG_DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT=y
   CONFIG_FRAME_POINTER=y
   CONFIG_MAGIC_SYSRQ=y
   ```
2. **Kích hoạt KGDB trên BeagleBone Black** *(lưu ý trên Kernel 6.6 mainline dùng `ttyS0`, một số bản TI kernel dùng `ttyO0`)*:
   ```bash
   # Cách 1: Bootargs trong uEnv.txt
   bootargs=console=ttyS0,115200n8 root=/dev/mmcblk0p2 rw kgdboc=ttyS0,115200 kgdbwait

   # Cách 2: Kích hoạt nóng sau khi đã boot vào Linux shell
   echo ttyS0,115200 > /sys/module/kgdboc/parameters/kgdboc
   echo g > /proc/sysrq-trigger
   ```
3. **Kết nối trực tiếp từ Terminal GDB trên Host** *(nhớ đóng `screen`/`picocom` trước để giải phóng `/dev/ttyUSB0`)*:
   ```bash
   ./scripts/arm-gdb-wrapper.sh -tui /home/thinh/yocto-bbb/build/tmp/work/beaglebone_yocto-poky-linux-gnueabi/linux-yocto/6.6.21+git/linux-beaglebone_yocto-standard-build/vmlinux \
     -ex "set serial baud 115200" \
     -ex "set remotetimeout 10" \
     -ex "target remote /dev/ttyUSB0"
   ```
   *(Nếu muốn dùng qua VS Code, thêm cấu hình `miDebuggerServerAddress: "/dev/ttyUSB0"` cùng `setupCommands` `set serial baud 115200` vào `launch.json`).*

---

## 4. Kiểm chứng đầu ra kỳ vọng (Verification)

1. **Kiểm tra kết nối mạng USB RNDIS & SSH trước khi debug:**
   ```bash
   ping -c 2 192.168.7.2
   ssh root@192.168.7.2 "uname -a && which gdbserver"
   ```
   Kỳ vọng trả về kernel Linux `6.6.x` của `beaglebone-yocto` và đường dẫn `/usr/bin/gdbserver`.
2. **Khi `gdbserver` hoặc Terminal GDB kết nối thành công:**
   - Trên BBB xuất hiện: `Listening on port 2345` -> `Remote debugging from host 192.168.7.x`.
   - Trên Host Terminal GDB (`-tui`) hiển thị cửa sổ code C tại `main()` của `hello_debug.c` và dấu nhắc `(gdb) ` sẵn sàng nhận lệnh `b`, `n`, `p`.

---

## 5. Troubleshooting (Lỗi thường gặp)

### So sánh nhanh các chế độ gỡ lỗi

| Tiêu chí | Terminal GDB (`-tui` + SSH/TCP) | VS Code 1-Click Auto (SSH Pipe) | KGDB Serial (`/dev/ttyUSB0`) |
| :--- | :--- | :--- | :--- |
| **Phạm vi gỡ lỗi** | User-space C/C++ | User-space C/C++ | Linux Kernel & Kernel Module |
| **Độ phức tạp config** | **Tối thiểu** (1 dòng lệnh, không cần JSON/IDE) | Cần `.vscode/launch.json` & `tasks.json` | Cần bật `CONFIG_KGDB` & nhả cổng UART |
| **Tốc độ** | Rất nhanh (Ethernet / USB RNDIS) | Rất nhanh (Ethernet / USB RNDIS) | Trung bình (`115200 bps`) |
| **Phù hợp khi** | Debug nhanh hàng ngày qua terminal | Muốn click chuột GUI xem nhiều tab Watch/Stack | Debug driver (`bbb_mmio_kmod`), Kernel Oops/Hang |

| Triệu chứng / Log lỗi | Nguyên nhân | Cách xử lý nhanh |
| :--- | :--- | :--- |
| `error while loading shared libraries: libtinfo.so.5 / libpython3.12.so.1.0` | Chạy `arm-poky-linux-gnueabi-gdb` trần ngoài BitBake | Dùng `./scripts/arm-gdb-wrapper.sh` hoặc `gdb-multiarch` |
| Breakpoint bị bỏ qua hoặc biến hiện `<optimized out>` | Biên dịch thiếu `-g` hoặc đang bật `-O2` | Sửa `CFLAGS` thành `-g -O0` trong `Makefile` |
| `target remote /dev/ttyUSB0` báo `Device or resource busy` | `picocom`/`screen` vẫn đang giữ cổng UART | Thoát `picocom`/`screen` ngay sau khi gõ `echo g > /proc/sysrq-trigger` |

---

## 6. Điều hướng
- **Bài trước:** [08. Cẩm Nang `bbb-debug-image` & Tổng Hợp Lỗi 5 Tầng BBB](./08_BBB_Debug_Image_Handbook_And_Errors.md) | **Bài tiếp theo:** _(Cuối Track)_
- **Mục lục Track:** [00_Index.md](./00_Index.md) | **Master MOC:** [README.md](../../README.md) | **Sơ đồ tổng hợp:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)
