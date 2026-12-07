# Hướng dẫn tra cứu tài liệu và Config (Ví dụ thực tế với nRF52840 PWM)

> [!NOTE] Liên kết Hệ thống Kiến thức Nền tảng
> Đây là bài thực hành **Lớp 6** minh họa cho kiến thức ở [Lớp 2 (DeviceTree, YAML, Pinctrl & Kconfig)](./03_Layer2_Mo_Ta_Phan_Cung_DeviceTree_Pinctrl_Va_Kconfig.md) và [Lớp 3 (Device Driver Model)](./04_Layer3_Device_Driver_Model_Va_Ngoai_Vi_Dac_Biet.md). Quay lại [Bản đồ Tổng thể Zephyr](./00_Zephyr_RTOS_Mastery_Index.md).

Để hiểu cách "truy vết" tài liệu và config trong Zephyr, chúng ta sử dụng một ví dụ thực tế trên con chip **nRF52840**: **Làm sao để dùng khối băm xung (PWM) phần cứng của chip này điều khiển độ sáng đèn LED?**

Dưới đây là quy trình 4 bước chuẩn để tự tìm hiểu bất kỳ ngoại vi (peripheral) nào.

---

## Bước 1: Tìm xem chip định nghĩa ngoại vi đó như thế nào (DeviceTree)
Mọi tài nguyên phần cứng của con chip đều được nhà sản xuất khai báo sẵn ở trạng thái tắt (`"disabled"`). Bạn không cần tự viết lại từ đầu mà chỉ cần xem họ đặt nhãn nó là gì.

1. Vào thư mục chứa mô tả SoC nRF52840: `zephyr/dts/arm/nordic/` (hoặc xem file `nrf52840_qiaa.dtsi` kế thừa từ `nrf52840.dtsi`).
2. Mở file `nrf52840.dtsi` lên và search từ khóa `pwm`.
3. Bạn sẽ thấy các node được khai báo sẵn như sau:
   ```dts
   pwm0: pwm@4001c000 {
       compatible = "nordic,nrf-pwm";
       reg = <0x4001c000 0x1000>;
       interrupts = <28 NRF_DEFAULT_IRQ_PRIORITY>;
       status = "disabled";
       #pwm-cells = <3>;
   };
   ```
> [!NOTE] Thu hoạch Bước 1
> - Nhãn node (Node Label) của thiết bị này là `pwm0`. Trạng thái gốc của nó là `"disabled"` (tắt).
> - **"Từ khóa vàng"** (compatible string) của thiết bị này là **`"nordic,nrf-pwm"`**. Đây là chìa khóa để làm tất cả các bước tiếp theo.
> - Thuộc tính `#pwm-cells = <3>` báo trước rằng khi thiết bị con dùng tới `&pwm0`, nó sẽ phải truyền 3 tham số: `<kênh, chu_kỳ, cực_tính>`.

---

## Bước 2: Đọc YAML Binding & Viết file `.overlay` Hoàn Chỉnh (Kèm Pinctrl & Alias)
Bây giờ bạn biết tên khóa là `"nordic,nrf-pwm"`, nhưng bạn cần biết các thuộc tính cấu hình (như chân GPIO và cách nối ra đèn LED).

1. Vào thư mục "từ điển kiểm chuẩn" DeviceTree: `zephyr/dts/bindings/`
2. Mở file có tên giống hệt từ khóa vàng: `zephyr/dts/bindings/pwm/nordic,nrf-pwm.yaml` (hoặc xem bản web [Zephyr Bindings Index](https://docs.zephyrproject.org/latest/build/dts/api/bindings.html)).
3. Trong file YAML, bạn sẽ thấy `nordic,nrf-pwm` yêu cầu dùng `pinctrl-0` (và `pinctrl-1` cho trạng thái sleep) thông qua node `&pinctrl`.
4. **Mắt xích kết nối tới API chuẩn:** Để code C dùng được macro `PWM_DT_SPEC_GET(DT_ALIAS(pwm_led0))` ở Bước 4, ngoài việc bật bộ điều khiển `&pwm0`, bạn cần khai báo thêm một node con dùng binding `pwm-leds` (nối kênh 0 của `&pwm0` với chu kỳ mặc định và cực tính) rồi đặt biệt danh `pwm-led0` trong `/aliases`.

> [!NOTE] Thu hoạch Bước 2 — File `app.overlay` đầy đủ chạy được ngay
> ```dts
> / {
>     /* 1. Tạo node thiết bị logic gắn vào kênh 0 của bộ điều khiển &pwm0 */
>     pwmleds {
>         compatible = "pwm-leds";
>         pwm_led0: pwm_led_0 {
>             /* 3 ô tham số khớp với #pwm-cells = <3>: Kênh 0, Chu kỳ 20ms, Active Low */
>             pwms = <&pwm0 0 PWM_MSEC(20) PWM_POLARITY_INVERTED>;
>         };
>     };
>
>     /* 2. Đặt alias để code C gọi độc lập với phần cứng */
>     aliases {
>         pwm-led0 = &pwm_led0;
>     };
> };
>
> /* 3. Cấu hình chân GPIO vật lý cho khối PWM0 (Ví dụ P0.26 = Red LED trên XIAO nRF52840) */
> &pinctrl {
>     pwm0_default: pwm0_default {
>         group1 {
>             psels = <NRF_PSEL(PWM_OUT0, 0, 26)>;
>             nordic,invert;
>         };
>     };
>
>     pwm0_sleep: pwm0_sleep {
>         group1 {
>             psels = <NRF_PSEL(PWM_OUT0, 0, 26)>;
>             low-power-enable;
>         };
>     };
> };
>
> /* 4. Bật bộ điều khiển PWM0 và gắn cấu hình pinctrl */
> &pwm0 {
>     status = "okay";
>     pinctrl-0 = <&pwm0_default>;
>     pinctrl-1 = <&pwm0_sleep>;
>     pinctrl-names = "default", "sleep";
> };
> ```
> *(Mẹo: Trên một số board như `xiao_ble`, nhà sản xuất đã khai báo sẵn `pwm0_default`, `pwmleds` và `pwm-led0` trong `xiao_ble_common.dtsi` và `xiao_ble-pinctrl.dtsi` — bạn có thể kiểm tra trước trong `build/zephyr/zephyr.dts` và chỉ cần ghi đè nếu muốn đổi chân GPIO khác!)*

---

## Bước 3: Tìm cấu hình phần mềm trong Kconfig
Đã bật phần cứng (DeviceTree), giờ phải bật driver phần mềm để code C biên dịch được.

1. Vào thư mục chứa toàn bộ driver của Zephyr: `zephyr/drivers/pwm/`.
2. Mở file `Kconfig.nrfx` và tìm chữ `nrf-pwm`.
3. Bạn sẽ thấy đoạn khai báo:
   ```kconfig
   config PWM_NRFX
       bool "nRF PWM driver"
       default y
       depends on DT_HAS_NORDIC_NRF_PWM_ENABLED
   ```

> [!NOTE] Thu hoạch Bước 3 — Cấu hình `prj.conf`
> - Biến config của driver là `CONFIG_PWM_NRFX`.
> - Chú ý dòng `default y` và `depends on DT_HAS_NORDIC_NRF_PWM_ENABLED`. Khi bạn set `status = "okay"` trong `.overlay`, Zephyr **tự động bật** `CONFIG_PWM_NRFX=y` cho bạn.
> - Tuy nhiên, bạn vẫn bắt buộc phải bật công tắc tổng của Subsystem PWM trong `prj.conf`:
> ```kconfig
> CONFIG_PWM=y
> ```

---

## Bước 4: Xem hàm API để Code và tìm Code mẫu
Phần cứng và Kconfig đã xong, bước cuối là viết `src/main.c`.

1. **Tìm API chuẩn:** Mở `zephyr/include/zephyr/drivers/pwm.h`. Đọc các comment API chuẩn như `pwm_is_ready_dt()` và `pwm_set_dt()` / `pwm_set_pulse_dt()`.
2. **Tìm Code mẫu (Samples):** Tham khảo thư mục `zephyr/samples/basic/blinky_pwm/src/main.c`.
3. **Code C hoàn chỉnh chuẩn Zephyr v4.x:**
   ```c
   #include <zephyr/kernel.h>
   #include <zephyr/drivers/pwm.h>

   /* Lấy toàn bộ thông số (dev, channel, period, flags) từ alias pwm-led0 */
   static const struct pwm_dt_spec pwm_led0 = PWM_DT_SPEC_GET(DT_ALIAS(pwm_led0));

   int main(void)
   {
       int ret;

       /* Bắt buộc kiểm tra thiết bị đã khởi tạo thành công ở pha POST_KERNEL chưa */
       if (!pwm_is_ready_dt(&pwm_led0)) {
           return -ENODEV;
       }

       /* Thiết lập độ rộng xung bằng 50% chu kỳ khai báo trong DTS (10ms / 20ms) */
       uint32_t pulse_width = pwm_led0.period / 2U;

       while (1) {
           ret = pwm_set_pulse_dt(&pwm_led0, pulse_width);
           if (ret < 0) {
               return ret;
           }
           k_msleep(500);
       }

       return 0;
   }
   ```

---

## Tổng kết luồng tìm kiếm chuẩn:
1. Xem `.dtsi` của SoC & `.dts` của Board $\rightarrow$ lấy nhãn node (`&pwm0`) và chuỗi `compatible`.
2. Lấy `compatible` $\rightarrow$ tra file `.yaml` trong `dts/bindings/` để biết các thuộc tính bắt buộc (`pinctrl-0/1`, `#pwm-cells`) và viết `app.overlay` (kèm `pwm-leds` + `aliases`).
3. Bật Subsystem tổng (`CONFIG_PWM=y`) trong `prj.conf` (hoặc tra `Kconfig` trong `drivers/` nếu driver không tự bật qua `DT_HAS_*_ENABLED`).
4. Lấy API trong `include/zephyr/drivers/` (`pwm.h`), kiểm tra `*_is_ready_dt()`, và đối chiếu code mẫu trong `samples/`.
