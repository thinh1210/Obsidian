# Lớp 5: Dịch Vụ Hệ Điều Hành — Logging, Shell, Storage, Power Management & BLE/Net

> [!NOTE] Vị trí trong Kiến trúc Phân tầng
> Nếu **Lớp 3** giúp bạn điều khiển từng linh kiện phần cứng và **Lớp 4** giúp bạn chạy đa luồng thời gian thực, thì **Lớp 5 (OS Services & Subsystems)** cung cấp sẵn toàn bộ "hệ sinh thái phần mềm cao cấp" để đưa một dự án thử nghiệm thành một sản phẩm thương mại hoàn chỉnh: in log không trễ, dòng lệnh CLI chẩn đoán, lưu cấu hình xuống Flash không sợ mất điện, cập nhật firmware OTA an toàn, ngủ siêu tiết kiệm pin và kết nối không dây BLE/IP.

---

## 1. Chẩn Đoán & Giao Tiếp: Deferred Logging & Interactive Shell

### A. Logging Subsystem (`<zephyr/logging/log.h>`) — Tại sao không nên dùng `printf` / `printk`?
* `printk()` / `printf()` thực hiện việc định dạng chuỗi và đẩy từng byte ra UART **ngay lập tức (Blocking)** tại vị trí gọi hàm. Nếu gọi trong ISR hoặc vòng lặp thời gian thực, nó sẽ làm **trễ hàng mili-giây** và có thể làm rớt gói tin radio/cảm biến.
* **Giải pháp của Zephyr — Deferred Logging (Mặc định):** Khi bạn gọi `LOG_INF("Temp = %d", val)`, Zephyr chỉ đóng gói con trỏ chuỗi và biến `val` vào một Ring Buffer trên RAM trong **vài micro-giây** rồi quay lại chạy tiếp ngay. Một luồng nền ưu tiên thấp (`logging` thread) sẽ tự thức dậy khi rảnh, định dạng thành chuỗi đẹp mắt (kèm timestamp, màu ANSI, tên module) và đẩy ra nhiều Backend cùng lúc!

```c
#include <zephyr/logging/log.h>

/* Đăng ký 1 lần duy nhất cho file .c này (dùng LOG_MODULE_DECLARE nếu file phụ) */
LOG_MODULE_REGISTER(app_main, LOG_LEVEL_DBG);

void process_sensor(int val, const uint8_t *raw, size_t len)
{
    LOG_DBG("Gia tri tho: %d", val);              /* Mức Debug */
    LOG_INF("Cam bien hoat dong on dinh");        /* Mức Info */
    LOG_WRN("Pin yeu duoi nguong 20%%");          /* Mức Warning */
    LOG_ERR("Mat ket noi I2C!");                  /* Mức Error */
    LOG_HEXDUMP_INF(raw, len, "Goi tin nhan duoc:"); /* In mảng hex cực tiện! */
}
```

> [!TIP] Các Backend Log & Mẹo Debug khi Crash
> * **Các Backend phổ biến:** UART truyền thống (`CONFIG_LOG_BACKEND_UART=y`), **USB CDC ACM** (`zephyr,console = &cdc_acm_uart0;` — cực hữu ích trên board không có chip nạp rời như XIAO BLE), hoặc **Segger RTT** (`CONFIG_USE_SEGGER_RTT=y`, `CONFIG_LOG_BACKEND_RTT=y` — đẩy log qua SWD với tốc độ megabit).
> * **Mẹo khi bị Crash/Panic trước khi luồng Log kịp in:** Bật tạm `CONFIG_LOG_MODE_IMMEDIATE=y` trong `prj.conf` để ép log in đồng bộ ngay lập tức phục vụ tìm lỗi chết cứng.

### B. Interactive Shell CLI (`<zephyr/shell/shell.h>`)
Chỉ cần bật `CONFIG_SHELL=y` trong `prj.conf`, vi điều khiển của bạn lập tức sở hữu một **Terminal CLI hoàn chỉnh giống Linux Bash** (hỗ trợ phím `Tab` tự động hoàn thành lệnh, mũi tên lên/xuống xem lịch sử lệnh):
* **Bộ lệnh có sẵn cực mạnh để Debug sống:**
  * `kernel threads` : Xem toàn bộ luồng đang chạy, trạng thái và độ ưu tiên.
  * `kernel stacks` : Xem lượng RAM Stack tối đa đã dùng của từng luồng (phát hiện sắp tràn stack).
  * `device list` : Xem danh sách toàn bộ `struct device` và trạng thái `READY` hay lỗi.
  * `i2c scan i2c0` : Quét địa chỉ I2C trên mạch trực tiếp không cần nạp lại code test!
* **Tự tạo lệnh CLI riêng trong 10 dòng code:**
  ```c
  #include <zephyr/shell/shell.h>

  static int cmd_my_ping(const struct shell *sh, size_t argc, char **argv)
  {
      shell_print(sh, "pong! Tham so dau tien: %s", argc > 1 ? argv[1] : "khong co");
      return 0;
  }

  SHELL_STATIC_SUBCMD_SET_CREATE(sub_demo,
      SHELL_CMD(ping, NULL, "Kiem tra phan hoi he thong", cmd_my_ping),
      SHELL_SUBCMD_SET_END
  );
  SHELL_CMD_REGISTER(demo, &sub_demo, "Lenh kiem thu cua toi", NULL);
  ```

---

## 2. Lưu Trữ Bền Vững, Hệ Thống Tệp & Cập Nhật OTA (MCUboot)

### A. Khai báo Phân vùng Flash trong DeviceTree (`fixed-partitions`)
Mọi hệ thống lưu trữ của Zephyr đều bắt đầu bằng việc chia bản đồ bộ nhớ Flash (Flash nội hoặc Flash QSPI ngoài) trong `.dts`/`.overlay`:

```dts
&flash0 {
    partitions {
        compatible = "fixed-partitions";
        #address-cells = <1>;
        #size-cells = <1>;

        boot_partition: partition@0 { label = "mcuboot"; reg = <0x00000000 0x0000c000>; };
        slot0_partition: partition@c000 { label = "image-0"; reg = <0x0000c000 0x00067000>; };
        slot1_partition: partition@73000 { label = "image-1"; reg = <0x00073000 0x00067000>; };
        storage_partition: partition@da000 { label = "storage"; reg = <0x000da000 0x00026000>; };
    };
};
```

### B. Chọn đúng công cụ lưu trữ cho `storage_partition`

| Công cụ | Header / Kconfig | Mô hình dữ liệu | Khi nào nên dùng? |
| :--- | :--- | :--- | :--- |
| **1. NVS** *(Non-Volatile Storage)* | `<zephyr/fs/nvs.h>`<br>`CONFIG_NVS=y` | Cặp `<uint16_t ID, mảng byte>` | Lưu thông số hiệu chuẩn nhỏ, số lần khởi động, khóa mã hóa. Tự cân bằng hao mòn (wear-leveling) bảo vệ NOR Flash. |
| **2. Settings Subsystem** | `<zephyr/settings/settings.h>`<br>`CONFIG_SETTINGS=y` | Cây chuỗi Key-Value (`"ble/name"`, `"app/interval"`) | Lưu cấu hình hệ thống từ nhiều module khác nhau (BLE bonding keys tự động lưu vào đây!). Nạp lại toàn bộ bằng 1 lệnh `settings_load()`. |
| **3. LittleFS (qua VFS)** | `<zephyr/fs/fs.h>`<br>`CONFIG_FILE_SYSTEM=y`<br>`CONFIG_FILE_SYSTEM_LITTLEFS=y` | Hệ thống tệp chuẩn POSIX (`/lfs/log.txt`, thư mục) | Cần lưu file log dài hạn, cấu hình JSON, dữ liệu lịch sử cảm biến trên Flash nội hoặc chip **QSPI Flash ngoài (như P25Q16H 2MB)**. Chống hỏng dữ liệu khi mất điện đột ngột. |
| **4. FatFs (qua VFS)** | `CONFIG_FAT_FILESYSTEM_ELM=y` | Hệ thống tệp FAT12/16/32 | Cần tương thích để rút thẻ nhớ **MicroSD** cắm trực tiếp vào máy tính Windows/Linux đọc dữ liệu. |

### C. Kiến trúc MCUboot & Cơ chế OTA Chống Brick Thiết Bị
Khi kết hợp **Sysbuild (`SB_CONFIG_BOOTLOADER_MCUBOOT=y` ở Lớp 1)** và phân vùng `slot0` / `slot1`:
1. Firmware hiện tại đang chạy nằm ở **`slot0_partition`**.
2. Khi nhận bản cập nhật mới qua BLE / Wi-Fi / UART (qua giao thức **MCUmgr / SMP**), ứng dụng ghi bản mới vào **`slot1_partition`** và đánh dấu cờ "Sẵn sàng thử nghiệm" (`boot_request_upgrade(BOOT_UPGRADE_TEST)`), rồi reset chip.
3. **MCUboot** kiểm tra chữ ký mật mã (ECDSA/RSA) của bản mới ở `slot1`, tiến hành hoán đổi (Swap) sang `slot0` để chạy thử.
4. **Cơ chế chống brick (Auto-Rollback):** Sau khi bản mới khởi động thành công và tự kiểm tra mọi cảm biến/mạng hoạt động tốt, ứng dụng phải gọi **`boot_write_img_confirmed()`**. Nếu firmware mới bị treo/Watchdog reset trước khi kịp gọi hàm này, ở lần reset tiếp theo **MCUboot sẽ tự động hoàn tác (Revert) quay về firmware cũ** an toàn!

---

## 3. Quản Lý Năng Lượng (Power Management — PM)

Zephyr đạt mức tiêu thụ dòng cực thấp (vài µA ở chế độ ngủ) nhờ cơ chế tự động hoàn toàn giữa **RTOS Idle Thread** và **Driver Device Model**:

```mermaid
flowchart TD
    Sched["Tất cả Thread đều gọi k_sleep() hoặc đợi k_sem"] --> Idle["Kernel nhảy vào Idle Thread"]
    Idle --> Calc["Tính thời gian tới sự kiện Timer/Wakeup kế tiếp"]
    Calc --> Policy{"So sánh với ngưỡng Residency\ncủa các PM States"}
    Policy -- "Đủ thời gian ngủ sâu" --> PM_Dev["1. Gọi PM_DEVICE_ACTION_SUSPEND\ncho các ngoại vi + chuyển pinctrl sang 'sleep'"]
    PM_Dev --> SoC_Sleep["2. Đưa CPU & Clock vào trạng thái\nSUSPEND_TO_IDLE / STANDBY"]
    SoC_Sleep -- "Khi có Ngắt / RTC hết giờ" --> Wake["3. Đánh thức CPU -> Khôi phục pinctrl 'default'"]
```

### Hai cấp độ Power Management trong Zephyr:
1. **System Power Management (`CONFIG_PM=y`):** Toàn hệ thống tự động đi ngủ mỗi khi các Thread đều rảnh trong `k_msleep()`, không cần viết vòng lặp ngủ thủ công. Các trạng thái chuẩn gồm: `ACTIVE`, `RUNTIME_IDLE`, `SUSPEND_TO_IDLE`, `STANDBY`, `SOFT_OFF` (tắt sâu hoàn toàn, chỉ tỉnh lại qua nút nhấn GPIO hoặc Reset).
2. **Device Runtime Power Management (`CONFIG_PM_DEVICE=y`, `CONFIG_PM_DEVICE_RUNTIME=y`):**
   * Ngay cả khi CPU vẫn đang thức chạy tác vụ khác, những ngoại vi đang không dùng (như chip Flash ngoài hoặc UART) vẫn có thể tự ngủ riêng lẻ.
   * Driver sử dụng cơ chế đếm tham chiếu (Reference Counting): gọi `pm_device_runtime_get(dev)` trước khi dùng và `pm_device_runtime_put(dev)` ngay khi dùng xong để cắt nguồn/chuyển chân sang `pinctrl-1` (`sleep`).

---

## 4. Tổng Quan Kiến Trúc Kết Nối (BLE Stack & Networking)

### A. Kiến trúc Phân tầng Bluetooth Low Energy (BLE)
Zephyr sở hữu một trong những **BLE Stack mã nguồn mở chuẩn Bluetooth SIG** hoàn chỉnh nhất hiện nay, chia thành 2 phần giao tiếp qua chuẩn **HCI (Host Controller Interface)**:

```mermaid
graph TD
    App["Ứng dụng của bạn (GAP Advertising, GATT Services, Notifications)"]
    subgraph Host["BLE HOST (zephyr/subsys/bluetooth/host/)"]
        GATT["GATT / ATT (Định nghĩa Service & Characteristic tĩnh)"]
        GAP["GAP (Quảng bá Advertising, Quét Scan, Kết nối)"]
        SMP["SMP (Bảo mật Pairing / Bonding / Mã hóa AES)"]
        L2CAP["L2CAP (Ghép kênh & Phân mảnh gói tin)"]
        App --> GATT & GAP
        GATT & GAP --> SMP --> L2CAP
    end
    HCI["Giao diện HCI (Nội bộ RAM hoặc qua UART/SPI nếu 2 chip rời)"]
    subgraph Ctrl["BLE CONTROLLER (zephyr/subsys/bluetooth/controller/ hoặc SoftDevice)"]
        LL["Link Layer (Xử lý timing khe thời gian chính xác µs)"]
        PHY["Radio PHY (2.4 GHz RF trên nRF52 / ESP32 / STM32WB...)"]
        LL --> PHY
    end
    L2CAP <--> HCI <--> LL
```

#### Khung Code C BLE Peripheral tối giản (Bật `CONFIG_BT=y`, `CONFIG_BT_PERIPHERAL=y`):
```c
#include <zephyr/bluetooth/bluetooth.h>
#include <zephyr/bluetooth/gatt.h>

/* Gói tin Advertising chứa Flags + Tên thiết bị từ CONFIG_BT_DEVICE_NAME */
static const struct bt_data ad[] = {
    BT_DATA_BYTES(BT_DATA_FLAGS, (BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR)),
};

/* Định nghĩa 1 GATT Service và Characteristic hoàn toàn tĩnh lúc compile! */
static uint8_t my_sensor_val = 42;
static ssize_t read_sensor_cb(struct bt_conn *conn, const struct bt_gatt_attr *attr,
                              void *buf, uint16_t len, uint16_t offset)
{
    return bt_gatt_attr_read(conn, attr, buf, len, offset, &my_sensor_val, sizeof(my_sensor_val));
}

BT_GATT_SERVICE_DEFINE(my_custom_svc,
    BT_GATT_PRIMARY_SERVICE(BT_UUID_DECLARE_16(0x181A)),
    BT_GATT_CHARACTERISTIC(BT_UUID_DECLARE_16(0x2A6E),
                           BT_GATT_CHRC_READ | BT_GATT_CHRC_NOTIFY,
                           BT_GATT_PERM_READ, read_sensor_cb, NULL, &my_sensor_val),
    BT_GATT_CCC(NULL, BT_GATT_PERM_READ | BT_GATT_PERM_WRITE)
);

void start_ble(void)
{
    if (bt_enable(NULL) == 0) {
        bt_le_adv_start(BT_LE_ADV_CONN_FAST_1, ad, ARRAY_SIZE(ad), NULL, 0);
    }
}
```

### B. Tổng quan Lớp Mạng IP & BSD Sockets (`CONFIG_NETWORKING=y`)
Đối với Ethernet, Wi-Fi, LTE-M hoặc Thread/6LoWPAN, Zephyr cung cấp sẵn TCP/IP Stack và lớp **`CONFIG_NET_SOCKETS=y`** mô phỏng chuẩn **BSD Sockets (`zsock_socket`, `zsock_connect`, `zsock_send`, `zsock_recv`)**. Nhờ đó, các thư viện giao thức IoT chuẩn công nghiệp như **MQTT**, **CoAP**, **HTTP Client/Server**, **SNTP**, và **LwM2M** tích hợp sẵn trong `zephyr/subsys/net/lib/` đều chạy đồng nhất bất kể bên dưới là cáp Ethernet, Wi-Fi hay IEEE 802.15.4.

---

## Điểm Cần Nhớ Của Lớp 5
1. Luôn dùng **Deferred Logging (`LOG_INF`)** thay cho `printk()` trong code chạy thực tế và tận dụng **Shell CLI** (`kernel stacks`, `i2c scan`) để giảm mạnh thời gian debug.
2. Dùng **Settings / NVS** để lưu tham số cấu hình và dùng **LittleFS** khi cần hệ thống file thực thụ trên NOR/QSPI Flash; dùng **MCUboot** qua **Sysbuild** để cập nhật OTA an toàn không lo brick.
3. Với thiết bị chạy pin, bật **System PM (`CONFIG_PM=y`)** + **`pinctrl-1` (`sleep`)** để Kernel tự động đưa MCU về trạng thái ngủ sâu mỗi khi các Thread đều đang `k_sleep()`.

👉 **Bước tiếp theo (Lớp 6 — Thực chiến phần cứng cụ thể):** Sau khi đã nắm vững toàn bộ kiến trúc 6 lớp nền tảng (Lớp 0 $\rightarrow$ Lớp 5), bạn đã sẵn sàng đi vào ví dụ thực chiến trên chip **Nordic nRF52840 / Seeed XIAO BLE Sense**:
- [Quy trình Driver 3 lớp tổng quát](./Zephyr_Driver_Architecture_and_Workflow.md)
- [Ví dụ truy vết 4 bước PWM trên nRF52840](./Zephyr_Workflow_Example_nRF52840.md)
- [Hướng dẫn nạp UF2 & Family ID trên XIAO nRF52840 Sense](./nrf52840.md)
- [Giải mã UF2 GhostFAT vs QSPI Flash P25Q16H](./XIAO_BLE_Sense_P25Q16H_Flash_Analysis.md)
