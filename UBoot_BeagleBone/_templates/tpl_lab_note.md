---
title: "<Tên bài thực hành ngắn gọn, rõ mục tiêu>"
track: "<01_Boot_And_UBoot | 02_Yocto_Build_And_Debug | 04_HandsOn_Labs>"
order: 1
type: "lab"
layer: "<bootloader | kernel | rootfs | debug | fullstack>"
hardware_ready: true
status: "canonical"
code_examples:
  - "code_examples/<ten_thu_muc>"
diagram_tabs:
  - "assets/UBoot_BeagleBone_Diagrams.drawio"
tags:
  - beaglebone
  - lab
---

# <Tiêu đề bài thực hành>

> [!info] Thông tin Lab
> - **Phần cứng cần:** BeagleBone Black + MicroSD + UART (J1) + Cáp USB/Ethernet
> - **Môi trường Host:** Ubuntu + Yocto Scarthgap (`bbb-debug-image`)
> - **Mã nguồn đi kèm:** `[code_examples/<ten_thu_muc>](../../code_examples/<ten_thu_muc>)`
> - **Sơ đồ tham khảo:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)

---

## 1. Mục tiêu & Kiến trúc bài thực hành
- Mô tả 2–3 câu về luồng Host ↔ Target (kèm sơ đồ nếu có).

## 2. Chuẩn bị trước khi chạy (Prerequisites)
- [ ] BeagleBone Black đã cấp nguồn & cắm cáp UART J1 (`115200 8N1`)
- [ ] Thẻ nhớ / image đã sẵn sàng
- [ ] Cross-toolchain trên Host đã được source hoặc `PATH` đã cấu hình

## 3. Các bước thực hiện (Step-by-Step)
### Bước 1: ... (Chạy trên Host / Target — ghi rõ ngữ cảnh)
```bash
# Lệnh copy-chạy được ngay
```

### Bước 2: ...

## 4. Kiểm chứng đầu ra kỳ vọng (Verification)
- Dán chính xác đoạn log / output chứng tỏ đã chạy thành công.

## 5. Troubleshooting (Lỗi thường gặp)
| Triệu chứng / Log lỗi | Nguyên nhân | Cách xử lý nhanh |
| :--- | :--- | :--- |
| ... | ... | ... |

## 6. Điều hướng
- **Bài trước:** [[...]] | **Bài tiếp theo:** [[...]]
- **Mục lục Track:** [00_Index.md](./00_Index.md) | **Master MOC:** [README.md](../../README.md) | **Sơ đồ tổng hợp:** [UBoot_BeagleBone_Diagrams.drawio](../../assets/UBoot_BeagleBone_Diagrams.drawio)
