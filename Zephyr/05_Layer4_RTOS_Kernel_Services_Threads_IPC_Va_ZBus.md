# Lớp 4: Nhân Thời Gian Thực (RTOS Kernel Services) — Threads, ISR, IPC & ZBus

> [!NOTE] Vị trí trong Kiến trúc Phân tầng
> Khi các driver phần cứng ở **Lớp 3** đã khởi tạo xong và hàm `main()` bắt đầu chạy, toàn bộ logic nghiệp vụ thời gian thực của bạn sẽ vận hành bên trong **Zephyr RTOS Kernel** (Lớp 4). Điểm đặc biệt của Zephyr Kernel là vừa có kích thước siêu nhỏ (vài KB Flash/RAM), vừa cung cấp sẵn đầy đủ các mô hình đồng bộ, truyền tin liên luồng và kiến trúc Bus sự kiện (`ZBus`).

---

## 1. Quản Lý Luồng & Bộ Lập Lịch (Threads & Scheduler)

Ngay cả khi ứng dụng của bạn chỉ có hàm `main()`, Zephyr thực chất đã tự động tạo sẵn **3 luồng hệ thống (System Threads)**:
1. **`main` thread**: Chạy hàm `int main(void)` (có thể kết thúc sau khi khởi tạo xong các luồng khác, không bắt buộc phải có vòng lặp `while(1)` như FreeRTOS!).
2. **`idle` thread**: Luồng độ ưu tiên thấp nhất, chạy khi không còn luồng nào sẵn sàng — đây chính là nơi kích hoạt chế độ ngủ tiết kiệm điện (Power Management) của CPU.
3. **`sysworkq` (System Workqueue) thread**: Luồng nền chuyên chạy các tác vụ xử lý trễ (`k_work`) được đẩy ra từ ngắt hoặc timer.

### A. Hai cách tạo Thread (Khuyên dùng Tạo Tĩnh)
```c
#include <zephyr/kernel.h>

/* CÁCH 1 (Khuyên dùng trong nhúng): Định nghĩa Tĩnh lúc Compile-time */
/* Tự động cấp phát Stack 1024 byte, Priority = 5, tự chạy ngay khi boot */
static void sensor_thread_fn(void *p1, void *p2, void *p3)
{
    while (1) {
        /* Đọc cảm biến định kỳ mỗi 500ms */
        k_msleep(500);
    }
}
K_THREAD_DEFINE(sensor_tid, 1024, sensor_thread_fn, NULL, NULL, NULL, 5, 0, 0);

/* CÁCH 2: Tạo Động lúc Runtime (khi cần kiểm soát thời điểm khởi chạy) */
K_THREAD_STACK_DEFINE(ble_stack, 2048);
static struct k_thread ble_thread_data;

void start_ble_thread(void)
{
    k_thread_create(&ble_thread_data, ble_stack, K_THREAD_STACK_SIZEOF(ble_stack),
                    ble_task_fn, NULL, NULL, NULL,
                    7, 0, K_NO_WAIT);
}
```

### B. Hệ thống Độ Ưu Tiên Kép (Cooperative vs Preemptive) — Khác Biệt Lớn Với FreeRTOS
Trong Zephyr, **số Priority càng nhỏ thì độ ưu tiên càng cao**, và trục số Priority được chia làm **2 vùng hoàn toàn khác nhau**:

```text
Độ ưu tiên CAO NHẤT                                                     Độ ưu tiên THẤP NHẤT
<-------------------------------------------------------------------------------------------->
  ...  -3      -2      -1   |   0       1       2      ...      14      15
  [ COOPERATIVE THREADS ]   |   [           PREEMPTIVE THREADS           ]
  (Priority âm < 0)         |   (Priority không âm >= 0)
```

* **Preemptive Threads (`Priority >= 0`, mặc định `main` ở mức `0`):**
  * Luồng có độ ưu tiên cao hơn (số nhỏ hơn) **có quyền cướp CPU ngay lập tức** từ luồng có số lớn hơn tại bất kỳ thời điểm nào (khi có ngắt hoặc hết timeslice).
* **Cooperative Threads (`Priority < 0`, ví dụ `-1`, `-2`):**
  * Một khi luồng Cooperative đang chạy, **không một Thread nào khác (kể cả Thread `-10`) được phép cướp CPU** cho đến khi luồng đang chạy chủ động nhường quyền (`k_yield()`, `k_sleep()`, hoặc gọi hàm đợi `k_sem_take` / `k_msgq_get` bị block).
  * **Ứng dụng thực tế:** Rất hữu ích cho các thuật toán xử lý tuần tự ngắn không muốn bị luồng khác xen ngang mà không cần khóa Mutex phức tạp (lưu ý: ngắt phần cứng ISR vẫn có thể xen vào luồng Cooperative).

### C. Bảo mật Phần cứng: Kernel Mode vs User Mode (`K_USER`, MPU & Memory Domains)
Nếu bạn làm thiết bị y tế, công nghiệp hoặc thiết bị cần cách ly lỗi (tránh một bug tràn con trỏ trong thư viện bên thứ 3 làm hỏng toàn bộ hệ thống):
* Khi bật `CONFIG_USERSPACE=y` (trên chip có MPU như ARM Cortex-M4/M33), một Thread tạo với cờ `K_USER` sẽ chạy ở chế độ **Unprivileged (User Mode)**.
* Thread User Mode bị chặn truy cập trực tiếp thanh ghi phần cứng và RAM của Kernel; mọi giao tiếp với Driver hoặc `k_sem`/`k_msgq` bắt buộc đi qua **System Call (`syscall`)**, và chỉ được đọc/ghi vùng RAM được cấp phép qua **`struct k_mem_domain`**.

---

## 2. Ngắt (Interrupts), Timers & Xử Lý Trễ (Workqueues — Bottom-Half)

Giống như mô hình Top-Half / Bottom-Half trong Linux Kernel, Zephyr tách biệt cực kỳ nghiêm ngặt giữa **Ngữ cảnh Ngắt (ISR Context)** và **Ngữ cảnh Luồng (Thread Context)**:

```mermaid
flowchart LR
    HW["Phần cứng kích hoạt Ngắt\n(GPIO Button / DMA Done)"] --> ISR["Top-Half: Hàm ISR\n(Chạy siêu nhanh, KHÔNG block,\nKHÔNG dùng I2C/SPI/Mutex/printk)"]
    ISR -- "k_work_submit(&my_work)" --> WQ["Bottom-Half: Workqueue Thread\n(Ngữ cảnh Thread thực thụ:\nĐược phép gọi I2C/SPI, Mutex, k_sleep)"]
    ISR -- "k_sem_give / k_msgq_put(..., K_NO_WAIT)" --> AppThread["Application Thread đang ngủ đợi"]
```

### Quy tắc vàng trong ISR & Bảng so sánh `k_timer` vs `k_work_delayable`:
* Trong ISR (`k_is_in_isr() == true`): **Cấm tuyệt đối** mọi hàm có thể gây ngủ/chờ (không `k_msleep`, không `k_mutex_lock`, không đọc ghi I2C/SPI vì bus dùng Mutex!). Chỉ được phép dùng các hàm non-blocking với tham số `K_NO_WAIT` (`k_sem_give`, `k_msgq_put`, `k_work_submit`).
* **Phân biệt `k_timer` và `k_work_delayable`:**
  * **`k_timer`**: Hàm `expiry_fn` của `k_timer` chạy trực tiếp trong **ngữ cảnh ngắt hệ thống (ISR)**! Do đó chỉ dùng `k_timer` để bật cờ, toggle chân GPIO nhanh, hoặc `k_work_submit()` đẩy việc ra Workqueue — **không gọi hàm blocking trong callback của `k_timer`**.
  * **`k_work_delayable`**: Lên lịch chạy sau một khoảng thời gian (VD: chống dội phím debounce 50ms bằng `k_work_reschedule(&btn_work, K_MSEC(50))`), và hàm xử lý của nó chạy trong **ngữ cảnh Thread của Workqueue** nên bạn thoải mái đọc I2C, gửi BLE hay khóa Mutex bên trong!

> [!WARNING] Cẩn thận khi nhét tác vụ nặng vào System Workqueue (`k_sys_work_q`)
> Toàn bộ các driver của Zephyr (Bluetooth, USB, Network...) dùng chung `k_sys_work_q`. Nếu tác vụ của bạn chạy lâu hoặc sleep dài bên trong Workqueue, bạn sẽ làm chậm toàn hệ thống. Giải pháp chuẩn là tạo **Custom Workqueue riêng** (`k_work_queue_init` + `k_work_queue_start`) cho module của bạn!

---

## 3. Các Công Cụ Đồng Bộ Hóa (Synchronization Primitives)

| Công cụ | Dùng cho ngữ cảnh nào? | Cơ chế & Đặc điểm cốt lõi |
| :--- | :--- | :--- |
| **`k_sem`** *(Semaphore)* | **ISR $\rightarrow$ Thread** hoặc đếm tài nguyên | Không có khái niệm "chủ sở hữu" (ISR có thể `k_sem_give`, Thread gọi `k_sem_take`). Dùng để báo hiệu sự kiện (Binary `limit=1`) hoặc giới hạn số luồng truy cập (Counting). |
| **`k_mutex`** *(Mutex)* | **Thread $\leftrightarrow$ Thread** (Bảo vệ tài nguyên dùng chung) | **Có chủ sở hữu** (Thread nào lock thì chính Thread đó phải unlock, **cấm dùng trong ISR**). Hỗ trợ **Priority Inheritance** (nếu Thread thấp giữ Mutex mà Thread cao đang chờ, Kernel tạm nâng độ ưu tiên Thread thấp lên để tránh lỗi Priority Inversion) và hỗ trợ khóa lồng nhau (Re-entrant). |
| **`k_condvar`** *(Condition Variable)* | **Thread $\leftrightarrow$ Thread** | Luôn đi cặp với `k_mutex`: giúp Thread ngủ chờ đến khi một điều kiện dữ liệu phức tạp trở thành đúng mà không tốn CPU kiểm tra liên tục. |
| **`k_event`** *(Event Bitmask)* | **ISR / Thread $\rightarrow$ Thread** | Mỗi đối tượng là một thanh ghi 32-bit cờ sự kiện. Cho phép đợi **BẤT KỲ** cờ nào (`k_event_wait`) hoặc **TẤT CẢ** các cờ (`k_event_wait_all`) cùng lúc. |
| **`k_poll`** *(Polling API)* | 1 Thread đợi nhiều nguồn | Tương tự `select()`/`epoll()` trên Linux: cho phép 1 Thread ngủ đợi đồng thời nhiều `k_sem`, `k_fifo`, `k_msgq` hoặc `k_poll_signal` và thức dậy ngay khi có bất kỳ nguồn nào sẵn sàng. |
| **`atomic_t` / `k_spinlock`** | Biến đếm / Vùng găng cực ngắn | `atomic_inc()` dùng lệnh phần cứng nguyên tử (không cần tắt ngắt). `k_spin_lock()` khóa ngắt cục bộ và bảo vệ đa nhân SMP trong vài chu kỳ CPU. |

---

## 4. Truyền Dữ Liệu Liên Luồng (Data Passing / IPC)

| Công cụ | Kiểu truyền dữ liệu | Giới hạn & Trường hợp sử dụng tốt nhất |
| :--- | :--- | :--- |
| **`k_msgq`** *(Message Queue)* | **Copy theo giá trị (Ring Buffer)** kích thước mỗi phần tử cố định | **Phổ biến nhất:** Gửi struct kích thước nhỏ (8–64 bytes) giữa ISR $\leftrightarrow$ Thread hoặc Thread $\leftrightarrow$ Thread. An toàn, không lo rò rỉ bộ nhớ hay tranh chấp con trỏ. |
| **`k_fifo` / `k_lifo`** | **Zero-Copy (Truyền con trỏ)** | Hiệu năng cực cao ($O(1)$) cho gói tin lớn (Audio buffer, BLE packet, Frame ảnh). Yêu cầu phần tử đầu tiên của struct dữ liệu phải dành 4 byte làm con trỏ `void *fifo_reserved` cho Kernel, thường kết hợp cấp phát từ **`k_mem_slab`**. |
| **`k_pipe`** | **Luồng byte liên tục (Byte Stream)** | Giống Pipe trên POSIX/Unix: gửi và nhận số byte tùy ý (VD: ghép gói dữ liệu nhận từng byte từ UART hoặc Stream dữ liệu). |
| **`k_mbox`** *(Mailbox)* | **Thông điệp đồng bộ/bất đồng bộ có bắt tay** | Cho phép bên gửi biết chính xác bên nhận đã đọc xong dữ liệu chưa (Synchronized send) hoặc truyền khối dữ liệu lớn trực tiếp giữa 2 thread. |

---

## 5. Kiến Trúc Phần Mềm Hiện Đại Với Zephyr ZBus (Message Bus)

### Tại sao cần ZBus?
Khi dự án phát triển lên 5–10 module (Cảm biến IMU, Đo pin, Màn hình, Ghi Flash, Gửi BLE), nếu bạn nối trực tiếp hàng loạt `k_msgq` từ module này sang module khác, mã nguồn sẽ bị ràng buộc chặt chẽ (Tight Coupling — thêm 1 luồng mới là phải sửa code của luồng cảm biến).

**Zephyr ZBus (`<zephyr/zbus/zbus.h>`)** giải quyết bài toán này bằng kiến trúc **Publish / Subscribe** chạy tĩnh hoàn toàn (không cấp phát động):

```mermaid
graph LR
    Sensor["Producer Thread\n(Đọc cảm biến)"] -- "zbus_chan_pub(&sensor_chan, &data, ...)" --> Chan["ZBus Channel: sensor_chan\n(Chứa bản tin + Validator)"]
    Chan --> Obs1["Observer 1: Listener\n(Callback chạy đồng bộ tức thì)"]
    Chan --> Obs2["Observer 2: Subscriber\n(Nhận thông báo kênh vào Thread BLE)"]
    Chan --> Obs3["Observer 3: Msg Subscriber\n(Nhận bản sao dữ liệu vào Thread Flash)"]
```

### Ba loại Observer trong ZBus (chọn đúng theo tốc độ & ngữ cảnh):
1. **`ZBUS_LISTENER_DEFINE` (Đồng bộ):** Hàm callback chạy **ngay trong ngữ cảnh luồng gọi `zbus_chan_pub()`**. Tốc độ tức thì, 0 tốn thêm RAM hàng đợi, nhưng chỉ nên làm việc rất ngắn.
2. **`ZBUS_SUBSCRIBER_DEFINE` (Bất đồng bộ — Chỉ báo tên kênh):** Thread nhận thức dậy qua `zbus_sub_wait()`, rồi tự đọc giá trị mới nhất của kênh bằng `zbus_chan_read()`. Rất tiết kiệm RAM nếu chỉ cần dữ liệu mới nhất.
3. **`ZBUS_MSG_SUBSCRIBER_DEFINE` (Bất đồng bộ — Nhận đủ từng bản sao):** ZBus đẩy bản sao của mọi gói tin vào hàng đợi FIFO riêng của Thread nhận (đọc qua `zbus_sub_wait_msg()`), đảm bảo **không bị rớt gói tin** khi Producer bắn liên tục.

### Ví dụ Code C ZBus hoàn chỉnh (Bật `CONFIG_ZBUS=y` trong `prj.conf`):
```c
#include <zephyr/kernel.h>
#include <zephyr/zbus/zbus.h>

struct imu_data {
    int16_t ax, ay, az;
};

/* 1. Định nghĩa Kênh (Channel) kèm danh sách các Observer đăng ký nhận */
ZBUS_CHAN_DEFINE(imu_chan,
                 struct imu_data,
                 NULL,                                  /* Validator (nếu cần) */
                 NULL,                                  /* User data */
                 ZBUS_OBSERVERS(alert_lis, ble_sub),    /* Các bên lắng nghe */
                 ZBUS_MSG_INIT(.ax = 0, .ay = 0, .az = 0));

/* 2. Observer dạng Listener (Chạy đồng bộ ngay khi có dữ liệu mới) */
static void alert_callback(const struct zbus_channel *chan)
{
    const struct imu_data *msg = zbus_chan_const_msg(chan);
    if (msg->az > 2000) {
        /* Xử lý cảnh báo va chạm tức thì */
    }
}
ZBUS_LISTENER_DEFINE(alert_lis, alert_callback);

/* 3. Observer dạng Msg Subscriber (Nhận bản sao dữ liệu bất đồng bộ ở Thread khác) */
ZBUS_MSG_SUBSCRIBER_DEFINE(ble_sub);

static void ble_sender_thread(void *p1, void *p2, void *p3)
{
    const struct zbus_channel *chan;
    struct imu_data received_msg;

    while (1) {
        /* Ngủ chờ tới khi có gói tin mới từ bất kỳ kênh nào đã đăng ký */
        if (zbus_sub_wait_msg(&ble_sub, &chan, &received_msg, K_FOREVER) == 0) {
            if (chan == &imu_chan) {
                /* Gửi received_msg qua BLE an toàn mà Sensor Thread không cần biết BLE tồn tại! */
            }
        }
    }
}
K_THREAD_DEFINE(ble_tid, 1024, ble_sender_thread, NULL, NULL, NULL, 6, 0, 0);

/* 4. Bên Producer chỉ việc Publish lên kênh */
void publish_imu_sample(int16_t x, int16_t y, int16_t z)
{
    struct imu_data sample = { .ax = x, .ay = y, .az = z };
    zbus_chan_pub(&imu_chan, &sample, K_MSEC(50));
}
```

---

## 6. Quản Lý Bộ Nhớ (Memory Allocation) Trên Vi Điều Khiển

Trong hệ thống nhúng chạy 24/7, dùng `malloc()`/`free()` chuẩn C rất dễ gây **phân mảnh bộ nhớ (Heap Fragmentation)** sau vài ngày hoạt động. Zephyr cung cấp 3 cơ chế quản lý RAM an toàn:

| Cơ chế | Kconfig liên quan | Bản chất & Khuyên dùng |
| :--- | :--- | :--- |
| **Thread Stack Tĩnh** | `CONFIG_MAIN_STACK_SIZE`, `CONFIG_SYSTEM_WORKQUEUE_STACK_SIZE` | Cấp phát tĩnh theo từng luồng. Luôn bật `CONFIG_THREAD_ANALYZER=y` hoặc lệnh Shell `kernel stacks` để đo lượng stack thực tế tránh tràn stack (Stack Overflow). |
| **Memory Slab (`k_mem_slab`)** *(Khuyên dùng)* | Mặc định luôn có | Chia trước một vùng RAM thành $N$ khối có kích thước bằng nhau (VD: 16 khối $\times$ 64 byte). Cấp phát `k_mem_slab_alloc()` và giải phóng `k_mem_slab_free()` chạy trong thời gian **$O(1)$ tuyệt đối và KHÔNG BAO GIỜ bị phân mảnh RAM**. |
| **Kernel Heap (`k_heap` / `k_malloc`)** | `CONFIG_HEAP_MEM_POOL_SIZE` | Chỉ dùng khi thực sự cần cấp phát các kích thước biến thiên linh hoạt mà không thể dùng Slab. |

---

## Điểm Cần Nhớ Của Lớp 4
1. Zephyr chia Thread thành **Cooperative (`Priority < 0`, không bị chiếm CPU ngang)** và **Preemptive (`Priority >= 0`, bị chiếm quyền bởi số nhỏ hơn)**.
2. **ISR không được block** — mọi thao tác đọc ghi I2C/SPI/Mutex từ ngắt phải đẩy sang **Workqueue (`k_work` / `k_work_delayable`)**.
3. Dùng `k_sem` cho ISR $\rightarrow$ Thread, dùng `k_mutex` (có Priority Inheritance) cho Thread $\leftrightarrow$ Thread, và dùng **`k_mem_slab`** thay cho `malloc()` để chống phân mảnh RAM.
4. Với kiến trúc nhiều module phức tạp, hãy dùng **Zephyr ZBus** để tách rời hoàn toàn bên phát dữ liệu (Producer) và các bên xử lý (Observers).

👉 **Bước tiếp theo:** Khám phá các dịch vụ cấp cao sẵn có của hệ điều hành (Logging, Shell, Lưu trữ Flash, Power Management và Stack BLE) tại [Lớp 5: Dịch vụ Hệ điều hành & Kết nối](./06_Layer5_OS_Services_Logging_Shell_Storage_PM_Va_BLE.md).
