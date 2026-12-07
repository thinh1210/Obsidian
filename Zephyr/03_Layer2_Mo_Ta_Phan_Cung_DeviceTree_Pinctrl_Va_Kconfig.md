# Lớp 2: Mô Tả Phần Cứng (HWMv2, DeviceTree, YAML Bindings, Pinctrl) & Kconfig

> [!NOTE] Vị trí trong Kiến trúc Phân tầng
> Lớp 2 là **bộ não cấu hình** của Zephyr RTOS. Tại đây, toàn bộ phần cứng vật lý (địa chỉ thanh ghi, chân GPIO, xung nhịp, bus I2C/SPI, phân vùng Flash) và các tính năng phần mềm được khai báo tách biệt hoàn toàn khỏi mã nguồn C ứng dụng, giúp code có tính khả chuyển cao giữa các dòng chip.

---

## 1. Hardware Model v2 (HWMv2 — Chuẩn Zephyr v3.6+ / v4.x)

Từ Zephyr v3.6 trở đi (bao gồm toàn bộ nhánh v4.x), Zephyr chuyển sang mô hình phần cứng **Hardware Model v2 (HWMv2)** nhằm chuẩn hóa cách đặt tên và phân tách kiến trúc CPU, SoC và Board:

```mermaid
graph LR
    Arch["1. Architecture (zephyr/arch/)\narm, arm64, riscv, xtensa, x86, posix"]
    SoC["2. SoC & Series (zephyr/soc/<vendor>/)\nnordic/nrf52/nrf52840\nst/stm32/stm32f4\nespressif/esp32s3"]
    Board["3. Board (zephyr/boards/<vendor>/<board>/)\nseeed/xiao_ble\nnordic/nrf52840dk\nst/nucleo_f411re"]
    Shield["4. Shield (zephyr/boards/shields/)\nBo mở rộng cắm ngoài (màn hình, LoRa, sensor)"]

    Arch --> SoC --> Board
    Shield -. "Cộng thêm overlay lúc build\n(--shield ...)" .-> Board
```

### Giải mã cú pháp Target Board mới: `<board>/<soc>/<variant>`
Khi build trên Zephyr v4.x, tên board có dạng phân cấp bằng dấu `/` (gọi là **Board Qualifiers**):
* `xiao_ble/nrf52840` : Board Seeed XIAO BLE bản tiêu chuẩn dùng SoC nRF52840.
* `xiao_ble/nrf52840/sense` : Biến thể **Sense** của board XIAO BLE (có thêm cảm biến IMU LSM6DS3TR-C và Micro PDM).
* `esp32s3_devkitc/esp32s3/procpu` : Board ESP32-S3 DevKitC nhắm tới nhân chính (`procpu`).
* Lệnh tra cứu danh sách board hỗ trợ: `west boards` hoặc `west boards -f "{name}: {qualifiers}" | grep xiao`.

> [!IMPORTANT] Thay đổi đường dẫn thư mục so với tài liệu cũ (HWMv1)
> Trong các tài liệu Zephyr cũ (trước v3.6), board nằm ở `zephyr/boards/<arch>/<board>/` (ví dụ `boards/arm/xiao_ble/`). Hiện nay toàn bộ board được sắp xếp theo **tên nhà sản xuất (vendor)**: `zephyr/boards/<vendor>/<board>/` (ví dụ `zephyr/boards/seeed/xiao_ble/`).

---

## 2. Bản Chất DeviceTree Trong Zephyr (Khác Biệt Cốt Lõi Với Linux)

Cú pháp DeviceTree (`.dts`, `.dtsi`, `.overlay`) của Zephyr giống với Linux Kernel, nhưng **cách thực thi bên dưới hoàn toàn khác**:

| Tiêu chí | Embedded Linux DeviceTree | Zephyr RTOS DeviceTree |
| :--- | :--- | :--- |
| **Định dạng sau biên dịch** | File nhị phân `.dtb` (Device Tree Blob) | Tệp header C **`devicetree_generated.h`** (chỉ gồm `#define`) |
| **Thời điểm đọc thông tin** | **Runtime** (Bootloader nạp `.dtb` vào RAM, Linux Kernel chạy code C để parse `.dtb` khi khởi động) | **Compile-time** (Trình tiền xử lý C thay thế toàn bộ `DT_*` thành hằng số ngay lúc dịch code) |
| **Chi phí RAM / Flash** | Tốn bộ nhớ chứa `.dtb` + code parser `libfdt` | **0 byte RAM** để parse lúc chạy! Tối ưu hóa dead-code ngay từ compiler |
| **Phát hiện lỗi** | Sai tên thuộc tính hoặc sai kiểu dữ liệu có thể chỉ phát hiện khi boot Kernel (`probe` lỗi) | Sai tên node hoặc thiếu thuộc tính **báo lỗi biên dịch (Compile Error) ngay lập tức** |

---

## 3. Giải Phẫu Cú Pháp DeviceTree (`.dtsi`, `.dts`, `.overlay`)

Một hệ thống DeviceTree hoàn chỉnh cho ứng dụng là sự kế thừa và ghi đè theo chuỗi 4 tầng:

```text
1. <soc>.dtsi        (Ví dụ: nrf52840.dtsi — Khai báo toàn bộ khối phần cứng nội chip ở trạng thái "disabled")
       ↓ kế thừa (#include)
2. <board>.dts       (Ví dụ: xiao_ble_nrf52840_sense.dts — Nối chân pinctrl, bật UART/I2C/LED có sẵn trên mạch)
       ↓ ghi đè
3. <shield>.overlay  (Tùy chọn — Nếu gắn thêm board mở rộng Shield bên ngoài)
       ↓ ghi đè cuối cùng (Quyền lực cao nhất)
4. app.overlay       (Trong thư mục ứng dụng — Bật/tắt ngoại vi, thêm cảm biến ngoài, đổi phân vùng Flash)
```

### Giải phẫu một đoạn mã DeviceTree chuẩn:

```dts
/ {
    /* 1. /aliases: Đặt biệt danh chung để code C không phụ thuộc tên node cụ thể */
    aliases {
        led0 = &my_status_led;
        my-sensor-bus = &i2c0;
    };

    /* 2. /chosen: Chỉ định thiết bị cốt lõi cho hệ điều hành Zephyr */
    chosen {
        zephyr,console = &uart0;        /* Cổng xuất printk() */
        zephyr,shell-uart = &uart0;     /* Cổng chạy Shell CLI */
        zephyr,sram = &sram0;           /* Vùng RAM chính */
        zephyr,code-partition = &slot0_partition; /* Vùng Flash đặt code chạy */
    };

    leds {
        compatible = "gpio-leds";
        my_status_led: led_0 {          /* "my_status_led" là Node Label; "led_0" là Node Name */
            gpios = <&gpio0 26 GPIO_ACTIVE_LOW>;
        };
    };
};

/* 3. Ghi đè node có sẵn bằng Phandle (&label) trong app.overlay */
&i2c0 {
    status = "okay";                    /* Kích hoạt bộ I2C0 vốn đang "disabled" trong .dtsi */
    clock-frequency = <I2C_BITRATE_FAST>;

    /* Khai báo thiết bị con nằm trên bus I2C0 tại địa chỉ 0x76 */
    bme280: bme280@76 {                 /* Unit address "@76" phải khớp với thuộc tính reg = <0x76> */
        compatible = "bosch,bme280";    /* Từ khóa vàng liên kết tới YAML Binding & Driver */
        reg = <0x76>;
        status = "okay";
    };
};

/* 4. Tắt ngoại vi hoặc xóa thuộc tính không dùng */
&qspi {
    status = "disabled";
};
```

> [!TIP] Phân biệt Node Label (`&i2c0`) và Node Path (`/soc/i2c@40003000`)
> * **Node Path**: Đường dẫn đầy đủ từ gốc `/`.
> * **Node Label** (`i2c0:` đứng trước tên node): Là bí danh rút gọn duy nhất trên toàn cây DeviceTree. Khi viết trong `.overlay`, ta dùng ký hiệu **Phandle `&i2c0 { ... };`** để nhảy thẳng tới node đó và ghi đè thuộc tính mà không cần viết lại cây phân cấp từ gốc `/`.

---

## 4. Giải Phẫu YAML Bindings (`zephyr/dts/bindings/`) — "Từ Điển Kiểm Chuẩn"

Đây là điểm khác biệt rất lớn với những ai chỉ quen viết DeviceTree cho Linux kiểu đơn giản: **Trong Zephyr, nếu một node có `compatible = "hang,chip"`, bắt buộc phải tồn tại một tệp `.yaml` khớp tên tương ứng trong `dts/bindings/`**. Nếu không có file `.yaml`, quá trình Pha 1 (`edtlib`) sẽ báo lỗi ngay lập tức và **từ chối sinh `devicetree_generated.h`**!

### Tại sao Zephyr cần YAML Bindings?
Bởi vì script Python `edtlib` phải biết **kiểu dữ liệu chính xác** (số nguyên `int`, chuỗi `string`, mảng `array`, `phandle-array`...) của từng thuộc tính để sinh ra đúng macro C trong `devicetree_generated.h`.

### Ví dụ giải phẫu một tệp Binding (`zephyr/dts/bindings/pwm/nordic,nrf-pwm.yaml` & `i2c-device`):

```yaml
description: Bosch BME280 integrated environmental sensor (I2C)

# Khớp chính xác với chuỗi compatible = "bosch,bme280" trong .dts
compatible: "bosch,bme280"

# Kế thừa toàn bộ quy tắc của một thiết bị I2C chuẩn (như bắt buộc phải có reg = <addr>)
include: [sensor-device.yaml, i2c-device.yaml]

properties:
  # Ví dụ định nghĩa thêm chân ngắt GPIO (không bắt buộc)
  irq-gpios:
    type: phandle-array
    required: false
    description: Interrupt pin connected to the sensor
```

### Ý nghĩa của `*-cells` và `phandle-array` (Tại sao viết `gpios = <&gpio0 26 GPIO_ACTIVE_LOW>;`?)
Khi một node tham chiếu tới controller khác (như GPIO controller, PWM controller, ADC controller), controller đó quy định số lượng tham số đi kèm bằng thuộc tính `#*-cells`:
* Trên node `&gpio0`, binding quy định `#gpio-cells = <2>;` (2 ô số sau `&gpio0`):
  * Ô 1: Số hiệu chân (`26`)
  * Ô 2: Cờ cấu hình chân (`GPIO_ACTIVE_LOW` hoặc `GPIO_ACTIVE_HIGH | GPIO_PULL_UP`)
  * Kết hợp lại trong `.dts`: `gpios = <&gpio0 26 GPIO_ACTIVE_LOW>;`
* Trên node `&pwm0`, binding quy định `#pwm-cells = <3>;` (3 ô số sau `&pwm0`):
  * Ô 1: Kênh PWM (`0`)
  * Ô 2: Chu kỳ mặc định tính bằng nanosecond (`PWM_MSEC(20)`)
  * Ô 3: Cực tính (`PWM_POLARITY_INVERTED` hoặc `PWM_POLARITY_NORMAL`)
  * Kết hợp lại trong `.dts`: `pwms = <&pwm0 0 PWM_MSEC(20) PWM_POLARITY_INVERTED>;`

---

## 5. Subsystem `pinctrl` (Pin Control) — Tách Biệt Cấu Hình Chân Vật Lý

Thay vì nhồi cấu hình chân TX/RX/SDA/SCL vào ngay trong node ngoại vi hoặc trong code C như các SDK truyền thống, Zephyr tập trung toàn bộ cấu hình **Pin Multiplexing** vào node `&pinctrl` theo trạng thái hoạt động:

```dts
&pinctrl {
    /* Trạng thái "default" khi thiết bị đang hoạt động bình thường */
    i2c0_default: i2c0_default {
        group1 {
            psels = <NRF_PSEL(TWIM_SDA, 0, 4)>,
                    <NRF_PSEL(TWIM_SCL, 0, 5)>;
            bias-pull-up;               /* Bật điện trở kéo lên nội */
        };
    };

    /* Trạng thái "sleep" khi chuyển sang chế độ tiết kiệm điện (Power Management) */
    i2c0_sleep: i2c0_sleep {
        group1 {
            psels = <NRF_PSEL(TWIM_SDA, 0, 4)>,
                    <NRF_PSEL(TWIM_SCL, 0, 5)>;
            low-power-enable;           /* Ngắt buffer chân để chống rò dòng! */
        };
    };
};

&i2c0 {
    pinctrl-0 = <&i2c0_default>;        /* Trạng thái 0: default */
    pinctrl-1 = <&i2c0_sleep>;          /* Trạng thái 1: sleep */
    pinctrl-names = "default", "sleep";
    status = "okay";
};
```

> [!IMPORTANT] Giá trị của `pinctrl-1 = "sleep"`
> Khi bật **Device Runtime PM** hoặc **System Power Management** (Lớp 5), driver của Zephyr sẽ tự động gọi `pinctrl_apply_state(dev, PINCTRL_STATE_SLEEP)` trước khi MCU đi ngủ để ngắt các chân I2C/UART/SPI, giảm dòng tiêu thụ từ hàng trăm µA xuống chỉ còn vài µA mà code ứng dụng không cần tự can thiệp thanh ghi GPIO!

---

## 6. Từ Điển Macro C Truy Xuất DeviceTree (`<zephyr/devicetree.h>`)

Vì toàn bộ DeviceTree đã trở thành hằng số trong `devicetree_generated.h`, mã nguồn C dùng bộ macro `DT_*` để lấy ra định danh node (Node Identifier) và các thuộc tính:

### A. 5 Cách lấy Node Identifier (Định danh Node tại thời điểm compile)

| Macro | Ý Nghĩa | Ví dụ thực tế |
| :--- | :--- | :--- |
| **`DT_NODELABEL(label)`** | Lấy node theo nhãn trực tiếp | `DT_NODELABEL(i2c0)` hoặc `DT_NODELABEL(bme280)` |
| **`DT_ALIAS(alias)`** | Lấy node theo tên trong `/aliases` (viết thường, đổi `-` thành `_`) | `DT_ALIAS(led0)`, `DT_ALIAS(pwm_led0)` |
| **`DT_CHOSEN(prop)`** | Lấy node được gán trong `/chosen` | `DT_CHOSEN(zephyr_console)` |
| **`DT_PATH(node1, node2)`** | Lấy node theo đường dẫn tuyệt đối từ gốc `/` | `DT_PATH(soc, i2c_40003000)` |
| **`DT_INST(inst, compat)`** | Dùng bên trong **Driver**: lấy instance thứ `inst` (0, 1, 2...) có chuỗi `compat` | `DT_INST(0, bosch_bme280)` *(kèm `#define DT_DRV_COMPAT`)* |

### B. Các Macro đọc thuộc tính & Spec Macros (Khuyên dùng trong ứng dụng)

1. **Kiểm tra trạng thái tồn tại lúc compile:**
   * `DT_NODE_HAS_STATUS(node_id, okay)` $\rightarrow$ Trả về `1` nếu node tồn tại và có `status = "okay"`.
2. **Đọc thông số phần cứng thô (dùng khi viết Driver hoặc gọi HAL trực tiếp):**
   * `DT_REG_ADDR(node_id)`: Địa chỉ thanh ghi vật lý (VD: `0x40003000`).
   * `DT_IRQN(node_id)`: Số hiệu ngắt phần cứng (IRQ number).
   * `DT_IRQ(node_id, priority)`: Mức độ ưu tiên ngắt khai báo trong DTS.
   * `DT_PROP(node_id, prop_name)`: Đọc bất kỳ thuộc tính nào (VD: `DT_PROP(DT_NODELABEL(i2c0), clock_frequency)`).
3. **Họ Macro `*_DT_SPEC_GET` (Đóng gói đầy đủ struct cấu hình trong 1 dòng):**
   * Thay vì phải gọi rời rạc `device` + số chân + cờ flags, Zephyr đóng gói sẵn vào một `struct *_dt_spec`:
   * `GPIO_DT_SPEC_GET(DT_ALIAS(led0), gpios)` $\rightarrow$ `struct gpio_dt_spec` (chứa `port`, `pin`, `dt_flags`).
   * `I2C_DT_SPEC_GET(DT_NODELABEL(bme280))` $\rightarrow$ `struct i2c_dt_spec` (chứa `bus`, `addr`).
   * `SPI_DT_SPEC_GET(DT_NODELABEL(my_spi_dev), SPI_WORD_SET(8), 0)` $\rightarrow$ `struct spi_dt_spec`.
   * `PWM_DT_SPEC_GET(DT_ALIAS(pwm_led0))` $\rightarrow$ `struct pwm_dt_spec` (chứa `dev`, `channel`, `period`, `flags`).
   * `ADC_DT_SPEC_GET(DT_PATH(zephyr_user))` $\rightarrow$ `struct adc_dt_spec`.

---

## 7. Hệ Thống Kconfig & Cầu Nối Tự Động Với DeviceTree

### Phân vai rạch ròi giữa DeviceTree và Kconfig:
* **DeviceTree** mô tả phần cứng (Tĩnh theo sơ đồ mạch): *"Con BME280 nối vào I2C0 địa chỉ 0x76"*.
* **Kconfig** cấu hình phần mềm (Linh hoạt theo tính năng firmware): *"Tôi có biên dịch driver Sensor vào firmware không? Kích thước Stack của Main Thread là 2048 hay 4096 byte? Bật Log mức Debug hay Info?"*

### Thứ tự ưu tiên ghi đè Kconfig (Từ thấp đến cao):
1. Giá trị mặc định (`default`) trong các file `Kconfig` của Zephyr.
2. Cấu hình SoC & Board (`<board>_defconfig`).
3. File **`prj.conf`** của ứng dụng bạn.
4. File cấu hình theo board trong ứng dụng **`boards/<board>.conf`** (tự động nạp nếu tồn tại!).
5. Các file truyền qua `-DEXTRA_CONF_FILE=...` (quyền lực cao nhất).

### Cơ chế "Cầu nối Tự động" giữa DeviceTree và Kconfig (`DT_HAS_*_ENABLED`)
Một người mới thường thắc mắc: *"Tại sao đôi lúc mình chỉ sửa `app.overlay` thành `status = "okay"` mà không ghi `CONFIG_PWM_NRFX=y` vào `prj.conf`, driver vẫn tự động được biên dịch?"*

Câu trả lời nằm ở cơ chế liên kết thông minh này:
1. Trong Pha 1 Build, khi `edtlib` thấy ít nhất một node có `compatible = "nordic,nrf-pwm"` mang `status = "okay"`, nó tự động sinh ra một cờ Kconfig ẩn tên là **`DT_HAS_NORDIC_NRF_PWM_ENABLED = y`** (viết hoa toàn bộ, đổi dấu `,` và `-` thành `_`).
2. Trong file `zephyr/drivers/pwm/Kconfig.nrfx`, tác giả driver viết sẵn:
   ```kconfig
   config PWM_NRFX
       bool "nRF PWM driver"
       default y
       depends on DT_HAS_NORDIC_NRF_PWM_ENABLED
   ```
3. Do đó, bạn **chỉ cần bật công tắc tổng của Subsystem** trong `prj.conf` (ví dụ `CONFIG_PWM=y`, `CONFIG_I2C=y`, `CONFIG_SENSOR=y`), còn **driver cụ thể cho từng chip (`CONFIG_PWM_NRFX`, `CONFIG_BME280`, `CONFIG_I2C_NRFX`) sẽ tự động được kéo vào biên dịch** miễn là bạn đã bật `status = "okay"` trong `.overlay`!

---

## Điểm Cần Nhớ Của Lớp 2
1. Zephyr biên dịch toàn bộ `.dts` + `.overlay` + `.yaml` thành **C macros (`devicetree_generated.h`)** lúc compile, tốn **0 byte RAM** để parse lúc chạy.
2. Mọi node dùng chuỗi `compatible` đều phải có **YAML Binding** trong `dts/bindings/` để Zephyr biết kiểu dữ liệu thuộc tính và `#*-cells`.
3. `pinctrl-0` (`default`) và `pinctrl-1` (`sleep`) giúp tách cấu hình chân vật lý ra khỏi code ứng dụng và tự động tiết kiệm điện khi ngủ.
4. Chỉ cần bật Subsystem tổng trong `prj.conf` (`CONFIG_SENSOR=y`, `CONFIG_PWM=y`), còn các driver con thường tự động bật nhờ biến `DT_HAS_<COMPAT>_ENABLED` từ DeviceTree.

👉 **Bước tiếp theo:** Tìm hiểu cách Zephyr biến các mô tả ở Lớp 2 thành đối tượng `struct device` chạy trước `main()`, cũng như **cách truy cập Ngoại vi Đặc biệt và xử lý Thiết bị Chưa được Hỗ trợ** tại [Lớp 3: Mô hình Device Driver, Init Levels & Ngoại vi Đặc biệt](./04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md).
