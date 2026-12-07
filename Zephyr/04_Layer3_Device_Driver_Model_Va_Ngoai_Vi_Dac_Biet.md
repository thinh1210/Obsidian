# Lớp 3: Mô Hình Driver (`struct device`), Init Levels, Ngoại Vi Đặc Biệt & Thiết Bị Chưa Hỗ Trợ

> [!NOTE] Vị trí trong Kiến trúc Phân tầng
> Lớp 3 là cầu nối giữa **Phần cứng (DeviceTree ở Lớp 2)** và **Mã nguồn Ứng dụng**. Chương này giải thích cơ chế hoạt động bên dưới của một Zephyr Driver, đồng thời trả lời triệt để hai câu hỏi thực chiến quan trọng nhất:
> 1. *Ngoại vi đặc biệt của chip (không có API chuẩn của Zephyr) thì truy cập như thế nào?*
> 2. *Có phải mọi thiết bị/IC ngoài đều đã có driver sẵn không? Khi gặp IC chưa được hỗ trợ thì làm gì?*

---

## 1. Giải Phẫu Mô Hình Thiết Bị (`struct device`) — Tách Biệt ROM & RAM

Để vừa đạt tính đa hình (Polymorphism — dùng chung 1 API như `i2c_transfer()` cho mọi chip) vừa tiết kiệm từng byte SRAM trên vi điều khiển, Zephyr thiết kế mọi driver xoay quanh một cấu trúc tĩnh đặt tên là **`const struct device`** (định nghĩa trong `<zephyr/device.h>`):

```mermaid
graph LR
    subgraph ROM["BỘ NHỚ FLASH / ROM (Chỉ đọc - const)"]
        Dev["const struct device\n(Sinh ra bởi DEVICE_DT_DEFINE)"]
        Cfg["const struct my_config\n(Địa chỉ reg, chân GPIO, baudrate từ DTS)"]
        API["const struct my_driver_api\n(Bảng hàm ảo vtable: .read, .write...)"]
        Ops["struct device_ops\n(.init -> hàm khởi tạo lúc boot)"]
        Dev -->|".config"| Cfg
        Dev -->|".api"| API
        Dev -->|".ops"| Ops
    end

    subgraph RAM["BỘ NHỚ SRAM (Có thể ghi - mutable)"]
        State["struct device_state\n(.initialized = true/false, .init_res = errno)"]
        Data["struct my_data\n(Biến runtime, k_mutex, buffer tạm...)"]
        Dev -->|".state"| State
        Dev -->|".data"| Data
    end
```

### Tại sao tách `config` (ROM) và `data` (RAM) lại thiên tài?
* Mọi thông số cố định lấy từ DeviceTree (như địa chỉ thanh ghi `0x40003000`, chân CS, địa chỉ I2C `0x76`) đều nằm ở `const struct *_config` trên **Flash (ROM)**, **không tốn một byte RAM nào**.
* Chỉ những biến thực sự thay đổi trong lúc chạy (cờ `initialized`, `k_mutex` khóa bus, con trỏ buffer DMA) mới nằm ở `struct *_data` trên **SRAM**.
* Không hề dùng `malloc()` lúc khởi động: Linker gom toàn bộ `const struct device` vào một vùng nhớ liên tiếp trong Flash. Khi bạn gọi `DEVICE_DT_GET(DT_NODELABEL(i2c0))`, trình biên dịch chỉ lấy địa chỉ cố định của `struct device` đó.

---

## 2. Chuỗi Khởi Tạo Hệ Thống (5 Boot Initialization Levels) Trước `main()`

Trong lập trình Bare-metal hay STM32Cube, bạn phải tự gọi `MX_GPIO_Init()`, `MX_I2C1_Init()` ở đầu `main()`. Trong Zephyr, **Kernel tự động khởi tạo toàn bộ driver và dịch vụ trước khi hàm `main()` của bạn được gọi**, theo một lịch trình **5 Cấp độ Khởi tạo (Init Levels)** quy định trong `<zephyr/init.h>`:

```mermaid
flowchart LR
    Reset["Reset_Handler()\n(Assembly startup)"] --> CStart["z_cstart()\n(Copy .data, xóa .bss)"]
    CStart --> L1["1. EARLY\n(Kiến trúc CPU, SoC sớm)"]
    L1 --> L2["2. PRE_KERNEL_1\n(Clock, Pinmux, UART Console sớm)\nChưa có Scheduler/Thread"]
    L2 --> L3["3. PRE_KERNEL_2\n(Dịch vụ tiền nhân khác)\nChưa có Scheduler/Thread"]
    L3 --> Sched["Khởi động RTOS Scheduler\n& Enable Interrupts"]
    Sched --> L4["4. POST_KERNEL\n(I2C, SPI, QSPI Flash, Sensor,\nUSB, PM — Dùng được Mutex/IRQ!)"]
    L4 --> L5["5. APPLICATION\n(Dịch vụ app / Init cuối trước main)"]
    L5 --> Main["Tạo Main Thread -> int main(void)"]
```

### Quy tắc sắp xếp thứ tự khởi tạo & ý nghĩa của `device_is_ready()`
1. Trong cùng một Level (ví dụ `POST_KERNEL`), các driver được sắp xếp tăng dần theo **Priority (từ `0` đến `999`)**:
   * Ví dụ: Bus Controller (`i2c0`) thường khởi tạo ở `POST_KERNEL` mức `CONFIG_I2C_INIT_PRIORITY` (`50`), còn cảm biến nối trên bus đó (`bme280`) khởi tạo ở `POST_KERNEL` mức `CONFIG_SENSOR_INIT_PRIORITY` (`90`) để đảm bảo bus I2C đã sẵn sàng trước khi cảm biến giao tiếp!
2. **Tại sao bắt buộc phải kiểm tra `device_is_ready(dev)` trong `main()`?**
   * Dù driver thất bại ở pha `POST_KERNEL` (ví dụ: cảm biến chưa cắm dây nên trả về `-EIO` lúc khởi tạo), Zephyr không crash ngay mà ghi mã lỗi vào `dev->state->init_res` và đặt `dev->state->initialized = false`.
   * Do đó, ở đầu `main()`, gọi `device_is_ready(dev)` (hoặc `gpio_is_ready_dt()`, `i2c_is_ready_dt()`) sẽ kiểm tra `dev->state->initialized && (dev->state->init_res == 0)` để báo lỗi an toàn.
   * Ngược lại, **nếu một driver ở `POST_KERNEL` bị treo vòng lặp vô tận** (VD: đợi phần cứng ngoại vi không phản hồi), chip sẽ bị treo **trước cả khi kịp in dòng `main()` đầu tiên**!

---

## 3. Cách Dùng Các Ngoại Vi Bình Thường (Standard Subsystems Qua DTS)

Với các ngoại vi phổ thông mà phần cứng nào cũng có (GPIO, I2C, SPI, UART, PWM, ADC, Sensor), Zephyr chuẩn hóa thành các **Subsystem API** nằm trong `zephyr/include/zephyr/drivers/`. Bạn **chỉ cần khai báo chân và thông số trong `.overlay`**, bật `CONFIG_*=y` trong `prj.conf` và gọi API chung:

| Ngoại vi | Header chuẩn | Spec Macro từ DTS | Hàm thực thi tiêu biểu |
| :--- | :--- | :--- | :--- |
| **GPIO** | `<zephyr/drivers/gpio.h>` | `GPIO_DT_SPEC_GET(node, gpios)` | `gpio_pin_configure_dt()`, `gpio_pin_toggle_dt()`, `gpio_init_callback()` |
| **I2C** | `<zephyr/drivers/i2c.h>` | `I2C_DT_SPEC_GET(node)` | `i2c_write_dt()`, `i2c_read_dt()`, `i2c_reg_read_byte_dt()`, `i2c_burst_read_dt()` |
| **SPI** | `<zephyr/drivers/spi.h>` | `SPI_DT_SPEC_GET(node, op, delay)` | `spi_transceive_dt()`, `spi_write_dt()`, `spi_read_dt()` |
| **UART** | `<zephyr/drivers/uart.h>` | `DEVICE_DT_GET(DT_NODELABEL(uart0))` | Polling (`uart_poll_out`), Ngắt (`uart_irq_callback_set`), DMA Async (`uart_tx`/`uart_rx_enable`) |
| **PWM** | `<zephyr/drivers/pwm.h>` | `PWM_DT_SPEC_GET(node)` | `pwm_set_dt()`, `pwm_set_pulse_dt()` |
| **ADC** | `<zephyr/drivers/adc.h>` | `ADC_DT_SPEC_GET(node)` | `adc_channel_setup_dt()`, `adc_read_dt()`, `adc_raw_to_millivolts_dt()` |
| **Sensor** | `<zephyr/drivers/sensor.h>` | `DEVICE_DT_GET(DT_NODELABEL(imu))` | `sensor_sample_fetch()`, `sensor_channel_get()` (trả về `struct sensor_value`) |

---

## 4. CHUYÊN ĐỀ 1: Khi Gặp "Ngoại Vi Đặc Biệt" Bên Trong MCU Thì Truy Cập Như Thế Nào?

### Bản chất vấn đề
API chuẩn của Zephyr được thiết kế theo **mẫu số chung nhỏ nhất** để chạy được trên nhiều hãng chip. Tuy nhiên, mỗi hãng bán dẫn đều có những **khối phần cứng "đặc sản" độc quyền** hoặc những chế độ chạy tốc độ cao mà API chuẩn của Zephyr chưa bao phủ:
* **Nordic nRF52 / nRF53 / nRF54:** **PPI / DPPI** (Programmable Peripheral Interconnect — nối thẳng Event của Timer/Comparator sang Task của GPIOTE/SAADC để chạy tự động không cần CPU), **GPIOTE Task/Event**, **TIMER/COUNTER** tốc độ cao, **SAADC** lấy mẫu liên tục bằng PPI, **RADIO** giao thức riêng (ESB / 2.4GHz thô), **NFCT**.
* **STM32:** **HRTIM** (Timer độ phân giải pico-giây cho bộ nguồn số), **CORDIC / FMAC** (tăng tốc toán học phần cứng), chế độ **Encoder/Master-Slave** phức tạp của Timer.
* **RP2040 / RP2350 & ESP32:** **PIO State Machines** (máy trạng thái lập trình được trên RP2040), **RMT** (Remote Control Transceiver tạo xung chính xác nano-giây trên ESP32), **PCNT** (Pulse Counter).

Khi gặp các ngoại vi này, bạn có **3 con đường truy cập chính thức** trong Zephyr:

### Con đường 1 (Phổ biến & Khuyên dùng): Gọi trực tiếp Vendor HAL từ `modules/hal/` (`nrfx_*`, `STM32 LL_*`)
Như đã biết ở **Lớp 0**, Zephyr tải sẵn thư viện gốc của hãng (ví dụ `modules/hal/nordic/nrfx/` cho chip Nordic hoặc `modules/hal/stm32/` cho STM32). Bạn hoàn toàn có thể gọi thẳng API `nrfx_*` hoặc `LL_*` trong code C ứng dụng, miễn là tuân thủ **3 Quy Tắc Sống Còn** sau:

> [!CAUTION] 3 Quy tắc sống còn khi dùng Vendor HAL (`nrfx` / `LL`) trực tiếp trong Zephyr
> 1. **Tránh xung đột quyền sở hữu (Hardware Ownership Conflict):** Một khối phần cứng chỉ được phép do **Zephyr Driver HOẶC code HAL trực tiếp** điều khiển — không bao giờ cả hai cùng lúc! Nếu bạn dùng `nrfx_gpiote` hoặc `nrfx_timer1` trực tiếp, hãy tắt driver Zephyr tương ứng (`CONFIG_GPIO=n` hoặc giữ `status = "disabled"` / tắt `CONFIG_COUNTER` đối với `timer1`).
> 2. **Tuyệt đối không tự viết hàm `void TIMER1_IRQHandler(void)`:** Vector Table trong Zephyr do Kernel quản lý tập trung. Bạn phải nối hàm xử lý ngắt của Vendor HAL vào bảng vector của Zephyr bằng macro **`IRQ_CONNECT(...)`** (hoặc `IRQ_DIRECT_CONNECT(...)` cho ngắt Zero-latency siêu nhanh).
> 3. **Vẫn mượn DeviceTree để lấy thông số phần cứng:** Dùng `DT_IRQN()`, `DT_IRQ(..., priority)`, `NRF_DT_GPIOS_TO_PSEL()` thay vì gõ số cổng/ngắt cứng để giữ tính nhất quán với sơ đồ mạch.

#### Ví dụ thực chiến: Dùng `nrfx_gpiote` + `nrfx_gppi` (PPI) trên nRF52840 để phần cứng tự đảo LED khi nhấn nút (**0% CPU Load!**)
*(Trích xuất và chuẩn hóa theo mẫu chính thức `zephyr/samples/boards/nordic/nrfx/`)*

File `prj.conf`:
```kconfig
# Tắt driver GPIO của Zephyr để tránh tranh chấp trực tiếp với khối GPIOTE phần cứng
CONFIG_GPIO=n
# Bật trực tiếp thư viện HAL của Nordic (nrfx)
CONFIG_NRFX_GPIOTE=y
CONFIG_NRFX_GPPI=y
CONFIG_LOG=y
```

File `src/main.c`:
```c
#include <zephyr/kernel.h>
#include <zephyr/irq.h>
#include <zephyr/logging/log.h>

/* Include trực tiếp Vendor HAL của Nordic từ modules/hal/nordic */
#include <gpiote_nrfx.h>
#include <nrfx_gpiote.h>
#include <helpers/nrfx_gppi.h>

LOG_MODULE_REGISTER(nrfx_ppi_demo, LOG_LEVEL_INF);

/* Vẫn dùng Macro DeviceTree để đọc số chân & node GPIOTE chuẩn theo mạch! */
#define INPUT_PIN   NRF_DT_GPIOS_TO_PSEL(DT_ALIAS(sw0), gpios)
#define OUTPUT_PIN  NRF_DT_GPIOS_TO_PSEL(DT_ALIAS(led0), gpios)
#define GPIOTE_INST NRF_DT_GPIOTE_INST(DT_ALIAS(sw0), gpios)
#define GPIOTE_NODE DT_NODELABEL(_CONCAT(gpiote, GPIOTE_INST))

static void button_handler(nrfx_gpiote_pin_t pin, nrfx_gpiote_trigger_t trigger, void *ctx)
{
    LOG_INF("Ngat GPIOTE da kich hoat tren chan %d", pin);
}

int main(void)
{
    nrfx_err_t err;
    uint8_t in_ch, out_ch;
    nrfx_gppi_handle_t ppi_handle;
    static nrfx_gpiote_t *gpiote = &GPIOTE_NRFX_INST_BY_NODE(GPIOTE_NODE);

    /* QUY TẮC 2: Đăng ký ngắt của nrfx vào bảng Vector của Zephyr bằng IRQ_CONNECT */
    IRQ_CONNECT(DT_IRQN(GPIOTE_NODE),
                DT_IRQ(GPIOTE_NODE, priority),
                nrfx_gpiote_irq_handler,
                &GPIOTE_NRFX_INST_BY_NODE(GPIOTE_NODE), 0);

    err = nrfx_gpiote_init(gpiote, 0);
    if (err != 0) {
        return 0;
    }

    /* Cấp phát 1 kênh sự kiện (Input) và 1 kênh tác vụ (Output Toggle) */
    nrfx_gpiote_channel_alloc(gpiote, &in_ch);
    nrfx_gpiote_channel_alloc(gpiote, &out_ch);

    static const nrf_gpio_pin_pull_t pull = NRF_GPIO_PIN_PULLUP;
    nrfx_gpiote_trigger_config_t trig_cfg = { .trigger = NRFX_GPIOTE_TRIGGER_HITOLO, .p_in_channel = &in_ch };
    static const nrfx_gpiote_handler_config_t hdl_cfg = { .handler = button_handler };
    nrfx_gpiote_input_pin_config_t in_cfg = {
        .p_pull_config = &pull, .p_trigger_config = &trig_cfg, .p_handler_config = &hdl_cfg
    };
    nrfx_gpiote_input_configure(gpiote, INPUT_PIN, &in_cfg);

    static const nrfx_gpiote_output_config_t out_cfg = {
        .drive = NRF_GPIO_PIN_S0S1, .input_connect = NRF_GPIO_PIN_INPUT_DISCONNECT, .pull = NRF_GPIO_PIN_NOPULL
    };
    const nrfx_gpiote_task_config_t task_cfg = {
        .task_ch = out_ch, .polarity = NRFX_GPIOTE_POLARITY_TOGGLE, .init_val = 1
    };
    nrfx_gpiote_output_configure(gpiote, OUTPUT_PIN, &out_cfg, &task_cfg);

    nrfx_gpiote_trigger_enable(gpiote, INPUT_PIN, true);
    nrfx_gpiote_out_task_enable(gpiote, OUTPUT_PIN);

    /* Nối thẳng Event nút bấm -> Task đảo chân LED qua phần cứng (D)PPI */
    nrfx_gppi_conn_alloc(nrfx_gpiote_in_event_address_get(gpiote, INPUT_PIN),
                         nrfx_gpiote_out_task_address_get(gpiote, OUTPUT_PIN),
                         &ppi_handle);
    nrfx_gppi_conn_enable(ppi_handle);

    /* Ngay cả khi Thread chính sleep hoặc CPU bận, phần cứng vẫn tự đảo LED tức thì! */
    return 0;
}
```

> [!TIP] Ngắt siêu trễ bằng 0 (`Zero-Latency Interrupts`)
> Nếu bạn xử lý xung động cơ hoặc giao thức bit-banging thời gian thực nano-giây và không muốn bị trễ bởi cơ chế khóa ngắt của RTOS, Zephyr cung cấp cờ `CONFIG_ZERO_LATENCY_IRQS=y` kết hợp macro **`IRQ_DIRECT_CONNECT()`**. Ngắt này có độ ưu tiên phần cứng cao hơn cả Kernel Zephyr (tuy nhiên bên trong ISR này không được phép gọi các hàm đồng bộ như `k_sem_give`).

### Con đường 2: Dùng Header mở rộng đặc thù hãng của chính Zephyr
Với một số ngoại vi, bản thân driver của Zephyr đã viết sẵn các hàm phụ trợ mở rộng nằm ở `zephyr/include/zephyr/drivers/<loại>/` (ví dụ `<zephyr/drivers/gpio/gpio_nrfx.h>` giúp lấy địa chỉ Task/Event của chân GPIO mà không cần tắt `CONFIG_GPIO=y`, hoặc `<zephyr/drivers/adc/adc_nrfx_saadc.h>`). Hãy luôn kiểm tra thư mục header này trước khi phải viết lại toàn bộ bằng HAL.

### Con đường 3: Truy cập Thanh ghi Vật lý Trực tiếp (MMIO / CMSIS Struct)
Trong những tình huống cực kỳ tối giản (đọc thanh ghi `FICR`/`UICR` trên nRF, hoặc đọc thanh ghi cấu hình đặc biệt trên STM32):
* Có thể dùng thẳng struct CMSIS đi kèm HAL của chip: ví dụ `NRF_FICR->DEVICEID[0]` hoặc `NRF_POWER->RESETREAS`.
* Hoặc dùng API đọc/ghi thanh ghi chuẩn an toàn của Zephyr trong `<zephyr/sys/sys_io.h>`:
  ```c
  #include <zephyr/sys/sys_io.h>
  uint32_t val = sys_read32(DT_REG_ADDR(DT_NODELABEL(my_ip)) + OFFSET);
  sys_write32(val | BIT(0), DT_REG_ADDR(DT_NODELABEL(my_ip)) + OFFSET);
  ```

---

## 5. CHUYÊN ĐỀ 2: Có Phải Mọi Thiết Bị Đều Được Hỗ Trợ Sẵn? Làm Gì Khi Gặp Thiết Bị Mới?

**Câu trả lời dứt khoát là: KHÔNG.**
Mặc dù Zephyr có hàng trăm driver thiết bị ngoại vi (cảm biến, màn hình, EEPROM, RTC, PMIC...) trong `zephyr/drivers/`, nhưng thế giới linh kiện có hàng triệu mã IC. Trong thực tế làm sản phẩm, bạn sẽ liên tục gặp các cảm biến thế hệ mới, IC đo pin, IC mở rộng công suất hoặc mạch FPGA tự thiết kế **chưa hề có mặt trong cây mã nguồn Zephyr**.

Khi gặp một linh kiện/thiết bị ngoài chưa được hỗ trợ, đừng hoảng loạn — bạn có **3 Cấp độ giải quyết** tùy theo quy mô dự án:

```mermaid
flowchart TD
    Dev["Gặp IC / Thiết bị ngoài chưa có trong Zephyr"] --> Choice{"Chọn cấp độ tích hợp"}
    Choice -- "Nhanh nhất / Prototype" --> L1["Cấp độ 1: Application-Level Bus Access\n(Lấy node Bus i2c0/spi1 bằng DEVICE_DT_GET\nGọi thẳng i2c_write_read / spi_transceive)"]
    Choice -- "Gọn gàng / Quản lý chân bằng DTS" --> L2["Cấp độ 2: Khai báo Node con trong app.overlay\n(Dùng i2c_dt_spec / spi_dt_spec + gpio_dt_spec)"]
    Choice -- "Chuẩn công nghiệp / Tái sử dụng nhiều dự án" --> L3["Cấp độ 3: Viết Full Out-of-Tree Custom Driver\n+ Custom YAML Binding + DEVICE_DT_INST_DEFINE()"]
```

### Cấp độ 1: Giao tiếp trực tiếp qua Bus chuẩn ở tầng Ứng dụng (Nhanh nhất)
**Nguyên lý cốt lõi:** Con chip cảm biến X chưa được Zephyr hỗ trợ, nhưng **cái Bus I2C/SPI/UART nối vào con chip đó thì đã được Zephyr hỗ trợ hoàn chỉnh!**
Bạn không cần viết YAML Binding hay `.overlay` cho con IC X. Bạn chỉ cần bật bus `&i2c0` trong `.overlay`, rồi trong `main.c` gọi các hàm I2C/SPI theo đúng Datasheet của IC X:

```c
#include <zephyr/drivers/i2c.h>

#define MY_CHIP_ADDR 0x48
static const struct device *i2c_dev = DEVICE_DT_GET(DT_NODELABEL(i2c0));

int read_my_custom_chip(uint8_t reg, uint8_t *val)
{
    if (!device_is_ready(i2c_dev)) {
        return -ENODEV;
    }
    /* Giao tiếp trực tiếp thanh ghi của IC theo Datasheet */
    return i2c_write_read(i2c_dev, MY_CHIP_ADDR, &reg, 1, val, 1);
}
```

### Cấp độ 2: Khai báo thông số IC vào `app.overlay` bằng Generic Binding (`vnd,i2c-device` / `zephyr,spi-device`)
Nếu IC ngoài có nhiều thông số mạch (địa chỉ I2C, chân `INT`, chân `RESET`) và bạn muốn tách phần cứng ra khỏi code C cho sạch sẽ, nhưng chưa muốn viết cả một Custom Driver phức tạp:
1. Trong `app.overlay`, khai báo node con dùng binding chung có sẵn trong Zephyr:
   ```dts
   &i2c0 {
       status = "okay";
       my_ic: my_ic@48 {
           compatible = "vnd,i2c-device"; /* Binding chung có sẵn của Zephyr */
           reg = <0x48>;
       };
   };
   ```
   *(Với các chân phụ như `reset-gpios` hay `int-gpios`, bạn có thể khai báo vào node `/ { zephyr,user { ... }; };` vì binding `zephyr,user` cho phép thêm thuộc tính tùy ý mà không cần viết YAML mới!)*
2. Trong code C, lấy cấu hình cực kỳ gọn:
   ```c
   static const struct i2c_dt_spec dev_ic = I2C_DT_SPEC_GET(DT_NODELABEL(my_ic));
   // Khi đọc ghi chỉ cần: i2c_reg_read_byte_dt(&dev_ic, REG_ID, &val);
   ```

### Cấp độ 3: Viết Full Out-of-Tree Custom Driver & Custom YAML Binding Chuẩn Zephyr
Khi bạn muốn đóng gói một IC thành một **Driver chuyên nghiệp đúng chuẩn Zephyr** (tự động khởi tạo ở pha `POST_KERNEL`, hỗ trợ nhiều instance, tái sử dụng cho nhiều bo mạch và sản phẩm khác nhau mà không sửa vào nhân `zephyr/`), hãy tạo cấu trúc **Out-of-Tree Module / Driver** ngay trong dự án của bạn:

```text
my-app/
├── CMakeLists.txt
├── prj.conf
├── app.overlay
├── dts/bindings/sensor/
│   └── mycompany,super-sensor.yaml    # 1. File YAML Binding định nghĩa thuộc tính phần cứng
├── drivers/
│   ├── CMakeLists.txt                 # 2. CMake của thư mục driver
│   ├── Kconfig                        # 3. Định nghĩa CONFIG_SUPER_SENSOR
│   ├── super_sensor.h                 # 4. Header API (nếu không dùng Sensor API chuẩn)
│   └── super_sensor.c                 # 5. Mã nguồn Driver dùng DEVICE_DT_INST_DEFINE()
└── src/main.c
```

#### Bước 3.1: Viết file `dts/bindings/sensor/mycompany,super-sensor.yaml`
```yaml
description: Custom Super Sensor via I2C
compatible: "mycompany,super-sensor"
include: [sensor-device.yaml, i2c-device.yaml]

properties:
  drdy-gpios:
    type: phandle-array
    required: false
    description: Data ready interrupt GPIO
```

#### Bước 3.2: Viết file `drivers/Kconfig` và `drivers/CMakeLists.txt`
File `drivers/Kconfig`:
```kconfig
config SUPER_SENSOR
    bool "MyCompany Super Sensor Driver"
    default y
    depends on DT_HAS_MYCOMPANY_SUPER_SENSOR_ENABLED
    select I2C
```
File `drivers/CMakeLists.txt`:
```cmake
zephyr_library_sources_ifdef(CONFIG_SUPER_SENSOR super_sensor.c)
```
*(Trong `my-app/CMakeLists.txt`, chỉ cần thêm `list(APPEND DTS_ROOT ${CMAKE_CURRENT_SOURCE_DIR})` trước `find_package(Zephyr...)`, và `add_subdirectory(drivers)` + `zephyr_include_directories(drivers)` hoặc khai báo thành một Zephyr Module qua `ZEPHYR_EXTRA_MODULES`).*

#### Bước 3.3: Viết `drivers/super_sensor.c` (Tách ROM/RAM + Hai cách xuất API)
```c
#define DT_DRV_COMPAT mycompany_super_sensor

#include <zephyr/device.h>
#include <zephyr/drivers/i2c.h>
#include <zephyr/drivers/gpio.h>
#include <zephyr/drivers/sensor.h>

/* Cấu hình đặt ở ROM (Flash) */
struct super_sensor_config {
    struct i2c_dt_spec i2c;
    struct gpio_dt_spec drdy_gpio;
};

/* Trạng thái đặt ở RAM (SRAM) */
struct super_sensor_data {
    int32_t raw_value;
};

static int super_sensor_sample_fetch(const struct device *dev, enum sensor_channel chan)
{
    const struct super_sensor_config *cfg = dev->config;
    struct super_sensor_data *data = dev->data;
    uint8_t buf[2];

    int ret = i2c_burst_read_dt(&cfg->i2c, 0x00, buf, sizeof(buf));
    if (ret == 0) {
        data->raw_value = (buf[0] << 8) | buf[1];
    }
    return ret;
}

static int super_sensor_channel_get(const struct device *dev,
                                    enum sensor_channel chan,
                                    struct sensor_value *val)
{
    struct super_sensor_data *data = dev->data;
    val->val1 = data->raw_value;
    val->val2 = 0;
    return 0;
}

/* Hướng 4a: Gắn vào API Subsystem chuẩn (ví dụ Sensor API) */
static DEVICE_API(sensor, super_sensor_api) = {
    .sample_fetch = super_sensor_sample_fetch,
    .channel_get = super_sensor_channel_get,
};

/* Hàm Init tự động được Kernel gọi ở pha POST_KERNEL trước main() */
static int super_sensor_init(const struct device *dev)
{
    const struct super_sensor_config *cfg = dev->config;
    if (!i2c_is_ready_dt(&cfg->i2c)) {
        return -ENODEV;
    }
    return 0;
}

/* Macro tự động sinh struct device cho MỌI node có status = "okay" trong DTS */
#define SUPER_SENSOR_INIT(inst)                                             \
    static struct super_sensor_data super_sensor_data_##inst;               \
    static const struct super_sensor_config super_sensor_cfg_##inst = {     \
        .i2c = I2C_DT_SPEC_GET(DT_DRV_INST(inst)),                          \
        .drdy_gpio = GPIO_DT_SPEC_GET_OR(DT_DRV_INST(inst), drdy_gpios, {0}),\
    };                                                                      \
    SENSOR_DEVICE_DT_INST_DEFINE(inst,                                      \
                                 super_sensor_init,                         \
                                 NULL,                                      \
                                 &super_sensor_data_##inst,                 \
                                 &super_sensor_cfg_##inst,                  \
                                 POST_KERNEL,                               \
                                 CONFIG_SENSOR_INIT_PRIORITY,               \
                                 &super_sensor_api);

DT_INST_FOREACH_STATUS_OKAY(SUPER_SENSOR_INIT)
```

> [!TIP] Hướng 4b: Khi thiết bị KHÔNG khớp với bất kỳ Subsystem chuẩn nào của Zephyr
> Ví dụ bạn viết driver cho một chip FPGA, một IC điều khiển động cơ bước độc quyền hoặc một bộ giải mã âm thanh riêng — không có hàm `sensor_sample_fetch` nào phù hợp! Khi đó, bạn chỉ cần tự định nghĩa một `struct my_custom_api { int (*do_action)(const struct device *dev, uint32_t arg); };` trong file header riêng `super_custom.h`, truyền con trỏ `&my_api` vào `DEVICE_DT_INST_DEFINE()`, và viết hàm inline wrapper gọi `const struct my_custom_api *api = dev->api; return api->do_action(dev, arg);`.

---

## Điểm Cần Nhớ Của Lớp 3
1. Zephyr tách `struct device` thành phần **ROM (`config`, `api`, `ops`)** và phần **RAM (`state`, `data`)** để tiết kiệm SRAM tối đa.
2. Toàn bộ driver tự động khởi tạo theo **5 Init Levels** trước khi vào `main()`, do đó luôn phải kiểm tra `device_is_ready()`.
3. Với **ngoại vi đặc biệt nội MCU** (như Nordic PPI, RP2040 PIO, STM32 HRTIM): gọi thẳng **Vendor HAL (`nrfx`, `LL`)**, tắt driver Zephyr trùng lặp trên khối phần cứng đó và đăng ký ngắt qua **`IRQ_CONNECT()`**.
4. Với **thiết bị/IC ngoài chưa hỗ trợ sẵn**: có thể chọn từ đơn giản đến bài bản — gọi Bus API (`i2c_write_read`), dùng `vnd,i2c-device` + `I2C_DT_SPEC_GET()`, hoặc viết trọn bộ **Out-of-Tree Custom Driver + YAML Binding**.

👉 **Bước tiếp theo:** Sau khi các thiết bị phần cứng đã sẵn sàng, hãy tìm hiểu cách Zephyr quản lý đa nhiệm, ngắt, đồng bộ và truyền tin giữa các luồng ở [Lớp 4: Nhân thời gian thực — Threads, IPC & ZBus](./05_Layer4_RTOS_Kernel_Services_Threads_IPC_Va_ZBus.md).
