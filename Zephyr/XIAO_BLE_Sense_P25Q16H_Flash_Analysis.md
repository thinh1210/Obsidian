# Phân tích nguyên lý nạp UF2 (GhostFAT) và lỗi Flash ngoại vi (P25Q16H) trên XIAO BLE Sense

> [!NOTE] Liên kết Hệ thống Kiến thức Nền tảng
> Bài phân tích chuyên sâu (**Lớp 6**) này giải thích mối liên hệ giữa **Bootloader nạp UF2** và quá trình khởi tạo driver **QSPI Flash ở pha `POST_KERNEL` ([Lớp 3](./04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md))**. Quay lại [Bản đồ Tổng thể Zephyr](./00_Zephyr_RTOS_Mastery_Index.md).

---

## 1. Phân Biệt Rõ: Bộ Nhớ Trong (Internal Flash) vs Chip Nhớ Ngoài (`P25Q16H`) Khi Nạp Firmware

Trên mạch **Seeed Studio XIAO nRF52840 Sense** có 2 vùng Flash hoàn toàn tách biệt:
* **Internal Flash của MCU nRF52840 (1MB):** Nơi chạy thực tế của SoftDevice/Bootloader và ứng dụng Zephyr (ứng dụng được đặt tại địa chỉ `0x27000` theo phân vùng mặc định của UF2 Bootloader + SoftDevice v7).
* **Chip nhớ ngoài QSPI NOR Flash (`Puya P25Q16H`, 2MB):** Kết nối qua bus QSPI (các chân `P0.20..P0.25`) dùng để lưu dữ liệu người dùng (như **LittleFS**, **NVS** ở [Lớp 5](./06_Layer5_OS_Services_Logging_Shell_Storage_PM_Va_BLE.md)).

### Cơ chế hoạt động thực sự của UF2 Bootloader (GhostFAT trên RAM):
Bootloader mặc định của XIAO BLE (dựa trên `Adafruit_nRF52_Bootloader`) **KHÔNG sử dụng chip `P25Q16H` làm ổ đĩa lưu file `.uf2` trung gian**. Thay vào đó, nó hoạt động theo cơ chế **GhostFAT**:

```mermaid
flowchart LR
    PC["Máy tính (Copy file .uf2 vào ổ XIAO-SENSE)"] -- "USB MSC (Từng block 512 byte)" --> GhostFAT["Bootloader GhostFAT\n(Giả lập hệ thống tệp FAT16 trên RAM)"]
    GhostFAT --> Check{"Kiểm tra Magic Number\n& UF2 Family ID"}
    Check -- "Khớp Family ID" --> IntFlash["Ghi thẳng 256-byte payload\nvào Internal Flash (0x27000)\n-> Tự động Reset chạy App!"]
    Check -- "Sai Family ID" --> Ignore["Bỏ qua block\n(Không ghi gì vào Flash!)\nHĐH PC vẫn báo copy xong do RAM Cache"]
```

1. Khi bạn double-tap nút Reset, Bootloader giả lập một ổ đĩa FAT16 ảo (`XIAO-SENSE` chứa `INFO_UF2.TXT`, `CURRENT.UF2`, `INDEX.HTM`) hoàn toàn từ cấu trúc tính toán động trên **RAM** (`ghostfat.c`).
2. Khi bạn copy file `.uf2`, Bootloader nhận từng gói 512-byte qua USB, đối chiếu **UF2 Family ID** và địa chỉ đích.
3. Nếu hợp lệ, Bootloader **ghi trực tiếp phần mã máy (256 byte/block) vào Internal Flash của nRF52840** tại `0x27000`, rồi tự động Reset MCU để chạy ứng dụng mới.

> [!IMPORTANT] Tại sao máy tính Linux báo copy `.uf2` thành công nhưng board vẫn chạy code cũ?
> * **Nguyên nhân phổ biến nhất:** File `.uf2` mang **Family ID không khớp** với bản Bootloader trên mạch (xem chi tiết ở [nrf52840.md](./nrf52840.md)) hoặc địa chỉ offset không hợp lệ. Khi đó GhostFAT **phớt lờ dữ liệu** và không reset board. Hệ điều hành Linux vẫn báo copy thành công vì nó chỉ ghi vào bộ đệm cache của ổ USB MSC giả lập!

---

## 2. Vậy Chip QSPI Flash Ngoài (`P25Q16H`) Gây Lỗi Gì Trong Zephyr?

Dù không tham gia vào quá trình nạp file `.uf2` qua GhostFAT, chip QSPI **`P25Q16H`** lại là nguyên nhân phổ biến gây **treo hoặc lỗi khởi động ngay khi firmware Zephyr chạy** (hoặc gây lỗi khi dùng tính năng lưu trữ trên flash ngoài):

### Tại sao `P25Q16H` làm ảnh hưởng tới ứng dụng Zephyr dù code `main.c` của bạn không hề gọi tới Flash?
Trong file DeviceTree mặc định của board tại `zephyr/boards/seeed/xiao_ble/xiao_ble_common.dtsi`, node QSPI được **bật sẵn mặc định (`status = "okay"`)**:
```dts
&qspi {
    status = "okay";
    p25q16h: p25q16h@0 {
        compatible = "nordic,qspi-nor";
        jedec-id = [85 60 15]; /* Mã JEDEC của Puya P25Q16H */
        size = <16777216>;     /* 16 Mbit = 2 MB */
        has-dpd;               /* Hỗ trợ Deep Power-Down */
    };
};
```
Theo kiến trúc **Lớp 3** của Zephyr, vì node này mang `status = "okay"`, driver `nrf_qspi_nor` sẽ **tự động chạy hàm `init()` ở cấp độ `POST_KERNEL` (trước khi vào `main()`)** để đọc JEDEC ID, đánh thức chip khỏi Deep Power-Down (DPD) và cấu hình Quad Enable!

### Hai nguyên nhân phần cứng phổ biến khiến `P25Q16H` gặp sự cố ở pha `POST_KERNEL`:

1. **Chế độ bảo vệ ghi (Write Protection / Status Register) hoặc trạng thái DPD bị kẹt trên `P25Q16H`:**
   * Theo datasheet của `P25Q16H`, chip có các bit bảo vệ khối (`BP0`–`BP4`) trong Status Register và chân `WP#` (chân số 3).
   * Nếu firmware trước đó ghi nhầm cấu hình vào thanh ghi trạng thái (hoặc chip bị kẹt trong chế độ Deep Power-Down / lỗi đường QSPI khiến không thoát được trạng thái ngủ), thao tác khởi tạo driver ở pha `POST_KERNEL` sẽ trả về lỗi (`-EIO`) hoặc gây treo chờ phản hồi QSPI, dẫn đến `device_is_ready()` trả về `false` (hoặc tăng dòng tiêu thụ bất thường khi ngủ).
2. **Sai lệch JEDEC ID giữa các lô mạch phần cứng hoặc phiên bản Bootloader/Firmware cũ:**
   * Các lô XIAO BLE mới dùng chip Puya `P25Q16H` có **JEDEC ID `[0x85, 0x60, 0x15]`**, trong khi một số lô cũ hơn từng dùng GigaDevice `GD25Q16` (`[0xC8, 0x40, 0x15]`) hoặc Winbond `W25Q16`.
   * Driver `nordic,qspi-nor` trong Zephyr kiểm tra chặt chẽ `jedec-id` khai báo trong DeviceTree lúc `POST_KERNEL`; nếu không khớp với chip thực tế hàn trên mạch, quá trình khởi tạo QSPI sẽ thất bại.
   * *(Lưu ý phụ: Các bản `Adafruit_nRF52_Bootloader` / Arduino BSP rất cũ của Seeed cũng từng cần bản cập nhật để hỗ trợ đọc/xóa `P25Q16H` khi sử dụng thư viện Flash ngoài).*

---

## 3. Giải Pháp Khắc Phục Triệt Để Trong Zephyr

### Giải pháp 1: Nếu ứng dụng chưa cần dùng 2MB QSPI Flash ngoài (Khuyên dùng khi mới học/test cảm biến)
Tắt hoàn toàn khối `&qspi` trong file `app.overlay` và `prj.conf` của dự án để bỏ qua bước khởi tạo ở `POST_KERNEL` và tiết kiệm tối đa dòng điện:
```dts
/* Trong app.overlay */
&qspi {
    status = "disabled";
};
```
```kconfig
# Trong prj.conf
CONFIG_NORDIC_QSPI_NOR=n
```

### Giải pháp 2: Nếu cần dùng `P25Q16H` (cho LittleFS / NVS) hoặc bị kẹt trạng thái chip
1. **Kiểm tra JEDEC ID thực tế trên mạch** bằng một đoạn test SPI/QSPI đơn giản hoặc kiểm tra file `build/zephyr/zephyr.dts` xem `jedec-id` đã đúng `[85 60 15]` chưa.
2. **Thực hiện Mass Erase & Nạp lại Bootloader mới nhất qua cổng SWD:**
   * Dùng mạch nạp phần cứng gắn vào 2 pad **SWDIO / SWCLK** ở mặt sau của XIAO BLE (J-Link, DAPLink, ST-Link qua OpenOCD, hoặc Raspberry Pi chạy OpenOCD).
   * Thực hiện **Erase All (xóa sạch Internal Flash + reset UICR)** và nạp lại bản `xiao_nrf52840_ble_sense_bootloader` mới nhất từ Seeed Studio, đồng thời xóa trắng/reset Status Register của chip `P25Q16H` nếu từng bị khóa `BP0..BP4`.
