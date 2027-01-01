---
name: drawio-theme-and-routing
description: >-
  Use this skill when creating, editing, re-theming, or fixing draw.io (.drawio) diagrams —
  including changing page backgrounds/themes (obsidian-dark, dark, light, blueprint, paper,
  adaptive, or custom --bg #HEX) and preventing overlapping arrows, duplicate ports, swimlane
  header crossings, or edge labels colliding with container borders.
---

# Draw.io Theme & Anti-Overlap Routing

Skill chuẩn hóa màu nền (Theme) và định tuyến mũi tên không chồng lấn cho mọi sơ đồ `.drawio`, tổng hợp kỹ thuật từ `jgraph/drawio-mcp`, `Agents365-ai/drawio-skill`, và `MitchStares/drawio-design`.

## Đường Dẫn Công Cụ

- Script xử lý chính: `/home/thinh/Obsidian/.agent/skills/drawio-theme-and-routing/scripts/drawio_polish.py` (chỉ dùng Python 3 stdlib, không cần cài thêm gói)
- Bảng màu & 6 quy tắc vàng: [references/themes_and_routing.md](./references/themes_and_routing.md)

## Quy Trình 3 Bước Bắt Buộc Khi Tạo / Sửa Sơ Đồ Draw.io

### Bước 1: Thiết kế bố cục chống cắt tiêu đề & đè nhãn
1. Với kiến trúc xếp tầng dọc (Layers), **luôn dùng swimlane có tiêu đề dọc bên trái**:
   `swimlane;horizontal=0;startSize=145;rounded=1;arcSize=4;html=1;`
   để mũi tên nối dọc giữa các tầng **không bao giờ cắt ngang chữ tiêu đề**.
2. Chừa **hành lang trống tối thiểu 56–64 px** giữa đáy container tầng trên và đỉnh container tầng dưới nếu có nhãn mũi tên (≥ 36 px nếu không nhãn).
3. Giữ `html=1` trên mọi cell và **không viết XML comment (`<!-- -->`)**. Đọc chi tiết 6 quy tắc tại [references/themes_and_routing.md](./references/themes_and_routing.md).

### Bước 2: Chạy `drawio_polish.py` để căn mũi tên, đổi nền & kiểm chuẩn
```bash
SCRIPT="/home/thinh/Obsidian/.agent/skills/drawio-theme-and-routing/scripts/drawio_polish.py"

# 1. Căn thẳng cạnh 1-1, tách đều port trùng/song song, thêm jumpStyle=arc và đẩy nhãn tránh viền
python3 "$SCRIPT" fix-edges path/to/diagram.drawio

# 2. Đổi nền & bảng màu đồng bộ (adaptive | obsidian-dark | dark | light | blueprint | paper)
python3 "$SCRIPT" theme path/to/diagram.drawio --preset obsidian-dark
# Hoặc tùy biến màu nền bất kỳ:
python3 "$SCRIPT" theme path/to/diagram.drawio --preset dark --bg "#181825"

# 3. Kiểm chuẩn nghiêm ngặt (mục tiêu: 0 FAIL, 0 WARN)
python3 "$SCRIPT" lint path/to/diagram.drawio --strict
```

### Bước 3: Đồng bộ hiển thị lên chat (MCP) & tệp `.drawio`
```bash
# Xuất XML 1 dòng sạch để truyền thẳng vào drawio:create_diagram(xml=...) — KHÔNG bật postLayout/routing
python3 "$SCRIPT" extract-xml path/to/diagram.drawio
# Với tệp hub nhiều trang (multi-page <mxfile>), chọn trang theo ID hoặc chỉ số 1-based:
python3 "$SCRIPT" extract-xml path/to/hub.drawio --page p01
```

### Hỗ Trợ Tệp Hub Nhiều Trang (Multi-page `.drawio`)
- `lint`, `fix-edges`, và `theme` tự động duyệt **mọi trang `<diagram>`** bên trong tệp `<mxfile>`.
- Bảo toàn nguyên vẹn thẻ bọc `<UserObject>`/`<object>` cùng toàn bộ liên kết điều hướng `link="obsidian://..."` và `data:page/id,...`.
- Giữ nguyên cấu trúc sơ đồ tuần tự (`umlLifeline` / `sequenceEdgeStyle` và `<Array as="points">` theo trục thời gian) khi chạy `fix-edges`, đồng thời vẫn đổi màu đồng bộ theo theme.
- Giữ `fillColor=none` cho đường kẻ phân cách (`line;`), giữ tương phản sắc nét cho nút điều hướng (`btn_home`, `btn_next`, `btn_prev`), và tự đổi màu chữ phụ trung tính trong HTML (như `#475569`) mà vẫn bảo toàn màu chú thích ngữ nghĩa.

> [!TIP] Quy tắc đổi theme không mất màu vai trò
> Lệnh `theme` tự gắn thẻ ngữ nghĩa `ddRole=<role>` (như `step`, `success`, `custom`, `warning`, `decision`, `error`, `container`) vào `style` của mỗi cell và đặt `labelBackgroundColor` trùng khít màu nền trang (`default` cho `adaptive`). Vì vậy bạn có thể chuyển qua lại `obsidian-dark` ↔ `light` ↔ `blueprint` ↔ `paper` ↔ `adaptive` bao nhiêu lần tùy thích mà không bị lệch tông hay hiện ô trắng sau nhãn mũi tên.

## Kiểm Tra Hoàn Thành
- `python3 "$SCRIPT" lint <file.drawio> --strict` trả về exit code `0` (`0 FAIL, 0 WARN`).
- Khi render qua `drawio:create_diagram`, không truyền `postLayout` hoặc `routing` để giữ nguyên vị trí port đã căn chuẩn của `fix-edges`.
