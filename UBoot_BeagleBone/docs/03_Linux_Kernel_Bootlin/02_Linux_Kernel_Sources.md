---
title: "02. Linux Kernel Sources & Source Code Anatomy"
track: "03_Linux_Kernel_Bootlin"
order: 2
type: "theory"
layer: "kernel"
hardware_ready: false
status: "reference"
code_examples: []
diagram_tabs:
  - "assets/UBoot_BeagleBone_Diagrams.drawio#18 - Quy Trình Merge Window & Release Candidates (Sli..."
  - "assets/UBoot_BeagleBone_Diagrams.drawio#18 - Ví dụ 3 (Mermaid): Vì sao driver out-of-tree dễ..."
tags:
  - beaglebone
  - linux-kernel
  - bootlin
  - kernel-sources
---

# 02. Linux Kernel Sources & Source Code Anatomy

> [!abstract] Tóm tắt nhanh & Mục tiêu
> - **Nội dung chính:** Cấu trúc thư mục cây mã nguồn Linux (`arch/`, `drivers/`, `include/`), vòng đời phát hành LTS/Mainline và hạn chế của driver out-of-tree.
> - **Tiên quyết:** [01_Linux_Kernel_Introduction.md](./01_Linux_Kernel_Introduction.md) | **Thực hành liên quan:** [04_Developing_Kernel_Modules.md](./04_Developing_Kernel_Modules.md)
> - **Phạm vi phần cứng:** Bài lý thuyết / tham khảo (có thể nhắc tới ngoại vi ngoài như I2C Wii Nunchuk hoặc QEMU ARM64 chưa có sẵn trên kit BBB hiện tại).

---

Tài liệu này hệ thống hóa toàn bộ kiến thức từ **Slide 23 đến Slide 48** của khóa học Bootlin Linux Kernel, bao gồm quy trình phát triển kernel, phân tích cấu trúc cây thư mục mã nguồn, giới hạn lập trình Kernel Space (No libc, Fixed Stack), nguyên tắc GPLv2/ABI, User-space Drivers, bài thực hành Practical Lab 2 và bộ bài tập ôn tập.

---

## 🔄 1. Mô Hình Phát Triển & Chu Kỳ Phát Hành Kernel

### 1.1 Quy Trình Merge Window & Release Candidates (Slide 23-28)
Mã nguồn chính thức của Linux Kernel (Mainline Kernel) được Linus Torvalds duy trì tại [git.kernel.org](https://git.kernel.org). Mỗi phiên bản chính (ví dụ: `v6.10`, `v6.11`) được phát hành sau chu kỳ khoảng **9-10 tuần**:

```mermaid
flowchart LR
    MW["1. Merge Window (2 tuần)<br/>• Linus mở tiếp nhận tính năng mới<br/>• Gộp branch từ Subsystem Maintainers<br/>• Kết thúc bằng vX.Y-rc1"] --> RC["2. Bug Fixing & Stabilization (6-9 tuần)<br/>• Phát hành vX.Y-rc2 → rc7/rc8<br/>• Cấm thêm tính năng mới<br/>• Chỉ sửa Bug & Regression"]
    RC --> REL["3. Official Release (vX.Y)<br/>• Phát hành bản ổn định chính thức<br/>• Mở Merge Window cho vX.(Y+1)"]
```

### 1.2 Nhánh Stable & LTS (Long Term Support) (Slide 29-32)
* **Mainline**: Tệp mã nguồn mới nhất trên máy chủ của Linus Torvalds.
* **Stable Releases**: Sau khi phiên bản vX.Y ra đời, Greg Kroah-Hartman và đội ngũ tiếp tục bảo trì các bản vá lỗi khẩn cấp (Security Patches) dưới dạng `vX.Y.1`, `vX.Y.2`.
* **LTS (Long Term Support)**: Mỗi năm có một phiên bản Kernel được chọn làm LTS (ví dụ: 5.10, 5.15, 6.1, 6.6). Bản LTS được bảo trì cập nhật bản vá bảo trì từ **2 đến 6 năm**, là nền tảng bắt buộc cho Android, thiết bị nhúng IoT, ô tô và hạ tầng Cloud.

---

## 📂 2. Phân Tích Cấu Trúc Cây Thư Mục Mã Nguồn Kernel (Slide 34-38)

Tệp mã nguồn Linux Kernel chứa hàng chục triệu dòng lệnh C và Assembly. Thư mục gốc được chia thành các phần chuyên biệt:

```text
linux/
├── arch/                  # Mã nguồn phụ thuộc kiến trúc phần cứng CPU
│   ├── arm/               # ARM 32-bit (v7, BeagleBone, Raspberry Pi 1/2)
│   ├── arm64/             # ARM 64-bit (v8/v9, Raspberry Pi 3/4/5, Apple Silicon)
│   │   └── boot/dts/      # Các tệp mô tả phần cứng Device Tree (.dts, .dtsi)
│   └── x86/               # Intel/AMD 32-bit và 64-bit
├── block/                 # Tầng điều khiển thiết bị khối (Block I/O Schedulers, NVMe/SATA core)
├── crypto/                # Thư viện mã hóa phần cứng & phần mềm (AES, SHA, RSA)
├── drivers/               # Thư mục LỚN NHẤT chứa mã nguồn Driver của thiết bị
│   ├── char/              # Driver ký tự (Character devices)
│   ├── gpio/              # Subsystem điều khiển chân GPIO
│   ├── i2c/               # Controller và thiết bị bus I2C
│   ├── net/               # Card mạng (Ethernet, Wi-Fi, CAN bus)
│   └── usb/               # USB Host, Gadget và Controller drivers
├── fs/                    # Mã nguồn các hệ thống tệp (ext4, btrfs, vfat, sysfs, proc, nfs)
├── include/               # Tệp Header (.h) của toàn bộ Kernel
│   ├── linux/             # Header nội bộ Kernel (#include <linux/module.h>)
│   └── uapi/              # Header giao tiếp với User Space (#include <uapi/linux/i2c.h>)
├── init/                  # Mã nguồn khởi tạo Kernel (main.c -> hàm start_kernel())
├── kernel/                # Bộ não trung tâm: Scheduler, Signals, Locking, Modules, Timekeeping
├── mm/                    # Trình quản lý bộ nhớ (Memory Management): Paging, Buddy, SLUB Allocator
├── net/                   # Chồng giao thức mạng (TCP/IP stack, IPv6, Netfilter, Bluetooth)
├── scripts/               # Tiện ích biên dịch, checkpatch.pl, kconfig parser
└── tools/                 # Tiện ích dòng lệnh đi kèm (perf, bpf, iio)
```

---

## ⚖️ 3. Quy Tắc Giao Diện API/ABI & Giấy Phép GPLv2

### 3.1 Kernel API vs User Space API/ABI (Slide 39-42)

> [!IMPORTANT]
> **Quy tắc vàng của Linus Torvalds**: *"WE DO NOT BREAK USERSPACE!"*

* **Kernel-to-Userspace API/ABI**: **TUYỆT ĐỐI ỔN ĐỊNH BẤT BIẾN**. Các cuộc gọi System Call hoặc giao diện file `/sys`, `/proc` đã phát hành sẽ không bao giờ bị đổi tên hoặc xóa bỏ. Một phần mềm biên dịch từ năm 2005 vẫn phải chạy tốt trên Kernel 2026.
* **In-Kernel Internal API/ABI**: **KHÔNG CÓ CAM KẾT ỔN ĐỊNH**. Các hàm C nội bộ kernel (như `alloc_chrdev_region()`, `kmalloc()`) có thể bị refactor hoặc thay đổi số lượng tham số giữa các bản Kernel mới mà không cần báo trước.
  * **Hệ quả**: Driver đóng gói dạng nhị phân độc quyền (Binary Blobs out-of-tree) của các hãng linh kiện sẽ bị lỗi biên dịch ngay khi bạn nâng cấp phiên bản Kernel mới.

### 3.2 Ràng Buộc Kỹ Thuật Khi Lập Trình Kernel Space (Slide 35-40)
1. **Không có Thư viện C chuẩn (`glibc` / `musl`) (Slide 36)**: Kernel là tầng thấp nhất, không thể gọi `printf()`, `malloc()`, `fopen()`. Mọi hàm tiện ích (`printk()`, `kmalloc()`, `strcmp()`, `snprintf()`) đều do chính Kernel tự cung cấp trong `lib/` và `include/linux/`. Không sử dụng dấu chấm động (Floating Point) trong Kernel code.
2. **Kích thước Kernel Stack rất nhỏ và cố định (Slide 40)**: Mỗi tiến trình trong Kernel chỉ có một vùng Stack rất nhỏ (**4 KB, 8 KB hoặc 16 KB** tùy kiến trúc). **Tuyệt đối tránh** khai báo mảng/struct cục bộ lớn trên stack hoặc đệ quy sâu (gây tràn Stack $\rightarrow$ Kernel Panic); bắt buộc phải cấp phát động trên Heap (`kmalloc`/`kzalloc`).

### 3.3 Tầm quan trọng của việc Upstream Driver & User Space Drivers (Slide 41-47)
Khi bạn viết driver và đóng góp trực tiếp vào mã nguồn chính thức của Linux Kernel (Upstreaming):
1. **Tự động bảo trì**: Mỗi khi cộng đồng đổi tên một hàm API nội bộ, họ bắt buộc phải tự tay sửa lại mã nguồn driver của bạn cho tương thích.
2. **Kiểm thử tự động**: Driver của bạn được kiểm thử liên tục trên hàng nghìn cấu hình phần cứng thông qua các hệ thống CI như ZeroDay (LKP) và Syzkaller.
3. **Khi nào nên viết User Space Device Driver? (Slide 46-47)**: Với một số ngoại vi tốc độ vừa phải, Kernel đã cung cấp sẵn cơ chế chuyển tiếp lên User Space:
   * **USB**: Dùng thư viện `libusb` qua `/dev/bus/usb/`.
   * **SPI**: Dùng `spidev` qua `/dev/spidevB.C`.
   * **I2C**: Dùng `i2c-dev` qua `/dev/i2c-X`.
   * **Memory-mapped I/O**: Dùng framework **UIO (Userspace I/O)** hoặc `/dev/mem`.

---

## 🛠️ PRACTICAL LAB 2: Tải Mã Nguồn, Khám Phá Thư Mục & Kiểm Tra Mã Nguồn Với `checkpatch.pl`

### Mục tiêu bài lab:
1. Biết cách clone/tải mã nguồn Linux Kernel chính thức từ Git repository.
2. Sử dụng công cụ `cscope` và `ctags` để duyệt cấu trúc code C.
3. Sử dụng script `checkpatch.pl` để kiểm tra chuẩn định dạng mã nguồn theo tiêu chuẩn Linux Kernel Coding Style.

### Bước 1: Tải mã nguồn Linux Kernel (Git Clone)
Mở Terminal và thực hiện clone mã nguồn Linux Kernel (Sử dụng tham số `--depth 1` để tải nhanh bản mới nhất):

```bash
# Tạo thư mục làm việc
mkdir -p ~/kernel_labs && cd ~/kernel_labs

# Clone nhánh stable mới nhất của Linux Kernel (Dung lượng khoảng 1.2GB)
git clone --depth 1 https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git
cd linux
```

### Bước 2: Tạo cơ sở dữ liệu tra cứu code với Cscope / Ctags
Tạo chỉ mục tra cứu code cho kiến trúc ARM64:

```bash
# Cài đặt cscope và ctags nếu chưa có
sudo apt update && sudo apt install -y cscope ctags

# Tạo bảng tra cứu code C cho kiến trúc ARM64
make ARCH=arm64 cscope tags
```

*Sau bước này, bạn có thể mở Vim hoặc VS Code và dùng phím tắt `Ctrl+]` để nhảy thẳng đến định nghĩa của bất kỳ hàm C nào trong Kernel.*

### Bước 3: Thực hành kiểm tra định dạng code với `checkpatch.pl`
Tạo một file mã nguồn driver bị lỗi định dạng `test_driver.c`:

```c
#include <linux/module.h>

// Lỗi 1: Dùng CamelCase thay vì snake_case
// Lỗi 2: Dùng Space thay vì Tab 8 ký tự
// Lỗi 3: Thiếu MODULE_LICENSE
int MyInitFunction(void) {
    printk("Hello World\n");
    return 0;
}

module_init(MyInitFunction);
```

Chạy công cụ kiểm tra của Kernel:
```bash
./scripts/checkpatch.pl --no-tree -f test_driver.c
```

**Kết quả từ `checkpatch.pl`:**
```text
WARNING: Prefer snake_case for identifiers: 'MyInitFunction'
ERROR: code indent should use tabs where possible
WARNING: missing MODULE_LICENSE()
total: 1 errors, 2 warnings, 11 lines checked
```

---

## 💡 Tình Huống Lỗi Thực Tế & Debug (Real-World Edge Cases)

### Tình huống: Lỗi Module Taint (`Kernel has been tainted`)
* **Hiện tượng**: Khi nạp một Kernel Module ra log `dmesg`: `my_module: loading out-of-tree module taints kernel.` hoặc `module verification failed: signature and/or required key missing - tainting kernel`.
* **Phân tích**:
  * **Taint bit `O` (Out-of-tree)**: Module được biên dịch ngoài cây mã nguồn chuẩn của Kernel.
  * **Taint bit `P` (Proprietary)**: Module không khai báo `MODULE_LICENSE("GPL")` (Mã nguồn đóng).
  * **Hậu quả**: Khi Kernel bị Panic, cộng đồng Kernel Maintainers sẽ từ chối xử lý báo cáo lỗi nếu hệ thống đang ở trạng thái Tainted bởi module mã đóng!

---

## 📝 BÀI TẬP THỰC HÀNH HANDS-ON & CÂU HỎI ÔN TẬP

### Bài tập thực hành tự giải:
**Đề bài**: Hãy tìm vị trí tệp mã nguồn C định nghĩa hàm khởi tạo kernel `start_kernel()` trong cây mã nguồn Linux Kernel và cho biết hàm này nằm trong thư mục nào.

<details>
<summary>🔍 <b>Xem đáp án gợi ý</b></summary>

Sử dụng lệnh `find` hoặc `grep`:
```bash
find init/ -name "main.c"
```
Hàm `start_kernel()` được định nghĩa tại tệp [`init/main.c`](file:///home/thinh/kernel_labs/linux/init/main.c). Đây là điểm khởi đầu độc lập kiến trúc của Linux Kernel sau khi Assembly boot code hoàn tất khởi tạo CPU.
</details>

### Câu hỏi trắc nghiệm ôn tập:
1. **Một tập đoàn sản xuất thiết bị viết driver riêng cho chip Wi-Fi của họ nhưng không đóng góp (upstream) vào Linux Kernel chính thức. Điều gì sẽ xảy ra khi khách hàng nâng cấp Linux Kernel lên bản mới?**
   * A. Driver vẫn chạy bình thường vì Kernel cam kết ổn định ABI.
   * B. Driver có thể bị lỗi biên dịch hoặc crash do các API nội bộ Kernel thay đổi.
   * C. Kernel tự động chuyển đổi driver sang bản tương thích.
   * *Đáp án đúng*: **B**. Kernel chỉ cam kết ổn định giao diện với User Space, các API nội bộ giữa Kernel và Driver có thể thay đổi bất kỳ lúc nào.

---

## 🎯 VÍ DỤ MINH HỌA BỔ SUNG

### 💻 Ví dụ 1 (Code C): Driver đúng chuẩn Coding Style — vượt qua `checkpatch.pl`
Đối chiếu với file lỗi ở Lab 2, đây là bản viết đúng: snake_case, thụt Tab, có `MODULE_LICENSE`.

```c
#include <linux/module.h>
#include <linux/init.h>

static int __init hello_init(void)
{
	pr_info("hello: module loaded\n");   /* dùng pr_info thay printk trần */
	return 0;
}

static void __exit hello_exit(void)
{
	pr_info("hello: module unloaded\n");
}

module_init(hello_init);
module_exit(hello_exit);

MODULE_LICENSE("GPL");                    /* tránh taint bit 'P' */
MODULE_AUTHOR("Nguyen Trieu");
MODULE_DESCRIPTION("Module mau dat chuan Linux Coding Style");
```

### 🖥️ Ví dụ 2 (Terminal/Debug): Tra cứu mã nguồn & kiểm tra trạng thái Taint

```bash
# Tìm nhanh nơi định nghĩa một hàm nội bộ Kernel bằng git grep (nhanh hơn find)
git grep -n "alloc_chrdev_region" -- '*.c' | head

# Xem cây mã nguồn có bao nhiêu dòng cho mỗi kiến trúc
find arch/arm64 -name '*.c' | wc -l

# Kiểm tra Kernel đang chạy có bị "tainted" không (0 = sạch)
cat /proc/sys/kernel/tainted
# Giải mã ý nghĩa các bit taint
dmesg | grep -i taint
```

### 📊 Ví dụ 3 (Mermaid): Vì sao driver out-of-tree dễ "chết" khi nâng cấp Kernel

```mermaid
flowchart TD
    NewK["Nâng cấp Kernel: hàm nội bộ đổi chữ ký API"]
    NewK --> InTree["Driver Upstream (in-tree)"]
    NewK --> OutTree["Driver Binary out-of-tree"]
    InTree --> Fixed["Cộng đồng tự sửa khi refactor → vẫn build OK"]
    OutTree --> Broken["Không ai sửa → lỗi biên dịch / crash"]
    Broken --> Taint["Nạp được cũng làm Kernel bị Tainted"]
```

---

## Điều hướng
- **Bài trước:** [01. Linux Kernel Introduction (Giới Thiệu Chuyên Sâu Kernel)](./01_Linux_Kernel_Introduction.md) | **Bài tiếp theo:** [03. Linux Kernel Usage: Config, Cross-Build & Boot](./03_Kernel_Config_Build_Boot.md)
- **Mục lục Track:** [00_Index.md](./00_Index.md) | **Master MOC:** [README.md](../../README.md) | **Sơ đồ tổng hợp:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)
