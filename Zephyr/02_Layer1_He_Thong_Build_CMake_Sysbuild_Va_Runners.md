# Lớp 1: Hệ Thống Build (CMake), Quy Trình Liên Kết 2 Pha, Sysbuild & West Runners

> [!NOTE] Vị trí trong Kiến trúc Phân tầng
> Nếu **Lớp 0 (`west`)** chịu trách nhiệm kéo mã nguồn về máy, thì **Lớp 1 (Build System)** là bộ máy biến hàng chục nghìn file `.dts`, `.yaml`, `Kconfig`, và mã nguồn C/Assembly thành file firmware hoàn chỉnh (`.elf`, `.hex`, `.bin`, `.uf2`), đồng thời quản lý việc nạp code và debug lên phần cứng thật.

---

## 1. Kiến Trúc Quy Trình Build 2 Pha (Two-Phase Build Process)

Khác với một dự án C/Makefile truyền thống (chỉ biên dịch `.c` $\rightarrow$ `.o` rồi link thành `.elf`), Zephyr chạy một quy trình **Build 2 Pha** rất chặt chẽ do sự tham gia của DeviceTree, Kconfig và bảng cấu trúc Kernel tĩnh:

```mermaid
flowchart TD
    subgraph Phase1["PHA 1: CONFIGURATION PHASE (Chạy khi cấu hình CMake)"]
        direction TB
        DTS_In["Board .dts + SoC .dtsi + app.overlay"] --> CPP["C Preprocessor (cpp)\nXử lý #include & macro"]
        YAML["YAML Bindings (dts/bindings/*.yaml)"] --> EDTLIB
        CPP --> DTC["DeviceTree Compiler (dtc) & Python edtlib"]
        DTC --> EDTLIB["Kiểm chuẩn & Hợp nhất"]
        EDTLIB --> DTS_Out["build/zephyr/zephyr.dts\n(Cây phần cứng hợp nhất)"]
        EDTLIB --> DT_H["include/generated/zephyr/devicetree_generated.h\n(Hàng nghìn #define DT_*)"]
        EDTLIB --> DTS_K["Cờ tự động bật: DT_HAS_*_ENABLED"]

        KConf_In["Board _defconfig + prj.conf + Kconfig tree"] --> KConfLib["Python kconfiglib"]
        DTS_K --> KConfLib
        KConfLib --> DotConfig["build/zephyr/.config"]
        KConfLib --> AutoH["include/generated/zephyr/autoconf.h\n(#define CONFIG_*)"]
    end

    subgraph Phase2["PHA 2: COMPILATION & TWO-PASS LINKING PHASE (Ninja / Make)"]
        direction TB
        Src["App C Code + Zephyr Kernel + Drivers + Vendor HAL"] --> CC["GCC / Clang Biên dịch -> *.obj"]
        DT_H --> CC
        AutoH --> CC
        CC --> Pass1["Linker Lượt 1 -> zephyr_pre0.elf"]
        Pass1 --> PostScripts["Python Post-Scripts:\n- gen_isr_tables.py (Bảng ngắt tĩnh)\n- gen_kobject_list.py (Bảng Kernel Objects & Syscall)\n- Sắp xếp DEVICE_DT_DEFINE theo Init Level"]
        PostScripts --> GeneratedC["Sinh bảng dữ liệu nhị phân isr_tables.c / kobject_hash.c"]
        GeneratedC --> Pass2["Linker Lượt 2 (Final) -> zephyr.elf"]
        Pass2 --> Out["Post-Build: zephyr.hex / zephyr.bin / zephyr.uf2"]
    end

    Phase1 ==> Phase2
```

### Tại sao Zephyr phải chạy Linker 2 lượt (`zephyr_pre0.elf` $\rightarrow$ `zephyr.elf`)?
Đây là một điểm thiết kế cực kỳ thông minh giúp Zephyr đạt hiệu năng tối đa trên vi điều khiển ít RAM:
1. **Không dùng `malloc()` để đăng ký ngắt hay thiết bị:** Trong Linux, hàm `request_irq()` cấp phát bộ nhớ động lúc chạy để lưu con trỏ hàm ngắt. Trong Zephyr, mọi ngắt (`IRQ_CONNECT`) và thiết bị (`DEVICE_DT_DEFINE`) đều tạo ra một cấu trúc dữ liệu đặt vào **Linker Section đặc biệt**.
2. **Lượt Linker 1 (`zephyr_pre0.elf`):** Ghép toàn bộ object file lại để xác định chính xác địa chỉ ô nhớ của từng hàm ISR, từng `struct device`, và từng đối tượng Kernel (`k_sem`, `k_mutex` khi bật User Mode).
3. **Các script phân tích ELF:** Đọc trực tiếp `zephyr_pre0.elf` để sinh ra bảng tra cứu tĩnh (như bảng Vector ngắt `sw_isr_table`, bảng hash `k_object` phục vụ System Call và Memory Protection Unit).
4. **Lượt Linker 2 (`zephyr.elf`):** Biên dịch bảng tĩnh vừa sinh ra và ghép ngược lại vào file ELF cuối cùng. Kết quả là khi MCU bật nguồn, toàn bộ bảng ngắt và danh sách thiết bị đã nằm sẵn trong Flash (ROM) ở dạng mảng hằng số!

---

## 2. Giải Phẫu Tệp `CMakeLists.txt` Trong Zephyr

Mỗi dự án Zephyr thực chất là một dự án **CMake** được đóng gói thêm các macro của Zephyr (`zephyr/cmake/modules/`).

### A. `CMakeLists.txt` tối thiểu của một ứng dụng (`app/CMakeLists.txt`)
```cmake
cmake_minimum_required(VERSION 3.20.0)

# Nạp toàn bộ hệ thống Build của Zephyr (tìm theo biến môi trường ZEPHYR_BASE)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})

# Tên project (chỉ mang tính định danh CMake)
project(my_zephyr_app)

# Thêm các file mã nguồn C/C++ vào target "app" do Zephyr định nghĩa sẵn
target_sources(app PRIVATE
    src/main.c
    src/sensor_task.c
)

# Thêm thư mục chứa header (.h) của ứng dụng
target_include_directories(app PRIVATE include)
```

> [!IMPORTANT] Thứ tự bắt buộc của `find_package(Zephyr ...)`
> Trong Zephyr `CMakeLists.txt`, nếu bạn muốn truyền biến cấu hình trước khi Zephyr chạy Pha 1 (ví dụ ép `BOARD`, `DTC_OVERLAY_FILE`, `EXTRA_CONF_FILE`, hoặc `ZEPHYR_EXTRA_MODULES`), bạn **BẮT BUỘC phải `set(...)` trước dòng `find_package(Zephyr ...)`**!
> ```cmake
> set(DTC_OVERLAY_FILE "${CMAKE_CURRENT_SOURCE_DIR}/boards/custom.overlay")
> list(APPEND ZEPHYR_EXTRA_MODULES "${CMAKE_CURRENT_SOURCE_DIR}/drivers/my_sensor")
> find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
> ```

### B. Các lệnh Build `west build` cốt lõi cần thuộc lòng

| Lệnh Terminal | Ý Nghĩa & Tác Dụng |
| :--- | :--- |
| `west build -b xiao_ble/nrf52840/sense` | Build ứng dụng tại thư mục hiện tại cho board đích. |
| `west build -p always -b <board>` | **Pristine build**: Xóa sạch thư mục `build/` và chạy lại từ đầu Pha 1. Bắt buộc dùng khi đổi board hoặc đổi overlay phức tạp. |
| `west build -t menuconfig` | Mở giao diện TUI tìm kiếm (`/`) và chỉnh sửa trực tiếp các biến **Kconfig** trong Pha 1. |
| `west build -t guiconfig` | Tương tự `menuconfig` nhưng dùng giao diện đồ họa Tkinter trực quan hơn. |
| `west build -t rom_report` | Phân tích chi tiết từng hàm, từng driver đang chiếm bao nhiêu **Flash (ROM)**. |
| `west build -t ram_report` | Phân tích chi tiết từng biến tĩnh, thread stack đang chiếm bao nhiêu **SRAM**. |
| `west build -- -DCMAKE_EXPORT_COMPILE_COMMANDS=ON` | Xuất file `compile_commands.json` cho VS Code / `clangd` hiểu hết các macro DeviceTree (hết báo đỏ IDE). |
| `west build -- -DEXTRA_CONF_FILE=debug.conf` | Ghi đè thêm file cấu hình Kconfig phụ (rất tiện để tách cấu hình Debug và Production). |
| `west build -- -DDTC_OVERLAY_FILE=test.overlay` | Chỉ định file DeviceTree overlay bổ sung ngoài `app.overlay` mặc định. |

---

## 3. Sysbuild (System Build — Chuẩn Build Đa Image Từ Zephyr v3.7+ / v4.x)

Trên các hệ nhúng hiện đại, một sản phẩm hiếm khi chỉ có 1 file firmware duy nhất:
* **Bài toán 1 (OTA/DFU):** Bạn cần build đồng thời **Bootloader (`MCUboot`)** + **Firmware ứng dụng chính (`app`)** đã được ký số (signed) và nằm ở đúng địa chỉ `slot0_partition`.
* **Bài toán 2 (Vi điều khiển đa nhân - Multi-core):** Ví dụ chip **nRF5340** có nhân **Application Core** và nhân **Network Core (BLE Radio)**. Hai nhân chạy hai firmware khác nhau, có `prj.conf` và `.dts` riêng, nhưng phải được build và nạp cùng lúc.

Trước đây Zephyr dùng cơ chế cũ trong CMake (Child/Parent Image của Nordic, rất khó bảo trì). Hiện nay chuẩn chính thức của Zephyr v4.x là **Sysbuild (System Build)**:

```mermaid
graph LR
    SB["Sysbuild Top-Level CMake\n(west build --sysbuild -b <board>)"]
    SB --> Conf["sysbuild.conf\n(SB_CONFIG_BOOTLOADER_MCUBOOT=y)"]
    SB --> Img1["build/mcuboot/\n(Tự build MCUboot image)"]
    SB --> Img2["build/<app_name>/\n(Build app + tự ký số signed.hex)"]
    Img1 --> Merged["build/merged.hex / merged.uf2\n(Gộp sẵn Bootloader + App để nạp 1 lần)"]
    Img2 --> Merged
```

### Cách dùng Sysbuild cực kỳ gọn:
1. Tạo tệp `sysbuild.conf` ở thư mục gốc dự án của bạn:
   ```kconfig
   # Tự động kéo và build kèm MCUboot
   SB_CONFIG_BOOTLOADER_MCUBOOT=y
   ```
2. Chạy lệnh build với cờ `--sysbuild`:
   ```bash
   west build --sysbuild -b nrf52840dk/nrf52840 my-app
   ```
3. Hệ thống tự động chia thư mục con trong `build/`:
   * `build/mcuboot/zephyr/...` (Firmware Bootloader)
   * `build/my-app/zephyr/...` (Firmware Ứng dụng đã tự động cấu hình `CONFIG_BOOTLOADER_MCUBOOT=y` và ký bằng key của MCUboot)
   * Có thể nạp toàn bộ chỉ với một lệnh `west flash`.

> [!TIP] Phân biệt tiền tố Kconfig trong Sysbuild
> Các biến bắt đầu bằng `SB_CONFIG_*` nằm trong `sysbuild.conf` dùng để điều khiển **những image nào được build kèm**. Các biến bắt đầu bằng `CONFIG_*` nằm trong `prj.conf` (hoặc `sysbuild/mcuboot.conf`) dùng để cấu hình **bên trong từng image riêng lẻ**.

---

## 4. Giải Phẫu Thư Mục `build/zephyr/` — Bản Đồ Gỡ Lỗi Cho Kỹ Sư

Khi code báo lỗi biên dịch khó hiểu (đặc biệt là lỗi Macro DeviceTree hoặc lỗi thiếu hàm driver), đừng đoán mò — hãy mở ngay các tệp đầu ra sau trong `build/zephyr/`:

| Đường dẫn bên trong `build/zephyr/` | Giá trị thực tiễn khi Debug |
| :--- | :--- |
| **`zephyr.dts`** | **Quan trọng số 1:** Đây là kết quả cuối cùng sau khi gộp file chip `.dtsi` + file board `.dts` + file `app.overlay`. Nếu nghi ngờ overlay của bạn không ăn hoặc sai tên node, mở file này tìm xem thuộc tính đã thành `"okay"` chưa! |
| **`.config`** | Toàn bộ các biến `CONFIG_*` thực sự có hiệu lực sau khi Kconfig giải quyết phụ thuộc. Nếu nghi ngờ một driver chưa được bật dù đã ghi trong `prj.conf`, hãy `grep` tên biến trong file này (nếu thấy `# CONFIG_FOO is not set` nghĩa là có điều kiện `depends on` bị thiếu!). |
| **`include/generated/zephyr/devicetree_generated.h`** | Chứa hàng chục nghìn `#define DT_N_*` sinh ra từ `zephyr.dts`. Mở file này giúp hiểu tường tận tại sao một macro `DT_*` lại cho ra giá trị hoặc lỗi compile đó. |
| **`include/generated/zephyr/autoconf.h`** | Phiên bản C header của file `.config` được tự động `#include` ngầm vào mọi file `.c` của bạn khi biên dịch. |
| **`zephyr.map`** | Bản đồ cấp phát địa chỉ Flash và RAM cho mọi hàm và biến toàn cục sau Lượt Linker 2. Dùng khi bị tràn Flash/RAM hoặc trace địa chỉ lỗi HardFault (`PC` / `LR`). |
| **`zephyr.lst`** | Mã hợp ngữ disassembly (Assembly) đối chiếu với từng dòng C (nếu bật `CONFIG_OUTPUT_DISASSEMBLY_LIST`). |
| **`runners.yaml`** | Chứa cấu hình nạp code mặc định cho board và lệnh gọi `west flash` / `west debug`. |

---

## 5. West Runners: Cơ Chế Trừu Tượng Hóa Nạp & Debug

Zephyr hỗ trợ hàng trăm bo mạch với đủ loại mạch nạp khác nhau: J-Link, ST-Link, DAPLink (CMSIS-DAP), OpenOCD, ESPtool, Picotool, DFU-util, UF2... Để lập trình viên không phải nhớ cú pháp riêng của từng hãng, Zephyr bọc tất cả thành **West Runners** (nằm trong `zephyr/scripts/west_commands/runners/`):

```bash
# Nạp bằng runner mặc định của board (khai báo trong board.cmake -> runners.yaml)
west flash

# Chỉ định rõ runner cụ thể (khi board hỗ trợ nhiều cách nạp)
west flash -r jlink
west flash -r openocd
west flash -r uf2

# Truyền tham số riêng xuống công cụ nạp bên dưới (sau dấu --)
west flash -r nrfjprog -- --erase
west flash -r jlink -- --device NRF52840_XXAA

# Khởi động GDB Server và mở phiên GDB debug ngay trên terminal
west debug
west attach   # Gắn GDB vào chip đang chạy mà không reset/nạp lại
```

> [!NOTE] Mẹo thực tế khi nạp qua Bootloader USB (như XIAO BLE Sense)
> Nếu board hỗ trợ runner `uf2`, lệnh `west flash` sẽ tìm ổ đĩa ảo đang mount (như `XIAO-SENSE`) và copy file `zephyr.uf2` vào đó. Tuy nhiên, hiểu cách `CMakeLists.txt` gọi `uf2conv.py` với `CONFIG_BUILD_OUTPUT_UF2_FAMILY_ID` (xem tại [Phần II: nrf52840.md](./nrf52840.md)) sẽ giúp bạn xử lý ngay khi Bootloader của nhà sản xuất yêu cầu Family ID riêng.

---

## Điểm Cần Nhớ Của Lớp 1
1. Build trong Zephyr gồm **Pha 1 (Sinh `.dts` hợp nhất + `.config` + Header Macro)** và **Pha 2 (Biên dịch + Link 2 lượt `pre0` $\rightarrow$ `final`)**.
2. Thư mục `build/zephyr/zephyr.dts` và `build/zephyr/.config` là 2 công cụ chẩn đoán quan trọng nhất khi cấu hình không chạy như mong muốn.
3. Trên Zephyr v4.x, **Sysbuild (`--sysbuild` + `sysbuild.conf`)** là chuẩn mực để build dự án nhiều image như MCUboot + App hoặc SoC đa nhân.

👉 **Bước tiếp theo:** Khám phá cách Zephyr mô tả phần cứng và chuyển hóa chúng thành hằng số biên dịch ở [Lớp 2: Hardware Model v2, DeviceTree, YAML Bindings, Pinctrl & Kconfig](./03_Layer2_Mo_Ta_Phan_Cung_DeviceTree_Pinctrl_Va_Kconfig.md).
