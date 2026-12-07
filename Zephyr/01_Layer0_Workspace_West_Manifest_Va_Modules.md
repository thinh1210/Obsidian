# Lớp 0: Hệ Sinh Thái Workspace, Công Cụ West, Manifest (`west.yml`) & Modules

> [!NOTE] Vị trí trong Kiến trúc Phân tầng
> Trước khi biên dịch một dòng code C nào, bạn cần hiểu cách Zephyr tổ chức hàng chục kho mã nguồn (Multi-Repository) thành một hệ sinh thái thống nhất. Tài liệu lớp này đối chiếu trực tiếp từ [West Projects Index](https://docs.zephyrproject.org/latest/develop/manifest/index.html) và tài liệu chính thức của Zephyr.

---

## 1. Tại Sao Zephyr Dùng Multi-Repo Và Meta-Tool `west`?

Khi một dự án RTOS hỗ trợ hàng trăm dòng chip (Nordic, STM32, NXP, ESP32, TI, RISC-V...) kèm theo Bootloader (`MCUboot`), hệ thống file (`LittleFS`), thư viện đồ họa (`LVGL`), thư viện mật mã (`MbedTLS`), việc nhồi toàn bộ mã nguồn của các bên thứ ba vào chung một Git repository (Monorepo) sẽ gặp 3 vấn đề lớn:
1. **Xung đột bản quyền & lịch sử Git:** Các bộ HAL của hãng bán dẫn (như `STM32Cube`, `nrfx`, `ESP-IDF HAL`) có giấy phép và nhịp cập nhật độc lập với nhân Zephyr.
2. **Dung lượng phình to:** Một kỹ sư chỉ làm chip nRF52840 không cần tải hàng gigabyte mã nguồn HAL của NXP, TI hay Silicon Labs.
3. **Điểm yếu của Git Submodules:** Git Submodule rất khó quản lý đồng bộ nhánh, dễ gây lỗi "detached HEAD" và không hỗ trợ lọc có điều kiện các repo phụ thuộc theo dự án.

Giải pháp của Zephyr là xây dựng **`west`** — một công cụ dòng lệnh (meta-tool viết bằng Python) đóng vai trò tương tự `repo` của Android hay `layer` manifest của Yocto, quản lý toàn bộ các kho Git thông qua một tệp khai báo duy nhất gọi là **Manifest (`west.yml`)**.

---

## 2. Cấu Trúc Vật Lý Của Một Zephyr Workspace

Khi bạn chạy lệnh `west init` và `west update`, toàn bộ hệ thống sẽ tạo ra một thư mục gốc (gọi là **Workspace**, thường là `~/zephyrproject/`) có cấu trúc như sau:

```mermaid
graph TD
    WS["Workspace Root (vd: ~/zephyrproject/)"]
    WS --> DotWest[".west/config\n(Con trỏ trỏ tới vị trí Manifest repo)"]
    WS --> Zephyr["zephyr/\n(Nhân RTOS, Drivers, DTS, Kconfig, CMake, Samples)"]
    WS --> Modules["modules/ (Chứa các kho mã nguồn ngoài)"]
    WS --> Boot["bootloader/\n(mcuboot/)"]
    WS --> Tools["tools/\n(bsim, net-tools...)"]
    WS --> App["my-app/ (Ứng dụng của bạn nếu dùng Workspace App)"]

    Modules --> HAL["hal/\n(nordic, stm32, espressif, rpi_pico, cmsis_6...)"]
    Modules --> Lib["lib/\n(littlefs, lvgl, nanopb, zcbor, open-amp...)"]
    Modules --> Crypto["crypto/\n(mbedtls, trusted-firmware-m...)"]
    Modules --> FS["fs/\n(fatfs, littlefs...)"]
```

> [!IMPORTANT] Vai trò sống còn của thư mục `.west/`
> Thư mục `.west/config` chỉ là một file INI vài dòng cho `west` biết:
> 1. **Manifest repository** đang nằm ở đâu (`[manifest] path = zephyr`, `file = west.yml`).
> 2. **Project filter / Group filter** đang được cấu hình ra sao.
> Mọi lệnh `west` chạy ở bất kỳ thư mục con nào bên trong Workspace đều dò ngược lên tìm thư mục `.west/` này.

---

## 3. Giải Phẫu Tệp `west.yml` (West Manifest)

Mở tệp `zephyr/west.yml`, bạn sẽ thấy bản đồ toàn bộ hệ sinh thái Zephyr được khai báo bằng cú pháp YAML chuẩn:

```yaml
manifest:
  defaults:
    remote: upstream          # Mặc định mọi project lấy từ remote "upstream"

  remotes:
    - name: upstream
      url-base: https://github.com/zephyrproject-rtos
    - name: babblesim
      url-base: https://github.com/BabbleSim

  # Các nhóm mặc định KHÔNG tải về khi chạy west update
  group-filter: [-babblesim, -optional, -testing]

  projects:
    - name: cmsis_6
      revision: 1c1840af7a7e757d6e2fec3ddb0e5ce0dfcc93c8
      path: modules/hal/cmsis_6

    - name: hal_nordic
      revision: a94077e8d5765f84a9aa0615af16565d30aa9a36
      path: modules/hal/nordic

    - name: littlefs
      revision: e9a8638fc228e43a3156ed3ac602229af3e3c1d5
      path: modules/fs/littlefs

    - name: tflite-micro
      revision: 43b2a106a391dd8a099ac47f2ae858630a397264
      path: modules/lib/tflite-micro
      groups:
        - optional            # Bị ẩn mặc định do group-filter: [-optional]
```

### Ý nghĩa từng thành phần trong `west.yml`:
* **`remotes` + `url-base`:** Khai báo tiền tố URL của Git server. Khi một project có `name: hal_nordic`, URL tải về sẽ tự ghép thành `https://github.com/zephyrproject-rtos/hal_nordic`.
* **`revision`:** Có thể là tên nhánh (`main`), tag (`v4.4.0`), hoặc **commit SHA-1 cố định**. Trong file `west.yml` chính thức của Zephyr, mọi module đều được ghim cứng vào một commit SHA-1 đã vượt qua bộ test CI của Zephyr, đảm bảo tính tái lập 100% (reproducible build).
* **`path`:** Đường dẫn tương đối tính từ gốc Workspace nơi `west` sẽ clone repo đó về.
* **`groups` và `group-filter`:** Phân nhóm các repo. Dấu `-` nghĩa là loại bỏ mặc định (như `-optional`, `-babblesim`).
* **`import`:** Cho phép một file `west.yml` của dự án bạn **kế thừa toàn bộ** file `west.yml` của repo `zephyr`, kết hợp với bộ lọc `name-allowlist` để chỉ lấy đúng các module cần thiết.

---

## 4. Phân Loại Hệ Sinh Thái Modules Trong Zephyr

Theo trang chính thức [West Projects Index (`develop/manifest/index.html`)](https://docs.zephyrproject.org/latest/develop/manifest/index.html), các module trong Zephyr được chia thành **Active Modules** (tự động tải khi chạy `west update`) và **Inactive/Optional Modules** (chỉ tải khi kích hoạt tường minh).

### Bảng phân loại kiến trúc các Modules quan trọng:

| Nhóm Module | Tên Project Tiêu Biểu (`west.yml`) | Bản Chất & Vai Trò Trong Kiến Trúc Zephyr |
| :--- | :--- | :--- |
| **1. Core CPU & Vendor HALs** *(Quan trọng nhất)* | `cmsis`, `cmsis_6`, `hal_nordic`, `hal_stm32`, `hal_espressif`, `hal_nxp`, `hal_ti`, `hal_rpi_pico`, `hal_infineon`, `hal_st`, `hal_silabs`, `hal_renesas`, `hal_xtensa` | Chứa thư viện phần cứng gốc từ các hãng bán dẫn (`nrfx`, `STM32Cube LL/HAL`, `pico-sdk`, `ESP-IDF HAL`). Lớp Driver của Zephyr (Lớp 3) gọi xuống các hàm trong đây. **Ngoài ra, đây cũng là "cửa hậu" để ứng dụng gọi thẳng khi cần điều khiển các ngoại vi đặc biệt của chip.** |
| **2. Bootloader & Bảo mật (Security)** | `mcuboot`, `mbedtls`, `trusted-firmware-m` (TF-M), `trusted-firmware-a` (TF-A), `tf-psa-crypto`, `psa-arch-tests` | `mcuboot`: Bootloader tiêu chuẩn công nghiệp hỗ trợ OTA/DFU an toàn (Swap/Rollback/Signature). `mbedtls` & `tf-psa-crypto`: Mã hóa TLS/DTLS/AES/ECDSA. `trusted-firmware-m`: Môi trường TrustZone Secure World trên Cortex-M33. |
| **3. Hệ thống Tệp & Lưu trữ Flash** | `littlefs`, `fatfs`, `dhara` | `littlefs`: Hệ thống tệp chống mất điện (power-loss resilient) và cân bằng hao mòn cho NOR Flash nhúng. `fatfs`: Hệ thống tệp FAT12/16/32 cho thẻ nhớ SD/USB MSC. `dhara`: Lớp ánh xạ FTL cho NAND Flash. |
| **4. Kết nối, Đa nhân & Giao thức** | `openthread`, `hostap`, `nrf_wifi`, `open-amp`, `libmetal`, `loramac-node`, `lora-basics-modem`, `liblc3`, `libsbc` | `openthread`: Giao thức Thread/Matter. `hostap`: WPA2/WPA3 supplicant cho Wi-Fi. `open-amp` & `libmetal`: Giao tiếp liên nhân (IPC/RPMsg) trên chip đa nhân (nRF5340, STM32MP1, i.MX). `loramac-node`: Stack LoRaWAN. |
| **5. Mã hóa Dữ liệu (Serialization)** | `zcbor`, `nanopb`, `uoscore-uedhoc` | `zcbor`: Bộ parser CBOR siêu nhẹ (dùng bắt buộc bởi MCUmgr/SMP và Matter). `nanopb`: Protocol Buffers cho hệ nhúng không cấp phát động. |
| **6. Đồ họa, DSP & AI** | `lvgl`, `cmsis-dsp`, `cmsis-nn`, `hal_ethos_u`, `tflite-micro` *(Optional)* | `lvgl`: Thư viện giao diện đồ họa màn hình cảm ứng/TFT. `cmsis-dsp`/`nn`: Thư viện toán học tối ưu SIMD cho Cortex-M. `tflite-micro`: Suy luận TinyML trên vi điều khiển. |
| **7. Mô phỏng & Công cụ Test** | `babblesim_base` *(Optional)*, `nrf_hw_models`, `net-tools`, `edtt`, `segger`, `percepio` | `segger`: Segger RTT (Real-Time Transfer) đẩy log cực nhanh qua SWD. `babblesim` & `nrf_hw_models`: Mô phỏng radio BLE trên máy tính Linux mà không cần mạch thật. |

> [!TIP] Tại sao một thư mục bên trong `modules/` lại được Zephyr tự động nhận diện?
> Bất kỳ kho mã nguồn nào muốn đóng vai trò là một **Zephyr Module** đều phải chứa một tệp siêu dữ liệu ở đường dẫn `<tên_module>/zephyr/module.yml`. Tệp này chỉ đường dẫn tới `CMakeLists.txt`, `Kconfig` và thư mục `dts/` (DeviceTree Bindings) của module đó để hệ thống Build (Lớp 1) tự động ghép nối vào cây cấu hình chung!

---

## 5. Kỹ Thuật Tối Ưu Hóa Workspace Với `project-filter`

Mặc định khi chạy `west update`, `west` tải về toàn bộ hơn 40 module Active (~20+ GB nếu tính cả lịch sử Git của các hãng lớn như NXP/STM32/Espressif). Nếu bạn chỉ làm việc với dòng chip **Nordic nRF52840**, hãy dùng bộ lọc `manifest.project-filter` ngay sau `west init`:

```bash
# 1. Xem danh sách project hiện có trong manifest
west list

# 2. Tắt các HAL không dùng bằng tiền tố dấu trừ (-)
west config manifest.project-filter -- -hal_nxp,-hal_stm32,-hal_espressif,-hal_ti,-hal_infineon

# 3. Nếu muốn bật một module đang nằm trong nhóm Optional/Inactive (ví dụ tflite-micro)
west config manifest.project-filter -- +tflite-micro

# 4. Cập nhật lại Workspace theo bộ lọc mới
west update
```

> [!NOTE] Lưu ý cú pháp dấu `--`
> Dấu `--` ngăn không cho trình phân tích lệnh của `west` hiểu nhầm dấu trừ `-hal_nxp` là một flag tùy chọn CLI. Nếu muốn cấu hình nhiều mục, bạn có thể viết nối tiếp ngăn cách bằng dấu phẩy hoặc mở thẳng tệp `.west/config` để chỉnh sửa dòng `project-filter`.

---

## 6. Ba Mô Hình Tổ Chức Dự Án & Kiến Trúc Chuẩn Công Nghiệp (T2 Star Topology)

Khi bắt đầu viết code cho sản phẩm của riêng bạn, tuyệt đối **không viết code ứng dụng nằm lẫn vào trong thư mục `zephyr/samples/`** (vì khó quản lý Git riêng và dễ mất code khi nâng cấp phiên bản Zephyr). Zephyr hỗ trợ 3 mô hình tổ chức ứng dụng chính thức:

| Mô hình | Vị trí thư mục App | Đặc điểm & Khi nào nên dùng |
| :--- | :--- | :--- |
| **1. Repository Application** | Nằm ngay bên trong `zephyr/` (VD: `zephyr/samples/basic/blinky`) | Chỉ dùng để học tập nhanh, chạy thử sample có sẵn hoặc đóng góp PR trực tiếp lên upstream Zephyr. |
| **2. Freestanding Application** | Nằm hoàn toàn ở một nơi bất kỳ bên ngoài Workspace (VD: `~/Projects/my_sensor_node/`) | Tiện lợi khi trên máy đã cài sẵn một bản Zephyr cố định và muốn làm nhiều dự án nhỏ độc lập bằng biến môi trường `ZEPHYR_BASE`. Nhược điểm: Không tự ghim phiên bản Zephyr trong Git của dự án. |
| **3. Workspace Application (T2 Star Topology)** | Tự tạo một repo riêng có chứa tệp `west.yml` đóng vai trò **Manifest Repo (Trung tâm ngôi sao)** | **Chuẩn công nghiệp cho sản phẩm thực tế.** Mọi đồng đội chỉ cần chạy `west init -l my-app/` và `west update` là có đúng phiên bản Zephyr, đúng các HAL, đúng driver ngoài y hệt nhau. |

### Ví dụ mẫu cấu trúc T2 Star Topology cho dự án sản phẩm thực tế (chỉ tải các module cần thiết cho nRF52840):

Cấu trúc thư mục dự án `my-smart-sensor/`:
```text
my-workspace/
├── .west/
│   └── config          # [manifest] path = my-smart-sensor
├── my-smart-sensor/    # <-- Git Repo chính của bạn (Manifest Repository)
│   ├── west.yml        # Khai báo phiên bản Zephyr + lọc đúng module cần
│   ├── CMakeLists.txt
│   ├── prj.conf
│   ├── app.overlay
│   └── src/main.c
├── zephyr/             # Được west kéo về tự động theo tag v4.4.0
└── modules/
    └── hal/
        ├── cmsis_6/    # Chỉ tải đúng cmsis_6, hal_nordic và littlefs!
        └── nordic/
```

Nội dung tệp `my-smart-sensor/west.yml`:
```yaml
manifest:
  remotes:
    - name: zephyrproject-rtos
      url-base: https://github.com/zephyrproject-rtos

  projects:
    - name: zephyr
      remote: zephyrproject-rtos
      revision: v4.4.0          # Ghim cứng phiên bản Zephyr của sản phẩm
      import:
        # Chỉ cho phép kéo những module thực sự dùng thay vì toàn bộ 40+ repo!
        name-allowlist:
          - cmsis_6
          - hal_nordic
          - littlefs
          - mcuboot
          - mbedtls
          - zcbor
```

---

## Điểm Cần Nhớ Của Lớp 0
1. `west` quản lý nhiều Git repo đồng bộ qua `west.yml` chứ không dùng Git submodule.
2. Toàn bộ thư viện phần cứng của hãng chip (như `nrfx`, `STM32Cube`) nằm trong `modules/hal/<hãng>/` — đây chính là nền tảng để ở **Lớp 3** ta có thể truy cập các ngoại vi đặc biệt khi Zephyr API chuẩn chưa hỗ trợ.
3. Với dự án sản phẩm thực tế, hãy luôn dùng mô hình **T2 Star Topology** kết hợp `name-allowlist` để vừa kiểm soát phiên bản Zephyr chính xác theo Git, vừa giữ Workspace gọn nhẹ.

👉 **Bước tiếp theo:** Tìm hiểu cách `west build` biến mã nguồn, DeviceTree và Kconfig thành file nhị phân ở [Lớp 1: Hệ thống Build, CMake, Sysbuild & West Runners](./02_Layer1_He_Thong_Build_CMake_Sysbuild_Va_Runners.md).
