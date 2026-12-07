---
title: "07. Kernel Frameworks: Character Drivers & Input Subsystem"
track: "03_Linux_Kernel_Bootlin"
order: 7
type: "theory"
layer: "kernel"
hardware_ready: false
status: "reference"
code_examples: []
diagram_tabs:
  - "assets/UBoot_BeagleBone_Diagrams.drawio#23 - Quy tắc vàng: copytouser và copyfromuser (Slide..."
  - "assets/UBoot_BeagleBone_Diagrams.drawio#23 - Khái niệm Input Subsystem (Slide 244-256)"
tags:
  - beaglebone
  - linux-kernel
  - bootlin
  - char-driver
  - input-subsystem
---

# 07. Kernel Frameworks: Character Drivers & Input Subsystem

> [!abstract] Tóm tắt nhanh & Mục tiêu
> - **Nội dung chính:** Kiến trúc Character Driver (`file_operations`, `cdev`, `copy_to_user`/`copy_from_user`) và Subsystem Framework (ví dụ I2C Input trên slide Bootlin).
> - **Tiên quyết:** [06_Device_Driver_Model.md](./06_Device_Driver_Model.md) | **Thực hành liên quan:** _Lý thuyết nền tảng_
> - **Phạm vi phần cứng:** Bài lý thuyết / tham khảo (có thể nhắc tới ngoại vi ngoài như I2C Wii Nunchuk hoặc QEMU ARM64 chưa có sẵn trên kit BBB hiện tại).

---

Tài liệu này hệ thống hóa toàn bộ kiến thức từ **Slide 224 đến Slide 265** của khóa học Bootlin Linux Kernel, hướng dẫn lập trình Character Drivers, chuyển đổi dữ liệu an toàn User/Kernel, hệ thống Input Subsystem, bộ quản lý tài nguyên `devm_*` và bài thực hành Practical Lab 7.

---

## 🔤 1. Character Drivers & Số Định Danh Thiết Bị (Major/Minor)

### 1.1 Vai Trò Của Số Major và Minor (Slide 226-230)
Mọi thiết bị trong hệ thống Linux xuất hiện dưới dạng file nút thiết bị (Device Node) tại `/dev/`. Chúng được định danh bằng một cặp số 32-bit kiểu `dev_t`:

* **Major Number (Số Major)**: Định danh **Driver** chịu trách nhiệm điều khiển thiết bị.
* **Minor Number (Số Minor)**: Định danh **Cá thể thiết bị cụ thể (Device Instance)** mà driver đó đang quản lý.

```bash
# Xem định danh thiết bị trong /dev/ (Số 4 là Major, 0/1/2 là Minor)
ls -l /dev/tty0 /dev/tty1
crw--w---- 1 root tty 4, 0 Jul 31 10:00 /dev/tty0
crw--w---- 1 root tty 4, 1 Jul 31 10:00 /dev/tty1
```

### 1.2 Đăng Ký Vùng Số Character Device & `cdev`
```c
dev_t dev_num;
struct cdev my_cdev;

// 1. Cấp phát động dải số Major/Minor
alloc_chrdev_region(&dev_num, 0, 1, "my_char_device");

// 2. Khởi tạo và thêm cdev vào Kernel VFS
cdev_init(&my_cdev, &my_fops);
cdev_add(&my_cdev, dev_num, 1);
```

---

## 📂 2. Trao Đổi Dữ Liệu An Toàn Với User Space

### 2.1 Quy tắc vàng: `copy_to_user` và `copy_from_user` (Slide 237-243)

```mermaid
graph LR
    UserSpaceBuf["User Space Memory (0x7fff...)"] -- "CẤM giải tham chiếu con trỏ trực tiếp!" --> KernelMemory["Kernel Space Memory"]
    
    KernelMemory -- "copy_to_user(user_buf, kernel_buf, len)" --> UserSpaceBuf
    UserSpaceBuf -- "copy_from_user(kernel_buf, user_buf, len)" --> KernelMemory
```

> [!WARNING]
> **KHÔNG BAO GIỜ giải tham chiếu trực tiếp con trỏ User Space trong Kernel Code!**
> Con trỏ người dùng truyền vào có thể không hợp lệ, chưa được mapped, hoặc cố tình chứa địa chỉ thuộc Kernel Space để thực hiện cuộc tấn công leo leo quyền hạn (Privilege Escalation).

Bắt buộc sử dụng 2 hàm chuẩn bảo mật:
* **`copy_to_user(to_user_ptr, from_kernel_buf, count)`**: Gửi dữ liệu từ Kernel về User Space.
* **`copy_from_user(to_kernel_buf, from_user_ptr, count)`**: Nhận dữ liệu từ User Space vào Kernel.

---

## 🖼️ 3. Input Subsystem Framework

### 3.1 Khái niệm Input Subsystem (Slide 244-256)
Thay vì tự viết Character Driver riêng cho từng loại bàn phím, chuột hay nút bấm, Kernel cung cấp **Input Subsystem Framework**:

```mermaid
graph TD
    HWDevice["Cảm biến Nunchuk / Touchscreen / Keyboard"] --> Driver["Kernel Driver (nunchuk_input.c)"]
    Driver -- "input_report_key() / input_report_abs() / input_sync()" --> InputCore["Input Subsystem Core"]
    InputCore --> EvdevNode["evdev Interface (/dev/input/eventX)"]
    EvdevNode --> UserApp["Ứng dụng User Space (evtest / GUI / X11 / Wayland)"]
```

#### Quy trình tích hợp Input Subsystem:
1. **Cấp phát**: `struct input_dev *input = devm_input_allocate_device(&client->dev);`
2. **Khai báo loại sự kiện hỗ trợ**:
   * `set_bit(EV_KEY, input->evbit);` (Hỗ trợ nút bấm)
   * `set_bit(EV_ABS, input->evbit);` (Hỗ trợ trục Joystick tọa độ tuyệt đối)
   * `input_set_abs_params(input, ABS_X, 0, 255, 4, 8);` (Trục X từ 0 đến 255)
3. **Thiết lập Polling nếu thiết bị không có chân ngắt IRQ (Slide 255)**:
   * Tay cầm I2C Nunchuk không có chân báo ngắt phần cứng, nên cần dùng API Polling của Input Subsystem:
     ```c
     input_set_drvdata(input, nunchuk);             // Liên kết con trỏ private data (Slide 264)
     input_setup_polling(input, nunchuk_poll);      // Đăng ký hàm quét định kỳ
     input_set_poll_interval(input, 50);            // Chu kỳ lấy mẫu 50ms (20Hz)
     ```
4. **Đăng ký**: `input_register_device(input);`
5. **Báo cáo sự kiện (trong hàm `nunchuk_poll` hoặc ISR)**:
   ```c
   input_report_key(input, BTN_Z, z_state);  // Báo trạng thái nút Z
   input_report_abs(input, ABS_X, jx_val);   // Báo tọa độ Joystick X
   input_sync(input);                        // Gửi gói sự kiện đi (Sync Event)
   ```

---

## 🛠️ PRACTICAL LAB 7: Tích Hợp Nunchuk Vào Input Subsystem & Kiểm Thử Với `evtest`

### Mục tiêu bài lab:
1. Nâng cấp driver Nunchuk I2C ở Chương 6 thành một **Input Device** chuẩn của Kernel.
2. Đăng ký các phím `BTN_Z`, `BTN_C` và hai trục Joystick `ABS_X`, `ABS_Y`.
3. Kiểm thử sự kiện nút bấm và di chuyển Joystick trên Terminal User Space bằng công cụ **`evtest`**.

### Bước 1: Viết mã nguồn C `nunchuk_input_driver.c`

```c
#include <linux/module.h>
#include <linux/init.h>
#include <linux/i2c.h>
#include <linux/input.h>
#include <linux/delay.h>

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Bootlin / Antigravity");
MODULE_DESCRIPTION("Practical Lab 7: Tích hợp Nunchuk I2C vào Input Subsystem");

struct nunchuk_dev {
    struct i2c_client *client;
    struct input_dev *input;
};

static int nunchuk_read_registers(struct i2c_client *client, unsigned char *buf)
{
    unsigned char cmd = 0x00;
    int ret;

    // Gửi lệnh yêu cầu đọc 0x00 (Slide 218: i2c_master_send)
    ret = i2c_master_send(client, &cmd, 1);
    if (ret < 0)
        return ret;

    usleep_range(10000, 20000); // Chờ 10ms trong Process/Polling context

    ret = i2c_master_recv(client, buf, 6);
    if (ret < 0)
        return ret;

    return 0;
}

// Hàm callback Polling định kỳ (Slide 255 & Slide 264)
static void nunchuk_poll(struct input_dev *input)
{
    struct nunchuk_dev *nunchuk = input_get_drvdata(input);
    unsigned char buf[6];
    int jx, jy, btn_z, btn_c;

    if (nunchuk_read_registers(nunchuk->client, buf) < 0)
        return;

    jx = buf[0];
    jy = buf[1];
    btn_z = !(buf[5] & BIT(0));
    btn_c = !(buf[5] & BIT(1));

    input_report_abs(input, ABS_X, jx);
    input_report_abs(input, ABS_Y, jy);
    input_report_key(input, BTN_Z, btn_z);
    input_report_key(input, BTN_C, btn_c);
    input_sync(input);
}

static int nunchuk_probe(struct i2c_client *client)
{
    struct nunchuk_dev *nunchuk;
    struct input_dev *input;
    unsigned char init1[2] = { 0xf0, 0x55 };
    unsigned char init2[2] = { 0xfb, 0x00 };
    int ret;

    // 1. Cấp phát struct quản lý bằng Managed API devm_
    nunchuk = devm_kzalloc(&client->dev, sizeof(*nunchuk), GFP_KERNEL);
    if (!nunchuk)
        return -ENOMEM;

    nunchuk->client = client;

    // 2. Khởi tạo phần cứng Nunchuk ở chế độ Unencrypted
    ret = i2c_master_send(client, init1, 2);
    if (ret < 0)
        return ret;
    udelay(1000);
    ret = i2c_master_send(client, init2, 2);
    if (ret < 0)
        return ret;

    // 3. Cấp phát và cấu hình Input Device
    input = devm_input_allocate_device(&client->dev);
    if (!input)
        return -ENOMEM;

    nunchuk->input = input;
    input->name = "Wii Nunchuk Joystick & Buttons";
    input->id.bustype = BUS_I2C;

    // Liên kết con trỏ nunchuk_dev vào input_dev (Slide 264)
    input_set_drvdata(input, nunchuk);

    // Cấu hình các phím bấm Z và C
    set_bit(EV_KEY, input->evbit);
    set_bit(BTN_Z, input->keybit);
    set_bit(BTN_C, input->keybit);

    // Cấu hình trục Joystick X và Y (giá trị 0..255)
    set_bit(EV_ABS, input->evbit);
    input_set_abs_params(input, ABS_X, 0, 255, 4, 8);
    input_set_abs_params(input, ABS_Y, 0, 255, 4, 8);

    // Thiết lập cơ chế Polling định kỳ 50ms (Slide 255)
    ret = input_setup_polling(input, nunchuk_poll);
    if (ret)
        return ret;
    input_set_poll_interval(input, 50);

    // 4. Đăng ký Input Device với Kernel
    ret = input_register_device(input);
    if (ret)
        return ret;

    i2c_set_clientdata(client, nunchuk);
    dev_info(&client->dev, "Đã đăng ký Nunchuk Polled Input Device thành công!\n");

    return 0;
}

static void nunchuk_remove(struct i2c_client *client)
{
    dev_info(&client->dev, "Đã tháo bỏ Nunchuk Input Driver!\n");
}

static const struct of_device_id nunchuk_dt_ids[] = {
    { .compatible = "nintendo,nunchuk", },
    { }
};
MODULE_DEVICE_TABLE(of, nunchuk_dt_ids);

static struct i2c_driver nunchuk_driver = {
    .driver = {
        .name = "nunchuk_input_driver",
        .of_match_table = nunchuk_dt_ids,
    },
    .probe = nunchuk_probe,
    .remove = nunchuk_remove,
};

module_i2c_driver(nunchuk_driver);
```

### Bước 2: Biên dịch và Kiểm thử sự kiện với `evtest` trên User Space
Thực hiện các câu lệnh sau trên Terminal:

```bash
# 1. Biên dịch module out-of-tree
make

# 2. Nạp module vào Kernel
sudo insmod nunchuk_input_driver.ko

# 3. Cài đặt tiện ích evtest kiểm thử thiết bị nhập liệu
sudo apt install -y evtest

# 4. Chạy evtest để lắng nghe sự kiện nút bấm & Joystick thực tế!
sudo evtest
```

**Kết quả màn hình `evtest`:**
```text
Available devices:
/dev/input/event0:  Wii Nunchuk Joystick & Buttons
Select the device event number [0-0]: 0
Input device name: "Wii Nunchuk Joystick & Buttons"
Event: time 1722420000.123456, type 1 (EV_KEY), code 0x1a0 (BTN_Z), value 1
Event: time 1722420000.123456, -------------- SYN_REPORT ------------
Event: time 1722420000.456789, type 3 (EV_ABS), code 0 (ABS_X), value 180
Event: time 1722420000.456789, -------------- SYN_REPORT ------------
```

---

## 💡 Tình Huống Lỗi Thực Tế & Debug (Real-World Edge Cases)

### Tình huống: Quên gọi `input_sync()` sau khi báo cáo sự kiện
* **Hiện tượng**: Bạn gọi `input_report_key(input, BTN_Z, 1)` nhưng ứng dụng User Space (như `evtest` hay Game Engine) không nhận được bất kỳ tín hiệu nút bấm nào.
* **Nguyên nhân**: Input Subsystem chỉ thực sự đóng gói và chuyển toàn bộ các sự kiện thay đổi trạng thái về User Space khi nhận được lệnh đồng bộ **`input_sync(input);`**!

---

## 📝 BÀI TẬP THỰC HÀNH HANDS-ON & CÂU HỎI ÔN TẬP

### Bài tập thực hành tự giải:
**Đề bài**: Tại sao chúng ta nên sử dụng các API có tiền tố `devm_` (như `devm_input_allocate_device`) thay vì hàm cấp phát thông thường `input_allocate_device` trong hàm `probe()`?

<details>
<summary>🔍 <b>Xem đáp án gợi ý</b></summary>

Vì các API `devm_` (Device Managed) tự động gắn vòng đời của bộ nhớ với thiết bị `struct device`. Nếu hàm `probe()` gặp lỗi ở giữa chừng hoặc khi driver bị gỡ bỏ (`remove()`), Kernel sẽ **tự động giải phóng bộ nhớ** mà lập trình viên không cần viết lệnh free thủ công, triệt tiêu 100% rủi ro rò rỉ bộ nhớ (Memory Leak).
</details>

---

## 🎯 VÍ DỤ MINH HỌA BỔ SUNG

### 💻 Ví dụ 1 (Code C): Char driver tối giản với `file_operations` đầy đủ read/write
Bộ đệm trong Kernel, trao đổi an toàn với User Space qua `copy_*_user`.

```c
#include <linux/fs.h>
#include <linux/uaccess.h>
#include <linux/miscdevice.h>

static char kbuf[128];
static size_t kbuf_len;

static ssize_t dev_read(struct file *f, char __user *ubuf, size_t n, loff_t *off)
{
	return simple_read_from_buffer(ubuf, n, off, kbuf, kbuf_len);
}

static ssize_t dev_write(struct file *f, const char __user *ubuf, size_t n, loff_t *off)
{
	if (n > sizeof(kbuf))
		n = sizeof(kbuf);
	if (copy_from_user(kbuf, ubuf, n))   /* KHÔNG deref con trỏ user trực tiếp */
		return -EFAULT;
	kbuf_len = n;
	return n;
}

static const struct file_operations fops = {
	.owner = THIS_MODULE,
	.read  = dev_read,
	.write = dev_write,
};
```

### 🖥️ Ví dụ 2 (Terminal/Debug): Kiểm tra major/minor và test char device

```bash
# Xem driver đã cấp phát major nào (từ /proc/devices)
cat /proc/devices | grep -i my_char

# Ghi rồi đọc lại dữ liệu qua device node
echo "xin chao kernel" > /dev/my_char_device
cat /dev/my_char_device

# Với input device: liệt kê và xem khả năng của thiết bị
cat /proc/bus/input/devices
sudo evtest /dev/input/event0     # theo dõi sự kiện realtime
```

### 📊 Ví dụ 3 (Mermaid): Đường đi của sự kiện qua Input Subsystem

```mermaid
sequenceDiagram
    participant HW as Nunchuk (I2C)
    participant DRV as Driver
    participant CORE as Input Core
    participant APP as evtest (userspace)
    DRV->>DRV: đọc 6 byte, giải mã
    DRV->>CORE: input_report_key(BTN_Z, 1)
    DRV->>CORE: input_report_abs(ABS_X, 180)
    DRV->>CORE: input_sync()  (BẮT BUỘC)
    CORE->>APP: gói sự kiện qua /dev/input/eventX
    Note over APP: Không có input_sync() → app không nhận gì
```

---

## Điều hướng
- **Bài trước:** [06. Linux Device and Driver Model (Bus, Device & Platform Driver)](./06_Device_Driver_Model.md) | **Bài tiếp theo:** [08. Memory Management & I/O Memory (MMIO & ioremap)](./08_Memory_Management_IO_Memory.md)
- **Mục lục Track:** [00_Index.md](./00_Index.md) | **Master MOC:** [README.md](../../README.md) | **Sơ đồ tổng hợp:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)
