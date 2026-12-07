# Sổ Tay Toàn Diện Zephyr RTOS: Kiến Trúc Phân Tầng & Giải Mã Cơ Chế Phần Cứng

Bộ tài liệu này được biên soạn nhằm cung cấp **nền tảng kiến trúc đầy đủ, có hệ thống theo từng lớp (Layered Architecture)** của **Zephyr RTOS (v4.x)** trước khi đi vào lập trình trên một vi điều khiển hay thiết bị cụ thể nào.

> [!NOTE] Nguồn tham chiếu chuẩn hóa
> Toàn bộ kiến thức trong bộ tài liệu được đối chiếu theo tài liệu chính thức của dự án Zephyr:
> - [West Projects & Manifest Index (docs.zephyrproject.org)](https://docs.zephyrproject.org/latest/develop/manifest/index.html)
> - [Zephyr Project Official Documentation (latest / v4.x PDF)](https://docs.zephyrproject.org/latest/zephyr.pdf)
> - Tham khảo bổ trợ: *Zephyr RTOS Embedded C Programming (Andrew Eliasz, Apress 2024)*

---

## 1. Triết Lý Thiết Kế Cốt Lõi Của Zephyr RTOS

Nếu bạn từng làm quen với **Arduino**, **STM32Cube HAL**, **FreeRTOS (ESP-IDF)** hoặc **Embedded Linux**, bạn sẽ thấy Zephyr có một cách tiếp cận rất khác biệt:

1. **Lấy cảm hứng từ kiến trúc Linux Kernel, nhưng tối ưu tĩnh 100% lúc biên dịch (Compile-Time Resolution):**
   - Zephyr mượn **DeviceTree**, **Kconfig**, **Pin Control (`pinctrl`)**, **Driver Model**, **Workqueue**, **Logging** và **Shell** từ tư duy của Linux Kernel.
   - Tuy nhiên, vi điều khiển chỉ có vài chục KB RAM. Vì vậy Zephyr **không nạp file `.dtb` vào RAM** và **không cấp phát động `malloc()` cho driver** lúc khởi động. Toàn bộ DeviceTree được dịch thành các macro hằng số C ngay lúc biên dịch (`devicetree_generated.h`), còn cấu trúc điều khiển driver được đặt cố định trong Flash (ROM) và SRAM tĩnh thông qua Linker Sections.
2. **Tách biệt hoàn toàn 3 câu hỏi kỹ thuật:**
   - **DeviceTree (`.dts`, `.overlay`)**: *"Phần cứng có những khối nào, địa chỉ thanh ghi ra sao, nối vào chân GPIO nào?"*
   - **Kconfig (`prj.conf`)**: *"Biên dịch module phần mềm nào vào firmware, cấp phát bao nhiêu RAM/Stack, bật tính năng gì?"*
   - **C Application Code (`main.c`)**: *"Logic nghiệp vụ vận hành ra sao thông qua các API chuẩn hoặc Vendor HAL?"*
3. **Không bị khóa vào một hãng chip (Vendor-Neutral):**
   - Khi viết code đọc cảm biến I2C hay nháy đèn PWM bằng API chuẩn của Zephyr, cùng một đoạn code C có thể chạy từ **Nordic nRF52840**, **STM32**, **ESP32**, đến **Raspberry Pi RP2040/RP2350** chỉ bằng cách thay tham số `-b <board>` khi build.

---

## 2. Bản Đồ Kiến Trúc Phân Tầng Zephyr RTOS (7 Lớp Từ Nền Tảng Đến Thiết Bị)

Để làm chủ Zephyr thay vì học vẹt từng ví dụ, hãy đi từ **Lớp 0 (Hệ sinh thái mã nguồn)** đi sâu dần qua **Hệ thống Build**, **Mô tả phần cứng**, **Mô hình Driver**, **Nhân RTOS**, **Dịch vụ OS**, rồi mới đến **Thực chiến thiết bị cụ thể (Lớp 6)**:

```mermaid
graph TD
    subgraph L0["LỚP 0: HỆ SINH THÁI WORKSPACE & WEST MANIFEST (Meta-Layer)"]
        W1["Meta-tool West & Cấu trúc Multi-Repo Workspace"]
        W2["Manifest west.yml (Remotes, Projects, Group-Filter)"]
        W3["Modules Hệ sinh thái: Vendor HALs (hal_nordic, hal_stm32...), MCUboot, LittleFS, LVGL"]
        W4["3 Kiến trúc Dự án: Repo App, Workspace App, Freestanding & T2 Star Topology"]
    end

    subgraph L1["LỚP 1: HỆ THỐNG BUILD, CMAKE, SYSBUILD & RUNNERS"]
        B1["Build 2 Pha: Configuration Phase & Compilation / Two-Pass Linking Phase"]
        B2["CMakeLists.txt & Bản đồ Thư mục build/zephyr (zephyr.dts, .config, zephyr.map)"]
        B3["Sysbuild v4.x: Quản lý Đa Image (MCUboot + App + Radio Core)"]
        B4["West Runners: Nạp & Debug trừu tượng (J-Link, OpenOCD, UF2, PyOCD)"]
    end

    subgraph L2["LỚP 2: MÔ TẢ PHẦN CỨNG & CẤU HÌNH TÍNH NĂNG"]
        H1["Hardware Model v2 (HWMv2): arch -> soc -> boards/vendor/board -> shields"]
        H2["DeviceTree (.dtsi -> .dts -> .overlay) & YAML Bindings (dts/bindings)"]
        H3["Pinctrl Subsystem (default/sleep states) & Macro C (devicetree_generated.h)"]
        H4["Kconfig System (_defconfig -> prj.conf -> autoconf.h) & Cầu nối DT_HAS_*"]
    end

    subgraph L3["LỚP 3: MÔ HÌNH THIẾT BỊ, DRIVER & NGOẠI VI ĐẶC BIỆT"]
        D1["Giải phẫu struct device (ROM: config/api vs RAM: state/data)"]
        D2["5 Cấp độ Khởi tạo trước main(): EARLY -> PRE_KERNEL_1/2 -> POST_KERNEL -> APPLICATION"]
        D3["Ngoại vi Bình thường qua DTS: GPIO, UART, I2C, SPI, PWM, ADC, Sensor API"]
        D4["Ngoại vi Đặc biệt (PPI, PIO, HRTIM): Vendor HAL (nrfx/LL) + IRQ_CONNECT"]
        D5["Thiết bị Chưa Hỗ trợ: Bus App-Level, Node Overlay & Out-of-Tree Custom Driver"]
    end

    subgraph L4["LỚP 4: NHÂN THỜI GIAN THỰC (RTOS KERNEL SERVICES)"]
        K1["Threads & Scheduler: Cooperative (<0) vs Preemptive (>=0), User Mode MPU"]
        K2["Interrupts (ISR) & Bottom-half: k_timer vs Workqueue (k_work, k_work_delayable)"]
        K3["Đồng bộ hóa: k_sem, k_mutex (Priority Inheritance), k_condvar, k_event, k_poll"]
        K4["Truyền dữ liệu IPC: k_msgq, k_fifo, k_pipe, k_mbox & Kiến trúc ZBus (Pub/Sub)"]
        K5["Quản lý Bộ nhớ: Thread Stack, k_heap, Memory Slabs (k_mem_slab)"]
    end

    subgraph L5["LỚP 5: DỊCH VỤ HỆ ĐIỀU HÀNH & KẾT NỐI"]
        S1["Deferred Logging Subsystem & Interactive Shell CLI"]
        S2["Lưu trữ bền vững: Flash Partitions, NVS, Settings, VFS (LittleFS/FatFs) & MCUboot"]
        S3["Quản lý Năng lượng: System PM & Device Runtime PM (Chuyển pinctrl sleep)"]
        S4["Kết nối: Kiến trúc BLE Stack (Controller/HCI/Host) & Networking BSD Sockets"]
    end

    subgraph L6["LỚP 6: THỰC CHIẾN PHẦN CỨNG CỤ THỂ (nRF52840 / XIAO BLE SENSE)"]
        T1["Workflow 4 bước truy vết ngoại vi PWM + Pinctrl trên nRF52840"]
        T2["Kiến trúc UF2 Bootloader (GhostFAT RAM), Family ID & Phân tích QSPI P25Q16H"]
    end

    L0 ==> L1 ==> L2 ==> L3 ==> L4 ==> L5 ==> L6
```

---

## 3. Trả Lời Cốt Lõi: Ngoại Vi Bình Thường (DTS) vs Ngoại Vi Đặc Biệt & Thiết Bị Chưa Hỗ Trợ

Đây là câu hỏi quan trọng nhất để hiểu ranh giới quyền năng của Zephyr khi làm dự án thực tế:

> **Câu hỏi:** *Zephyr quản lý các ngoại vi bình thường bằng DeviceTree (`.dts`/`.overlay`). Vậy với các ngoại vi đặc biệt bên trong chip (không có API chuẩn) thì truy cập như thế nào? Và có phải mọi thiết bị/IC ngoài đều đã được Zephyr hỗ trợ sẵn không?*

### Câu trả lời ngắn gọn (Xem chi tiết đầy đủ kèm code tại [Chương 04 - Lớp 3](./04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md))

1. **Đối với "Ngoại vi Đặc biệt" bên trong MCU** (ví dụ: **PPI/DPPI, RADIO, EGU** trên Nordic nRF52; **PIO State Machines** trên RP2040; **HRTIM, CORDIC** trên STM32; **RMT, PCNT** trên ESP32 — những khối không có Subsystem API chung cho mọi hãng):
   - Zephyr **không ép bạn phải từ bỏ chúng**. Ở **Lớp 0**, Zephyr đã kéo sẵn các bộ thư viện gốc của hãng bán dẫn vào `modules/hal/` (như `hal_nordic` chứa `nrfx`, `hal_stm32` chứa STM32Cube LL/HAL).
   - Bạn có thể **gọi trực tiếp Vendor HAL (`nrfx_*`, `LL_*`)** hoặc **truy cập thanh ghi trực tiếp (`sys_read32`/`sys_write32`, CMSIS struct)** bằng cách tuân thủ 3 quy tắc vàng:
     1. Tắt driver Zephyr tương ứng trên ngoại vi đó (`CONFIG_GPIO=n` hoặc `status = "disabled"`) để **tránh 2 driver tranh chấp thanh ghi**.
     2. Bật Kconfig của HAL hãng (ví dụ `CONFIG_NRFX_GPPI=y`, `CONFIG_NRFX_TIMER1=y`).
     3. Không tự định nghĩa `TIMER1_IRQHandler()`, mà phải đăng ký ngắt qua macro **`IRQ_CONNECT(...)`** (hoặc `IRQ_DIRECT_CONNECT(...)`) để Zephyr Kernel quản lý vector table.
2. **Có phải tất cả thiết bị/IC ngoài đều được hỗ trợ sẵn không?**
   - **KHÔNG.** Kho `zephyr/drivers/` có sẵn hàng trăm linh kiện thông dụng (BME280, MPU6050, SSD1306, LSM6DS3...), nhưng các IC mới ra mắt, IC chuyên dụng ít phổ biến hoặc mạch FPGA/ASIC nội bộ **chưa có driver và YAML binding sẵn**.
   - Khi đó bạn có **3 cấp độ xử lý** từ nhanh đến chuyên nghiệp:
     - **Cấp độ 1 (Nhanh nhất):** IC chưa được hỗ trợ, nhưng **Bus giao tiếp (`&i2c0`, `&spi1`) đã được Zephyr hỗ trợ**. Bạn lấy device của Bus (`DEVICE_DT_GET(DT_NODELABEL(i2c0))`) rồi gọi `i2c_write_read()` / `spi_transceive()` ngay trong ứng dụng.
     - **Cấp độ 2 (Gọn nhẹ, chuẩn hóa chân & địa chỉ):** Khai báo node con trên bus trong `app.overlay` (dùng binding chuẩn hoặc `vnd,i2c-device` / `zephyr,spi-device`) và dùng `I2C_DT_SPEC_GET()` / `SPI_DT_SPEC_GET()` trong thư viện C của bạn.
     - **Cấp độ 3 (Chuẩn công nghiệp, tái sử dụng đa dự án):** Tự viết **Out-of-Tree Custom Driver + Custom YAML Binding (`.yaml`)**, đăng ký với Kernel bằng `DEVICE_DT_INST_DEFINE()` theo đúng kiến trúc Lớp 3 (gắn vào `sensor_driver_api` hoặc tự định nghĩa một Custom `api` struct).

### Sơ đồ Cây Quyết Định Khi Gặp Bất Kỳ Phần Cứng Nào

```mermaid
flowchart TD
    Start["Cần giao tiếp với Phần cứng X trong Zephyr"] --> Q1{"X là Ngoại vi nội MCU\nhay IC/Thiết bị ngoài?"}

    Q1 -- "Ngoại vi nội MCU" --> Q2{"Zephyr có Subsystem API chuẩn\n(GPIO, I2C, SPI, UART, PWM, ADC)?"}
    Q2 -- "Có" --> PathA["Dùng chuẩn DTS + Kconfig + Zephyr API\n(Lớp 2 & Lớp 3)"]
    Q2 -- "Không / Cần tính năng đặc sản hãng\n(PPI, PIO, HRTIM, RMT, Zero-latency)" --> PathB["Dùng Vendor HAL (nrfx / STM32 LL) hoặc MMIO\n+ Tắt driver Zephyr trùng\n+ Nối ngắt bằng IRQ_CONNECT()"]

    Q1 -- "IC / Thiết bị ngoài\n(Cảm biến, Màn hình, PMIC, IC nhớ)" --> Q3{"Đã có driver & YAML binding\ntrong zephyr/drivers & dts/bindings?"}
    Q3 -- "Có sẵn" --> PathC["Bật node trong app.overlay\n+ Bật CONFIG_* trong prj.conf\n+ Gọi qua Subsystem API"]
    Q3 -- "Chưa hỗ trợ" --> Q4{"Mức độ tái sử dụng & Quy mô dự án?"}
    Q4 -- "Thử nghiệm nhanh / 1 dự án" --> PathD["Cấp 1-2: Giao tiếp qua I2C/SPI/UART Bus API\n(i2c_dt_spec / spi_dt_spec)"]
    Q4 -- "Sản phẩm lớn / Nhiều dự án / Cần Init tự động" --> PathE["Cấp 3: Viết Out-of-Tree Custom Driver\n+ Custom YAML Binding + DEVICE_DT_INST_DEFINE()"]
```

---

## 4. Bảng Chuyển Đổi Tư Duy Sang Zephyr RTOS

| Khái niệm quen thuộc | Bare-metal / STM32Cube | FreeRTOS / ESP-IDF | Embedded Linux | Zephyr RTOS |
| :--- | :--- | :--- | :--- | :--- |
| **Quản lý mã nguồn & HAL** | Tải gói CubeMX thủ công | Clone repo `esp-idf` + components | Yocto (`poky` + layers) / Buildroot | **`west` + `west.yml`** (`zephyr/` + `modules/hal/*`) |
| **Mô tả phần cứng & Chân** | Sinh code C trong `main.c` / `msp.c` | Macro `#define` trong code / `menuconfig` | Device Tree `.dts` dịch thành `.dtb` (nạp RAM) | **`.dts` + `.overlay` + `.yaml`** dịch thành **C Macros (`devicetree_generated.h`)** |
| **Cấu hình tính năng SW** | File `stm32*_hal_conf.h` | `sdkconfig` (`idf.py menuconfig`) | Kernel `.config` (`make menuconfig`) | **`prj.conf` + `Kconfig`** (`west build -t menuconfig`) |
| **Điểm vào ứng dụng** | `int main(void)` | `void app_main(void)` | `int main()` (User space) | **`int main(void)`** (chạy trong Main Thread sau khi Init Levels xong) |
| **Khởi tạo Driver** | Tự gọi `MX_*_Init()` trong `main()` | Tự gọi `*_driver_install()` trong `app_main()` | Kernel tự gọi `probe()` qua Device Model | **Kernel tự gọi trước `main()`** theo 5 Init Levels (`EARLY` $\rightarrow$ `APPLICATION`) |
| **Truy cập ngoại vi đặc biệt** | Gọi thẳng `LL_*` / Thanh ghi | Gọi `soc/*_ll.h` / Thanh ghi | Out-of-tree `.ko` + `ioremap()` | **Gọi `nrfx_*` / `LL_*` trực tiếp** + `IRQ_CONNECT()` |
| **Đa luồng & Giao tiếp** | Tự viết Superloop + Ngắt | `xTaskCreate`, `xQueue`, `xSemaphore` | `pthread`, Socket, D-Bus | **`K_THREAD_DEFINE`**, `k_work`, `k_msgq`, **`ZBus`** |

---

## 5. Mục Lục Chi Tiết Bộ Tài Liệu

### Phần I: Kiến Thức Nền Tảng Theo Từng Lớp (Foundational Layers)

| Chương | File Tài Liệu | Trọng Tâm Kiến Thức |
| :---: | :--- | :--- |
| **Lớp 0** | [01_Layer0_Workspace_West_Manifest_Va_Modules.md](./01_Layer0_Workspace_West_Manifest_Va_Modules.md) | Công cụ `west`, giải phẫu `west.yml` theo `develop/manifest/index.html`, bản đồ Modules (`hal_*`, `mcuboot`, `littlefs`, `lvgl`), lọc module tiết kiệm dung lượng và 3 mô hình tổ chức dự án (T2 Star Topology). |
| **Lớp 1** | [02_Layer1_He_Thong_Build_CMake_Sysbuild_Va_Runners.md](./02_Layer1_He_Thong_Build_CMake_Sysbuild_Va_Runners.md) | Quy trình Build 2 pha, Two-Pass Linking (`pre0` $\rightarrow$ `final`), giải phẫu `CMakeLists.txt`, **Sysbuild** đa image (MCUboot + App), giải phẫu `build/zephyr/` và **West Runners**. |
| **Lớp 2** | [03_Layer2_Mo_Ta_Phan_Cung_DeviceTree_Pinctrl_Va_Kconfig.md](./03_Layer2_Mo_Ta_Phan_Cung_DeviceTree_Pinctrl_Va_Kconfig.md) | **HWMv2** (`board/soc/variant`), cơ chế Compile-Time DeviceTree, cú pháp `.dts/.overlay`, giải phẫu **YAML Bindings**, **`pinctrl`** (`default`/`sleep`), từ điển Macro `DT_*` và cầu nối tự động với **Kconfig (`DT_HAS_*`)**. |
| **Lớp 3** | [04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md](./04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md) | Giải phẫu **`struct device` (ROM vs RAM)**, **5 Init Levels** trước `main()`, chuẩn hóa 7 Subsystem ngoại vi, **Cách truy cập Ngoại vi đặc biệt (`nrfx`/HAL + `IRQ_CONNECT`)**, và **3 cấp độ xử lý Thiết bị chưa hỗ trợ (tới Out-of-Tree Custom Driver)**. |
| **Lớp 4** | [05_Layer4_RTOS_Kernel_Services_Threads_IPC_Va_ZBus.md](./05_Layer4_RTOS_Kernel_Services_Threads_IPC_Va_ZBus.md) | Threads (`Cooperative < 0` vs `Preemptive >= 0`), User Mode MPU, ISR vs `k_timer` vs **Workqueue**, `k_sem`/`k_mutex`/`k_event`/`k_poll`, `k_msgq`/`k_fifo`, **Kiến trúc ZBus (Pub/Sub)** và **Memory Slabs**. |
| **Lớp 5** | [06_Layer5_OS_Services_Logging_Shell_Storage_PM_Va_BLE.md](./06_Layer5_OS_Services_Logging_Shell_Storage_PM_Va_BLE.md) | **Deferred Logging**, **Zephyr Shell CLI**, phân vùng Flash & Lưu trữ (**NVS, Settings, LittleFS, MCUboot**), **Power Management** (System PM + Runtime PM) và kiến trúc **BLE Stack / Networking**. |

### Phần II: Thực Chiến Phần Cứng Cụ Thể — Nordic nRF52840 & Seeed XIAO BLE Sense (Lớp 6)

| Chuyên Đề | File Tài Liệu | Trọng Tâm Thực Hành |
| :---: | :--- | :--- |
| **Thực hành 1** | [Zephyr_Driver_Architecture_and_Workflow.md](./Zephyr_Driver_Architecture_and_Workflow.md) | Sổ tay tóm tắt quy trình làm việc 3 lớp (DeviceTree – Kconfig – C Code) chuẩn HWMv2 khi tiếp cận một driver mới. |
| **Thực hành 2** | [Zephyr_Workflow_Example_nRF52840.md](./Zephyr_Workflow_Example_nRF52840.md) | Truy vết thực tế 4 bước khối **PWM trên nRF52840**: `.dtsi` $\rightarrow$ `.yaml` $\rightarrow$ `&pinctrl` + `pwm-leds` overlay $\rightarrow$ Kconfig $\rightarrow$ C API. |
| **Thực hành 3** | [nrf52840.md](./nrf52840.md) | Hướng dẫn đóng gói & nạp firmware UF2 cho **XIAO nRF52840 Sense**, giải thích cơ chế **UF2 Family ID** và cách tự động hóa trong `prj.conf`. |
| **Thực hành 4** | [XIAO_BLE_Sense_P25Q16H_Flash_Analysis.md](./XIAO_BLE_Sense_P25Q16H_Flash_Analysis.md) | Giải mã đúng bản chất giữa **UF2 GhostFAT Bootloader (RAM $\rightarrow$ Internal Flash)** và **chip QSPI Flash `P25Q16H` (khởi tạo ở pha `POST_KERNEL`)** cùng cách khắc phục triệt để. |
