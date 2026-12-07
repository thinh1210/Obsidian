# 🗺️ VAULT DIAGRAMS OVERVIEW & LOGICAL MAPPING HUB

Đây là trung tâm điều phối toàn bộ **146 biểu đồ kỹ thuật & IELTS** trong vault Obsidian, được tổ chức thành **Kiến trúc Mapping Logic 3 Tầng** giúp bạn đi từ bức tranh tổng thể → bản đồ từng chuyên mục → sơ đồ chi tiết và file ghi chú gốc mà không bị rối.

---

## 1. Bảng Truy Cập Nhanh (Master Overview & 8 Thư Mục)

| Tầng | Chuyên mục | File Draw.io Tổng Hợp | Số trang (Index + Chi tiết) | Ghi chú Index chính |
| :--- | :--- | :--- | :---: | :--- |
| **Toàn Vault** | **Master Overview (9 trang)** | [[Vault_Overview_Diagrams.drawio]] | **9 trang** (`p00`–`p08`) | [[Vault_Diagrams_Overview]] *(file này)* |
| **Tầng 1** | **C / C++ Low-Level** | [[C_Cpp_Mastery_Handbook/C_Cpp_Mastery_Handbook_Diagrams.drawio\|C_Cpp_Diagrams.drawio]] | 1 + 17 = **18** | [[C_Cpp_Mastery_Handbook/00_C_Cpp_Mastery_Index\|00_C_Cpp_Mastery_Index]] |
| **Tầng 1** | **Rust Systems** | [[Rust_Mastery_Handbook/Rust_Mastery_Handbook_Diagrams.drawio\|Rust_Diagrams.drawio]] | 1 + 13 = **14** | [[Rust_Mastery_Handbook/00_Rust_Mastery_Index\|00_Rust_Mastery_Index]] |
| **Tầng 1** | **Go Internals** | [[Go_Mastery_Handbook/Go_Mastery_Handbook_Diagrams.drawio\|Go_Diagrams.drawio]] | 1 + 16 = **17** | [[Go_Mastery_Handbook/00_Go_Mastery_Index\|00_Go_Mastery_Index]] |
| **Tầng 2** | **ESP32 (ESP-IDF)** | [[ESP32/ESP32_Diagrams.drawio\|ESP32_Diagrams.drawio]] | 1 + 16 = **17** | [[ESP32/Lo_Trinh_Hoc_ESP_IDF\|Lo_Trinh_Hoc_ESP_IDF]] |
| **Tầng 2** | **Zephyr RTOS (nRF52840)** | [[Zephyr/Zephyr_Diagrams.drawio\|Zephyr_Diagrams.drawio]] | 1 + 15 = **16** | [[Zephyr/00_Zephyr_RTOS_Mastery_Index\|00_Zephyr_RTOS_Mastery_Index]] |
| **Tầng 3** | **U-Boot, BeagleBone & Kernel** | [[UBoot_BeagleBone/assets/UBoot_BeagleBone_Diagrams.drawio\|UBoot_BeagleBone_Diagrams.drawio]] | 1 + 46 = **47** | [[UBoot_BeagleBone/README\|UBoot_BeagleBone README]] |
| **Tầng 3** | **Raspberry Pi 5 BSP** | [[RaspberryPi5_BSP/RaspberryPi5_BSP_Diagrams.drawio\|RaspberryPi5_BSP_Diagrams.drawio]] | 1 + 9 = **10** | [[RaspberryPi5_BSP/README\|RaspberryPi5_BSP README]] |
| **Tầng 4** | **English & IELTS** | [[English/English_Diagrams.drawio\|English_Diagrams.drawio]] | 1 + 14 = **15** | [[English/IELTS Note/Grammar & Cohesion/_Grammar_Index\|_Grammar_Index]] |

---

## 2. Kiến Trúc Mapping Logic 3 Tầng

```mermaid
flowchart LR
    T1["Tầng 1: Vault Overview<br>Vault_Overview_Diagrams.drawio (p00_master)"] -->|"link: data:page/id,p01..p08"| T2["Tầng 2: Domain Map<br>8 trang bản đồ kiến thức chuyên mục"]
    T2 -->|"link: obsidian://open?vault=Obsidian&file=..."| MD["Ghi chú .md chi tiết trong Obsidian"]
    MD -->|"Nhúng 1 tab: ![[Folder_Diagrams.drawio#Tên-Tab]]"| T3["Tầng 3: Folder Diagram Hub<br>Tab 00 (Mục lục) ↔ Tabs 01..N (Biểu đồ chi tiết)"]
```

### Cách cơ chế mapping hoạt động thực tế
1. **Điều hướng nội bộ giữa các trang trong cùng file `.drawio` (`data:page/id,<page_id>`):**
   - Trong [Vault_Overview_Diagrams.drawio](file:///home/thinh/Obsidian/Vault_Overview_Diagrams.drawio), mỗi khối thư mục ở trang `00 - VAULT MASTER OVERVIEW` được gắn thuộc tính `link="data:page/id,p0X_..."` → click trực tiếp sẽ nhảy tới Domain Map tương ứng (`p01_cpp` → `p08_english`), và nút **`← Vault Master Overview`** ở góc phải trên giúp quay lại ngay.
   - Trong cả 8 file `*_Diagrams.drawio` của từng thư mục, trang đầu tiên luôn là **`00 - TỔNG QUAN & MỤC LỤC`** (`id="p00_hub"`), chứa danh sách thẻ bấm được để nhảy thẳng tới từng biểu đồ chi tiết (`p01`…`pN`), và mỗi trang chi tiết đều có nút **`← Về Mục Lục`**.
2. **Liên kết từ hình vẽ draw.io thẳng sang ghi chú Obsidian (`obsidian://open?...`):**
   - Ở các trang Domain Map (`p01`–`p08` của `Vault_Overview_Diagrams.drawio`), từng chương được bọc bằng `<UserObject label="..." link="obsidian://open?vault=Obsidian&file=...">`. Khi click từ draw.io Desktop hoặc trình duyệt `app.diagrams.net`, hệ điều hành sẽ mở thẳng đúng file `.md` đó bên trong ứng dụng Obsidian.
   - *(Mẹo thêm: Nếu bạn dùng plugin **draw.io by somesanity** với định dạng `.drawio.svg` trực tiếp trong Obsidian, bạn còn có thể đặt trực tiếp `[[Tên Note]]` vào link của shape để mở nội bộ không qua URI hệ điều hành.)*
3. **Nhúng ngược biểu đồ từ `.drawio` vào file ghi chú `.md`:**
   - Khi đã bật plugin **Drawio for Obsidian**, bạn có thể nhúng riêng từng trang bất kỳ vào note bằng cú pháp:
     ```markdown
     ![[UBoot_BeagleBone/assets/UBoot_BeagleBone_Diagrams.drawio#01 - SƠ ĐỒ TOÀN CẢNH BOOT FLOW 4 GIAI ĐOẠN]]
     ```
   - Nếu muốn xem ảnh tĩnh ở mọi trình đọc Markdown không cần plugin, mở trang đó trong draw.io → **File > Export as > SVG** và lưu đuôi `.drawio.svg` (Obsidian hiển thị ngay bằng `![[ten-file.drawio.svg]]` và vẫn sửa lại XML được).

---

## 3. Ma Trận Mapping Logic Xuyên Thư Mục (Cross-Domain Concept Map)

Bảng dưới đây ánh xạ các khái niệm cốt lõi xuất hiện ở nhiều thư mục khác nhau để bạn tra cứu đối chiếu theo chiều ngang:

| Khái niệm / Chủ đề | C/C++ Mastery | Rust Mastery | Go Internals | MCU / RTOS (ESP32 & Zephyr) | Embedded Linux (BBB & RPi5) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Memory Layout & Linker** | Ch.06 `.text/.data/.bss`, LD script | Ch.04 `repr(C)`, Fat Pointer | Ch.03 Escape Analysis, Stack/Heap | ESP32 `02_Partition_Table`; Zephyr `P25Q16H` | BBB Track 01 `01_Boot_Flow` SRAM 109KB vs DDR3; Track 03 `08` `kmalloc`/`vmalloc` |
| **MMIO & Concurrency** | Ch.02 `volatile`; Ch.05 `DMB/DSB` | Ch.05 `Unsafe`, `read_volatile` | Ch.05 `GMP`, Mutex, Channels | ESP32 FreeRTOS Queue; Zephyr `ZBus`, Threads | BBB Track 03 `08` `ioremap`; `10` `Spinlock`, `Threaded IRQ` |
| **Hardware Description & Boot** | Ch.03 `__attribute__((section))` | Ch.05 `no_std`, `#[entry]` | — | ESP32 `01_System_Boot`; Zephyr `Layer2 DTS/Pinctrl` | BBB Track 01 `01–06` ROM→SPL→U-Boot; Track 03 `05` DTS; RPi5 `01–03` BCM2712+RP1 |
| **Build System & Packaging** | Linker Script, GCC flags | Cargo, Edition, Macros | Compiler Directives `//go:` | Zephyr `Layer0 West` + `Layer1 CMake/Sysbuild` | BBB Track 02 `01–07` Yocto/BitBake/DEB; RPi5 Ch.05–06 Yocto/Buildroot |
| **Debug & Safety** | Ch.08 MISRA-C, ASan, UBSan | Ch.03 Borrow Checker | Ch.06 Traps, Goroutine leak | ESP32 Secure Boot v2 & Flash Encryption | BBB Track 02 `08–09` GDB Terminal/VS Code/KGDB; RPi5 Ch.07–09 Bring-up Debug |
