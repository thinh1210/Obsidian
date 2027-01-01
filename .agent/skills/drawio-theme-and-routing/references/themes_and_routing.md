# Bảng Màu Theme & 6 Quy Tắc Vàng Chống Trùng Mũi Tên Trên Draw.io

Tài liệu tham chiếu cho skill **`drawio-theme-and-routing`**, tổng hợp các mẫu thiết kế thực chiến từ 3 dự án mã nguồn mở hàng đầu trên GitHub:
- [`jgraph/drawio-mcp`](https://github.com/jgraph/drawio-mcp) (`style-reference.md`, `libavoid` routing, `adaptiveColors`, `jumpStyle`)
- [`Agents365-ai/drawio-skill`](https://github.com/Agents365-ai/drawio-skill) (`xml-authoring.md`, structural validation, explicit ports)
- [`MitchStares/drawio-design`](https://github.com/MitchStares/drawio-design) (`check_drawio.py`, semantic roles, duplicate-port & border-overlap linting)

---

## 1. Bảng Màu 6 Preset Theme Chuẩn

Mỗi ô màu được viết theo định dạng `fill / stroke / font` (riêng `container` là nền hộp chứa tầng/nhóm).
- **Chế độ `adaptive`**: Bỏ thuộc tính `background`, bật `adaptiveColors="auto"`, để `labelBackgroundColor=default` — draw.io và Obsidian tự đảo sáng/tối mượt mà.
- **Chế độ nền cố định** (`obsidian-dark`, `dark`, `light`, `blueprint`, `paper`): Đặt `background="#HEX"` và `adaptiveColors="none"` để màu hiển thị **chính xác tuyệt đối**, không bị plugin/host tự đảo lệch tông, đồng thời đặt `labelBackgroundColor` trùng khít màu nền trang.

| Role ngữ nghĩa | `adaptive` *(mặc định)* | `obsidian-dark` *(hợp Obsidian tối)* | `dark` *(slate tối)* | `light` *(slide/báo cáo)* | `blueprint` *(kỹ thuật)* | `paper` *(in ấn đen trắng)* |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Page `background`** | *(bỏ trống)* | `#1E1E2E` | `#0F172A` | `#FFFFFF` | `#1E3A5F` | `#FFFFFF` |
| **`adaptiveColors`** | `auto` | `none` | `none` | `none` | `none` | `none` |
| **Title / Legend text** | `#1B1F24` / `#5A626E` | `#CDD6F4` / `#A6ADC8` | `#F8FAFC` / `#94A3B8` | `#0F172A` / `#475569` | `#E0F2FE` / `#93C5FD` | `#111827` / `#4B5563` |
| **`container`** *(swimlane)* | `#F7F8FA` / `#D5DAE1` / `#1B1F24` | `#252538` / `#45475A` / `#CDD6F4` | `#162032` / `#334155` / `#E2E8F0` | `#F8FAFC` / `#CBD5E1` / `#0F172A` | `#172E4C` / `#60A5FA` / `#E0F2FE` | `#F9FAFB` / `#374151` / `#111827` |
| **`step`** *(xanh dương)* | `#EEF4FF` / `#9DB8F2` / `#1B1F24` | `#1E3A5F` / `#89B4FA` / `#EBF3FF` | `#1E293B` / `#60A5FA` / `#F1F5F9` | `#EFF6FF` / `#2563EB` / `#0F172A` | `#1E3A5F` / `#7DD3FC` / `#E0F2FE` | `#FFFFFF` / `#111827` / `#111827` |
| **`success`** *(xanh lá / kernel)* | `#E7F6EC` / `#8BCB9F` / `#1B1F24` | `#1B3B2F` / `#A6E3A1` / `#E6F9E8` | `#064E3B` / `#34D399` / `#ECFDF5` | `#ECFDF5` / `#16A34A` / `#064E3B` | `#1B435E` / `#6EE7B7` / `#ECFDF5` | `#F3F4F6` / `#111827` / `#111827` |
| **`custom`** *(tím / mở rộng)* | `#F3EEFF` / `#B9A6F0` / `#1B1F24` | `#32294A` / `#CBA6F7` / `#F3ECFF` | `#2E1F4F` / `#A78BFA` / `#F5F3FF` | `#F5F3FF` / `#7C3AED` / `#2E1065` | `#243B64` / `#C4B5FD` / `#EDE9FE` | `#FFFFFF` / `#374151` / `#111827` |
| **`warning`** *(cam / HAL đặc biệt)* | `#FFF0E5` / `#F0B48A` / `#1B1F24` | `#442E24` / `#FAB387` / `#FFF1E6` | `#432417` / `#FB923C` / `#FFF7ED` | `#FFF7ED` / `#EA580C` / `#431407` | `#2A3B54` / `#FDBA74` / `#FFEDD5` | `#F9FAFB` / `#111827` / `#111827` |
| **`decision`** *(vàng / cấu hình)* | `#FFF6E0` / `#E8C36A` / `#1B1F24` | `#423822` / `#F9E2AF` / `#FFF8E6` | `#3B2F12` / `#FBBF24` / `#FEF9C3` | `#FFFBEB` / `#D97706` / `#451A03` | `#1E3A5F` / `#FDE047` / `#FEF9C3` | `#F3F4F6` / `#111827` / `#111827` |
| **`error`** *(đỏ / ngoại lệ)* | `#FDECEC` / `#EBA3A3` / `#1B1F24` | `#45242B` / `#F38BA8` / `#FDECEF` | `#450A0A` / `#F87171` / `#FEE2E2` | `#FEF2F2` / `#DC2626` / `#7F1D1D` | `#3F2233` / `#FCA5A5` / `#FEE2E2` | `#FFFFFF` / `#111827` / `#111827` |
| **`neutral`** *(xám / nền tảng)* | `#F2F4F7` / `#B8C0CC` / `#1B1F24` | `#2D3042` / `#7F849C` / `#DCE0F0` | `#1E293B` / `#64748B` / `#E2E8F0` | `#F1F5F9` / `#64748B` / `#0F172A` | `#163050` / `#93C5FD` / `#E0F2FE` | `#FFFFFF` / `#4B5563` / `#111827` |
| **Edge default stroke** | `#8A94A6` | `#9399B2` | `#94A3B8` | `#475569` | `#BFDBFE` | `#111827` |
| **Edge `labelBackgroundColor`** | `default` | `#1E1E2E` | `#0F172A` | `#FFFFFF` | `#1E3A5F` | `#FFFFFF` |

> [!TIP] Đổi màu nền tùy biến với `--bg #HEX`
> Khi truyền `--bg #181825` (hoặc bất kỳ mã hex nào), script tự tính **Relative Luminance (WCAG)** của màu nền:
> - `luminance < 0.45`: tự chọn nền tối (base preset `obsidian-dark` nếu không chỉ định).
> - `luminance >= 0.45`: tự chọn nền sáng (base preset `light` nếu không chỉ định).
> Đồng thời ép `labelBackgroundColor` trùng khít màu `--bg`.

---

## 2. Sáu Quy Tắc Vàng Chống Trùng Mũi Tên & Đè Nhãn

### Quy tắc 1: Dùng Swimlane tiêu đề dọc bên trái (`horizontal=0`) cho kiến trúc xếp tầng
- Khi các tầng (layers) xếp từ trên xuống dưới, đặt tiêu đề **nằm ngang ở đỉnh container** (`horizontal=1`) sẽ khiến **mọi mũi tên nối giữa 2 tầng cắt thẳng xuyên qua dòng chữ tiêu đề**!
- Chuyển sang **`swimlane;horizontal=0;startSize=145;`** (tiêu đề xoay dọc/nằm gọn trong cột trái rộng 140–150 px) sẽ giải phóng 100% cạnh trên và cạnh dưới cho các đường mũi tên đi thẳng mà không bao giờ cắt chữ tiêu đề.

### Quy tắc 2: Hành lang (Corridor) tối thiểu 56–64 px giữa 2 tầng liền kề
- Khoảng cách dọc giữa đáy container tầng trên và đỉnh container tầng dưới:
  - **Không có nhãn trên mũi tên**: tối thiểu **36 px**.
  - **Có nhãn trên mũi tên** (1–3 từ, `fontSize=12`): tối thiểu **56–64 px** (đủ chiều cao chữ ~18 px + khoảng hở trên/dưới ≥ 18 px mỗi bên để nhãn nằm gọn giữa khoảng trống, không bao giờ đè lên viền container!).

### Quy tắc 3: Cấm hai mũi tên dùng chung Port (Duplicate Port)
- Khi một hộp (ví dụ `Zephyr RTOS Kernel`) có $k$ mũi tên đi ra hoặc đi vào cùng một phía, **tuyệt đối không để tất cả cùng gắn ở tâm `0.5`**.
- **Sắp xếp chống bắt chéo:** Sắp thứ tự các mũi tên theo tọa độ tâm của hộp đích (nối ngang thì sắp theo `target.y`, nối dọc thì sắp theo `target.x`).
- **Công thức căn thẳng hoặc trải đều:**
  - Nếu chỉ có 1 cạnh nối 2 hộp có phần chiếu giao nhau trên trục vuông góc $\rightarrow$ đặt cả `exit` và `entry` trùng đúng tâm đoạn giao nhau để tạo thành **1 đường thẳng tuyệt đối 0 góc gấp**!
  - Nếu có $k \ge 2$ cạnh cùng dùng 1 phía của 1 hộp $\rightarrow$ trải đều trong khoảng an toàn `[margin .. 1 - margin]` (với `margin = 0.15`):
    `pos[i] = margin + (1 - 2 * margin) * (i + 0.5) / k`

### Quy tắc 4: Ngăn hai cạnh song song đè lên nhau (`PARALLEL_EDGE_OVERLAP`)
- Khi có 2 (hoặc nhiều) cạnh nối giữa cùng một cặp node `{A, B}`, bắt buộc tách thành các port riêng biệt (`0.30` và `0.70`) hoặc rẽ sang 2 phía khác nhau của hộp để cả 2 nhãn đều đọc được độc lập.

### Quy tắc 5: Luôn bật Orthogonal + Rounded + Jump Arc
- Chuẩn style thống nhất cho mọi connector:
  ```text
  edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;jumpStyle=arc;jumpSize=10;
  ```
- `jumpStyle=arc;jumpSize=10;` tự động vẽ cầu nhảy hình vòng cung nhỏ tại điểm giao cắt bắt buộc, giúp mắt người theo dõi được dây nào đang băng qua dây nào.

### Quy tắc 6: Lưu role màu ngữ nghĩa để đổi theme vô hạn lần
- `drawio_polish.py` tự lưu role ngữ nghĩa (`data-role="step"`, `data-role="success"`, `data-role="warning"`, ...) vào thuộc tính `style`? **Lưu ý**: draw.io bỏ qua khóa lạ hoặc giữ nguyên khóa custom trong `style`, nhưng an toàn nhất là script vừa ghi nhận diện bằng `ddRole=<role>` (không ảnh hưởng draw.io render) vừa có fallback phân loại tự động theo nhóm màu HSV (`hue`/`saturation`/`luminance`) cho mọi file `.drawio` cũ từ bên ngoài!
