# Kiến trúc Driver và Quy trình làm việc trong Zephyr RTOS

> [!NOTE] Liên kết Hệ thống Kiến thức Nền tảng
> Đây là bản **Sổ tay tóm tắt thực chiến (Lớp 6)** tổng hợp cách phối hợp 3 lớp cốt lõi khi làm việc với phần cứng trong Zephyr. Để hiểu sâu cơ chế bên dưới từng lớp, hãy xem thêm:
> - [00_Zephyr_RTOS_Mastery_Index.md](./00_Zephyr_RTOS_Mastery_Index.md) (Bản đồ kiến trúc 7 lớp)
> - [Lớp 2: HWMv2, DeviceTree, YAML Bindings, Pinctrl & Kconfig](./03_Layer2_Mo_Ta_Phan_Cung_DeviceTree_Pinctrl_Va_Kconfig.md)
> - [Lớp 3: Mô hình Device Driver, Init Levels & Ngoại vi Đặc biệt](./04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md)

Trong Zephyr, một thiết bị/driver tiêu chuẩn luôn được quản lý qua 3 lớp chính: **DeviceTree** (Phần cứng), **Kconfig** (Cấu hình phần mềm), và **C Code** (Logic thực thi).

---

## 1. Lớp DeviceTree (Mô tả phần cứng)
DeviceTree (các file `.dts`, `.dtsi`, `.overlay`) cho Zephyr biết phần cứng của bạn có những gì, nối vào chân nào. Khác với Linux, toàn bộ thông tin này được biên dịch thành macro C tĩnh lúc build (`devicetree_generated.h`), không tốn RAM parse lúc chạy.

- **Cách code/tinh chỉnh**: Ở mức ứng dụng, bạn không sửa trực tiếp file của Zephyr mà tạo một file `app.overlay` (hoặc `boards/<board>.overlay`) trong thư mục dự án để định nghĩa node mới hoặc ghi đè thông tin cũ.
- **Cần tìm thông tin ở đâu?**
  - **YAML Bindings**: Mọi node trong DeviceTree đều cần một thuộc tính `compatible = "tên-hãng,tên-chip"`. Để biết phải điền các thuộc tính nào (ví dụ chân GPIO, địa chỉ I2C, `pinctrl`), hãy tìm kiếm trong thư mục `zephyr/dts/bindings/`. Các file `.yaml` trong này chính là "từ điển kiểm chuẩn" hướng dẫn bạn viết file overlay cho thiết bị đó.
  - **Cấu trúc board (Chuẩn Hardware Model v2 - HWMv2)**: Tìm trong `zephyr/boards/<tên_hãng>/<tên_board>/` (ví dụ: `zephyr/boards/seeed/xiao_ble/`) để xem board của bạn đang cấu hình sẵn những ngoại vi và chân `pinctrl` nào.

## 2. Lớp Kconfig (Cấu hình tính năng phần mềm)
Kconfig quản lý việc module code nào được phép biên dịch, tính năng nào được bật/tắt (như `CONFIG_I2C=y`, `CONFIG_SENSOR=y`).

- **Cách code/tinh chỉnh**: Trong thư mục ứng dụng của bạn, chỉnh sửa file `prj.conf`. Bạn chỉ cần thêm `CONFIG_TÊN_TÍNH_NĂNG=y`.
- **Cần tìm thông tin ở đâu?**
  - Nếu bạn muốn dùng một driver (VD: cảm biến nhiệt độ BME280), hãy vào thư mục chứa code của driver đó trong mã nguồn Zephyr (`zephyr/drivers/sensor/bosch/bme280/`). Mở file `Kconfig` trong thư mục đó lên, bạn sẽ thấy tên biến cấu hình chuẩn là **`config BME280`** (suy ra dùng `CONFIG_BME280=y` cùng `CONFIG_SENSOR=y`).
  - **Lưu ý cơ chế tự động của Zephyr v4.x**: Đa số các driver có dòng `default y` và `depends on DT_HAS_<COMPAT>_ENABLED` (VD: `DT_HAS_BOSCH_BME280_ENABLED`). Khi bạn đã bật `status = "okay"` trong `.overlay` và bật Subsystem tổng (`CONFIG_SENSOR=y`, `CONFIG_I2C=y`), Zephyr sẽ **tự động bật driver con** mà bạn không cần nhớ tên từng chip!
  - Hoặc chạy lệnh `west build -t menuconfig` trên terminal để dùng giao diện tìm kiếm `/` và bật/tắt config trực quan.

## 3. Lớp C Code (API và Logic thực thi)
Zephyr thiết kế hệ thống driver rất đồng nhất. App của bạn sẽ không gọi trực tiếp hàm riêng của chip (như `bme280_read_temp()`) mà gọi qua API tiêu chuẩn chung của Subsystem (như `sensor_sample_fetch()`).

- **Cách code chuẩn**:
  - Lấy con trỏ thiết bị tĩnh từ DeviceTree bằng `DEVICE_DT_GET()` (hoặc `*_DT_SPEC_GET()`).
  - **BẮT BUỘC kiểm tra `device_is_ready(dev)`** để chắc chắn driver đã khởi tạo thành công ở pha `POST_KERNEL` trước khi `main()` chạy:
    ```c
    #include <zephyr/device.h>
    #include <zephyr/drivers/sensor.h>

    static const struct device *const dev = DEVICE_DT_GET(DT_NODELABEL(my_sensor));

    int main(void)
    {
        if (!device_is_ready(dev)) {
            return -ENODEV; /* Driver khởi tạo thất bại hoặc thiết bị không phản hồi */
        }

        sensor_sample_fetch(dev);
        /* sensor_channel_get(dev, ...); */
        return 0;
    }
    ```
- **Cần tìm thông tin ở đâu?**
  - **Tìm API chuẩn**: Mở thư mục `zephyr/include/zephyr/drivers/` (như `gpio.h`, `i2c.h`, `sensor.h`, `pwm.h`) để xem các hàm chuẩn.
  - **Xem code driver gốc**: Tham khảo `zephyr/drivers/<loại_thiết_bị>/`. Mỗi driver thực chất triển khai bảng hàm `DEVICE_API(...)` và dùng macro `DEVICE_DT_INST_DEFINE()` để đăng ký với Kernel theo 5 Init Levels.
  - **Code mẫu (Sample)**: Luôn tham khảo `zephyr/samples/` hoặc `zephyr/tests/drivers/` để xem cách phối hợp `prj.conf`, `app.overlay` và `main.c`.

---

## 4. Mở Rộng: Khi Gặp Ngoại Vi Đặc Biệt Hoặc Thiết Bị Chưa Được Hỗ Trợ
Không phải mọi phần cứng đều đi qua API chuẩn của DTS. Khi gặp ngoại lệ, hãy xử lý theo 2 hướng (xem hướng dẫn chi tiết và code mẫu đầy đủ tại [Chương 04 - Lớp 3](./04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md)):

1. **Ngoại vi đặc biệt nội chip không có Subsystem chung** (như **Nordic PPI/DPPI, RADIO**, **RP2040 PIO**, **STM32 HRTIM**):
   - Gọi trực tiếp thư viện **Vendor HAL** có sẵn trong `modules/hal/` (VD: `CONFIG_NRFX_GPPI=y`, `nrfx_gppi_*`).
   - Tắt driver Zephyr trùng lặp trên khối phần cứng đó và dùng **`IRQ_CONNECT()`** để nối ngắt vào Kernel.
2. **Linh kiện / IC ngoài chưa có sẵn driver trong Zephyr**:
   - **Nhanh nhất**: Giao tiếp thẳng qua Bus đã được Zephyr hỗ trợ (`i2c_write_read()`, `spi_transceive()` với `I2C_DT_SPEC_GET` / `vnd,i2c-device`).
   - **Bài bản nhất**: Tự viết **Out-of-Tree Custom Driver + Custom `.yaml` Binding** và đăng ký với Kernel qua `DEVICE_DT_INST_DEFINE()`.

---

## Tóm tắt Quy trình xử lý khi làm việc với Driver chuẩn (Workflow 4 bước)

1. **Tìm tương thích (DeviceTree)**:
   - Search xem mã nguồn có sẵn trong `zephyr/dts/bindings/` hoặc `zephyr/drivers/` chưa.
   - Viết file `app.overlay` để bật bus (`status = "okay"`), khai báo `pinctrl` (nếu cần), và thêm node thiết bị với `compatible` tương ứng.
2. **Bật cấu hình (Kconfig)**:
   - Thêm Subsystem (`CONFIG_SENSOR=y`, `CONFIG_I2C=y`...) và driver cụ thể (nếu không tự động bật) vào `prj.conf`.
3. **Gọi trong Code (C API)**:
   - Include header chuẩn: `#include <zephyr/drivers/tên_lớp.h>`
   - Lấy device bằng `DEVICE_DT_GET()` / `*_DT_SPEC_GET()` $\rightarrow$ kiểm tra `device_is_ready()` $\rightarrow$ gọi API thực thi.
4. **Build & Debug (Nếu lỗi)**:
   - Kiểm tra file hợp nhất `build/zephyr/zephyr.dts` và `build/zephyr/.config` xem overlay và Kconfig đã ăn đúng chưa.
   - Nếu IDE (VS Code / `clangd`) báo đỏ lỗi chưa define thiết bị, hãy build lại với `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON` để IDE cập nhật macro từ `devicetree_generated.h`.
