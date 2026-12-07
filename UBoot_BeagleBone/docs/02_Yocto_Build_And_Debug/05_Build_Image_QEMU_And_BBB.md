---
title: "05. Thực Hành Build Yocto Image (QEMU & BeagleBone Black)"
track: "02_Yocto_Build_And_Debug"
order: 5
type: "lab"
layer: "rootfs"
hardware_ready: true
status: "canonical"
code_examples: []
diagram_tabs:
  - "assets/UBoot_BeagleBone_Diagrams.drawio#13 - NĂM LOẠI IMAGE TIÊU CHUẨN CỦA POKY"
tags:
  - beaglebone
  - yocto
  - qemu
  - bitbake
  - wic
---

# 05. Thực Hành Build Yocto Image (QEMU & BeagleBone Black)

> [!info] Thông tin Lab
> - **Mục tiêu:** Cài đặt môi trường Ubuntu host, khởi tạo Poky Scarthgap, build & chạy thử QEMU ARM và chuyển `MACHINE = "beaglebone-yocto"` cho phần cứng thật.
> - **Phần cứng:** BeagleBone Black + MicroSD + UART (J1)
> - **Mã nguồn đi kèm:** _(Cấu hình trực tiếp trong bài)_
> - **Sơ đồ tham khảo:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)

---

## 1. Mục tiêu & Kiến trúc bài thực hành
1. Thiết lập máy tính Host đầy đủ các gói phụ thuộc chuẩn của Yocto Project (Poky **Scarthgap 5.0 LTS**).
2. Khởi tạo môi trường, cấu hình `local.conf` và build thành công `core-image-minimal` cho **QEMU ARM**.
3. Chạy mô phỏng hệ điều hành trên terminal bằng `runqemu`.
4. Chuyển `MACHINE = "beaglebone-yocto"` để build image `.wic` cho phần cứng thật BeagleBone Black.

---

## 2. Chuẩn bị trước khi chạy (Prerequisites)

- [ ] **Hệ điều hành Host**: Ubuntu 22.04 LTS hoặc 24.04 LTS (x86_64).
- [ ] **Ổ cứng trống**: Tối thiểu **60 GB - 100 GB** (SSD).
- [ ] **RAM**: Tối thiểu **8 GB** (khuyến nghị 16 GB hoặc bật Swap 8–16 GB).
- [ ] **CPU**: Khuyến nghị 4 cores / 8 threads trở lên.

### Cài đặt các gói phần mềm bắt buộc trên Ubuntu
Chạy lệnh sau trên terminal của máy tính Host:

```bash
sudo apt update
sudo apt install -y \
    gawk wget git diffstat unzip texinfo gcc build-essential \
    chrpath socat cpio python3 python3-pip python3-pexpect \
    xz-utils debianutils iputils-ping python3-git python3-jinja2 \
    libegl1 libsdl1.2-dev zstd lz4 file locales
```
*(Lưu ý: Trên các bản Ubuntu mới từ 24.04 / 26.04 trở đi, `liblz4-tool` được đổi thành `lz4`, và `libegl1-mesa` được thay bằng `libegl1`).*

Thiết lập chuẩn ký tự Locale UTF-8 (Yocto bắt buộc):
```bash
sudo locale-gen en_US.UTF-8
export LANG=en_US.UTF-8
```

---

## 3. Các bước thực hiện (Step-by-Step)

### Bước 1: Tải mã nguồn Poky (Nhánh LTS Scarthgap)

Tạo thư mục làm việc và clone mã nguồn Poky từ Git repository chính thức:

```bash
mkdir -p ~/yocto-lab
cd ~/yocto-lab

# Clone nhánh Long Term Support (LTS) Scarthgap (hỗ trợ tới năm 2028)
git clone -b scarthgap git://git.yoctoproject.org/poky
cd poky
```

---

### Bước 2: Khởi tạo môi trường Build (`oe-init-build-env`)

Để bắt đầu làm việc, bạn chạy lệnh `source`:

```bash
source oe-init-build-env build-qemuarm
```

### Script `oe-init-build-env` thực hiện những gì?
1. Đưa đường dẫn các công cụ của BitBake (`poky/bitbake/bin`) vào biến môi trường `$PATH` của shell.
2. Thiết lập biến `$BUILDDIR` trỏ vào thư mục `~/yocto-lab/poky/build-qemuarm`.
3. Tự động sinh ra 2 file cấu hình mẫu `conf/local.conf` và `conf/bblayers.conf` nếu thư mục này chưa có.
4. Chuyển dấu nhắc terminal vào thẳng thư mục `build-qemuarm/`.

---

### Bước 3: Cấu hình `conf/local.conf` cho máy ảo QEMU ARM

Mở file cấu hình bằng trình soạn thảo:
```bash
nano conf/local.conf
```

Chỉnh sửa hoặc xác nhận các thông số sau:

```ini
# 1. Chọn máy ảo mô phỏng ARM
MACHINE ??= "qemuarm"

# 2. Định dạng gói cài đặt tối ưu cho nhúng
PACKAGE_CLASSES ?= "package_ipk"

# 3. Kích hoạt đăng nhập root không mật khẩu và công cụ gỡ lỗi
EXTRA_IMAGE_FEATURES ?= "debug-tweaks tools-debug"

# 4. Tối ưu số luồng CPU (Giả sử máy bạn có 8 cores)
BB_NUMBER_THREADS = "8"
PARALLEL_MAKE = "-j 8"

# 5. Cấu hình thư mục cache tập trung (Tùy chọn nhưng rất khuyến khích)
DL_DIR ?= "${TOPDIR}/../downloads"
SSTATE_DIR ?= "${TOPDIR}/../sstate-cache"
```

Lưu file và thoát (`Ctrl+O`, `Enter`, `Ctrl+X`).

---

### Bước 4: Biên dịch Image (`bitbake core-image-minimal`)

Chạy lệnh BitBake để build hệ thống Linux tối giản:

```bash
bitbake core-image-minimal
```

### Quan sát màn hình tiến trình của BitBake:
```
Loading cache: 100% |#################################################################| Time: 0:00:01
Loaded 1820 entries from dependency cache.
Parsing recipes: 100% |###############################################################| Time: 0:00:25
Parsing of 925 .bb files complete (0 cached, 925 parsed). 1845 targets, 45 skipped.

NOTE: Resolving any missing task queue dependencies
NOTE: Executing Tasks
Currently 8 running tasks (241 of 3120)  8% |#####                                    |
0: glibc-2.39-r0 do_compile (pid 14205)
1: linux-yocto-6.6.21-r0 do_fetch (pid 14208)
...
```
- Lần build đầu tiên sẽ mất khoảng **25 - 45 phút** (tùy thuộc vào tốc độ mạng và CPU) vì BitBake phải build toàn bộ Toolchain, Glibc, Linux Kernel và RootFS.
- Khi màn hình hiện `NOTE: Tasks Summary: Attempted 3120 tasks of which 0 didn't need to be rerun and all succeeded.` $\rightarrow$ **Build thành công 100%!**

---

### Bước 5: Chuyển cấu hình sang phần cứng thật BeagleBone Black

Để build image xuất xưởng cho **BeagleBone Black** thay cho QEMU:
1. Mở file `conf/local.conf` và đổi biến `MACHINE`:
   ```ini
   MACHINE = "beaglebone-yocto"
   ```
2. Build lại image chuẩn (hoặc build bản `bbb-debug-image` tùy biến ở các bài sau):
   ```bash
   bitbake core-image-minimal
   ```
3. Kiểm tra ảnh `.wic` sinh ra trong `tmp/deploy/images/beaglebone-yocto/`.

> [!tip] Quy trình flash thẻ nhớ SD chuẩn cho BBB
> Để tránh trùng lặp lệnh flash và đảm bảo tách workspace đúng chuẩn (không đụng tới build khác), hãy xem hướng dẫn nạp `.wic` và đăng nhập UART chuẩn tại [08_BBB_Debug_Image_Handbook_And_Errors.md](./08_BBB_Debug_Image_Handbook_And_Errors.md).

---

## 4. Kiểm chứng đầu ra kỳ vọng (Verification trên QEMU)

Ngay sau khi build xong, bạn không cần có phần cứng thật mà có thể chạy thử nghiệm trực tiếp ngay trên terminal thông qua công cụ tích hợp **`runqemu`**:

```bash
runqemu qemuarm nographic
```
*(Tham số `nographic` chỉ định xuất toàn bộ giao diện màn hình ảo ra thẳng terminal hiện tại).*

### Màn hình khởi động thực tế:
```
Starting QEMU: qemu-system-arm -kernel ~/yocto-lab/poky/build-qemuarm/tmp/deploy/images/qemuarm/zImage ...

[    0.000000] Booting Linux on physical CPU 0x0
[    0.000000] Linux version 6.6.21-yocto-standard ...
[    1.450212] Serial: 8250/16550 driver, 4 ports, IRQ sharing disabled
[    2.102341] EXT4-fs (vda): mounted filesystem with ordered data mode.
[    2.450000] Starting syslogd/klogd: done

Poky (Yocto Project Reference Distro) 5.0 qemuarm /dev/ttyAMA0

qemuarm login: root
root@qemuarm:~# 
```

Bạn gõ lệnh đăng nhập là **`root`** (không cần nhập mật khẩu vì đã bật `debug-tweaks`).

### Khám phá hệ thống nhúng siêu nhỏ:
```bash
# Kiểm tra phiên bản nhân
uname -a

# Kiểm tra dung lượng RootFS (chỉ tiêu tốn khoảng 8MB - 12MB Flash!)
df -h

# Kiểm tra mức tiêu thụ RAM (chỉ chiếm khoảng 15MB - 20MB RAM!)
free -m
```

### Cách thoát khỏi QEMU:
Nhấn tổ hợp phím: **`Ctrl + A`**, sau đó thả tay ra và bấm phím **`X`**.

---

## 5. Troubleshooting (Lỗi thường gặp)

| Triệu chứng / Log lỗi | Nguyên nhân | Cách xử lý nhanh |
| :--- | :--- | :--- |
| `Please set a valid locale (en_US.UTF-8)` | Chưa cấu hình UTF-8 Locale trên host | Chạy `sudo locale-gen en_US.UTF-8 && export LANG=en_US.UTF-8` |
| OOM Killer giết `cc1` / `ld` khi compile | Quá nhiều luồng `PARALLEL_MAKE` so với RAM | Giảm `BB_NUMBER_THREADS` / `PARALLEL_MAKE` hoặc tăng Swap |
| Build chậm ở `systemtap` / `babeltrace` | Bật `tools-profile` trong `IMAGE_FEATURES` | Chỉ giữ `debug-tweaks tools-debug`; xem [08_BBB_Debug_Image_Handbook_And_Errors.md](./08_BBB_Debug_Image_Handbook_And_Errors.md) |

---

## Điều hướng
- **Bài trước:** [04. Quy Trình Thực Thi Tác Vụ Của BitBake (Task Execution Flow)](./04_BitBake_Task_Flow.md) | **Bài tiếp theo:** [06. Tạo Custom Layer, Viết Recipe Ứng Dụng & Custom Image](./06_Custom_Layer_Recipe_Image.md)
- **Mục lục Track:** [00_Index.md](./00_Index.md) | **Master MOC:** [README.md](../../README.md) | **Sơ đồ tổng hợp:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)
