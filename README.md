# Silver Palace — Bản Việt Hóa 100% (UE 5.4 PC Global)

[![CI Verify](https://github.com/IsoumaNaN/SilverPalace-VietHoa/actions/workflows/ci.yml/badge.svg)](https://github.com/IsoumaNaN/SilverPalace-VietHoa/actions/workflows/ci.yml)
[![Latest Release](https://img.shields.io/github/v/release/IsoumaNaN/SilverPalace-VietHoa?label=T%E1%BA%A3i%20b%E1%BA%A3n%20m%E1%BB%9Bi%20nh%E1%BA%A5t&color=d4af6a)](https://github.com/IsoumaNaN/SilverPalace-VietHoa/releases/latest)

Bản Việt hóa hoàn chỉnh cho tựa game ARPG trinh thám thế giới mở **Silver Palace** (Unreal Engine 5.4 — PC Global), đi kèm **Mini Launcher giao diện đồ họa (PyQt6)**, bộ cài đặt 1 chạm bằng `.bat`, công cụ xác thực toàn vẹn UE5 Pak v11 và kiểm tra an toàn Anti-Ban.

> **Tải nhanh bản đóng gói sẵn:** Vào trang [**Releases**](https://github.com/IsoumaNaN/SilverPalace-VietHoa/releases/latest) tải `SilverPalace-VietHoa-Full-v*.zip` (đủ Mini Launcher + file `.bat`) hoặc `SilverPalace-VietHoa-ModOnly-v*.zip` (chỉ thư mục `SpLocalContent`).

## Tính năng nổi bật
- **Việt hóa 100% toàn bộ văn bản game (`48.297 / 48.297` chuỗi duy nhất — `54.991` dòng tiếng Việt, đối chiếu song ngữ EN + gốc ZH):**
  - Giao diện khởi động / đăng nhập / cập nhật (`c_startup_en.data`)
  - Toàn bộ UI, menu, cài đặt, nhân vật, kỹ năng, vũ khí, manh mối, hồ sơ vụ án, hướng dẫn (`c_en.data`)
  - Toàn bộ 11 chương cốt truyện có nội dung (`c_scenario_chapter000..900_en.data`)
- **Hiển thị chuẩn font gốc của game:** Hai font gốc `SPUIFace_EN_Default.ufont` và `SPUIFace_EN_Serif.ufont` tích hợp sẵn **134/134 ký tự tiếng Việt có dấu**, không lỗi ô vuông, không cần vá font.
- **Tự động xưng hô Nam / Nữ theo nhân vật chính:** Bảo toàn 100% cú pháp `<Gender M={...} F={...}>`, `{PlayerGender}|gender(Nam,Nữ)`, thẻ RichText (`<Highlight>`, `<img .../>`, `<InputTypeOnly>`, `<RickTextImage_Input>`) và mọi biến `{0}`, `{PlayerName}`.
- **Đóng gói chuẩn `SpLocalContent` (dễ cài, dễ gỡ, không sửa file gốc):**
  - Không sửa `BaseResource` (`basepaks.txt`) hay `PersistentDownloadDir` (không bị HotUpdate báo lỗi MD5/tải lại).
  - Không chèn DLL proxy vào thư mục `Binaries/Win64`.
- **Mini Launcher (`.bat` + PyQt6):**
  - Tự nhận diện thư mục game Silver Palace và trạng thái cài đặt (xác thực SHA-256).
  - Cài đặt / Gỡ bỏ 1 chạm, kiểm tra toàn vẹn gói `.pak` v11 & SHA-256, chuyển **DX12 / DX11** sửa văng game, kiểm tra **Anti-Ban Pre-Login**, dọn hàng đợi log telemetry và mở game trực tiếp.

## Hướng dẫn sử dụng

### Cách 1: Dùng Mini Launcher (khuyên dùng)
1. Tải repo về máy (Code -> Download ZIP rồi giải nén, hoặc `git clone`).
2. Chạy file **`Mo_Mini_Launcher.bat`** (tự động dùng `PyQt6`, ẩn cửa sổ đen; nếu máy chưa có `PyQt6`, script sẽ hỏi cài tự động hoặc chuyển sang cài CLI).
3. Trong Mini Launcher, bấm **Cài Đặt Việt Hóa**, kiểm tra cột **Anti-Ban = AN TOÀN**, rồi bấm **VÀO GAME**.
4. Trong phần cài đặt game, giữ **Text Language = English** để hiển thị Tiếng Việt.

### Cách 2: Cài đặt / Gỡ bỏ nhanh 1 chạm (không cần PyQt6)
- **Cài đặt:** Chạy **`CaiDat_VietHoa.bat`**
- **Gỡ bỏ (nhớ gỡ trước khi game cập nhật phiên bản lớn):** Chạy **`GoBo_VietHoa.bat`**

### Kiểm tra toàn vẹn gói mod thủ công
```powershell
python scripts\build_and_install_viethoa.py verify
```

## Cấu trúc dự án
```text
SilverPalace-VietHoa/
├── Mo_Mini_Launcher.bat         # Mở Mini Launcher giao diện đồ họa (PyQt6)
├── CaiDat_VietHoa.bat           # Cài đặt nhanh bản Việt hóa (CLI)
├── GoBo_VietHoa.bat             # Gỡ bỏ bản Việt hóa sạch 100% (CLI)
├── launcher.py                  # Mã nguồn Mini Launcher (PyQt6)
├── dist/
│   ├── viethoa_manifest.json    # Thông số bản build & SHA-256
│   └── SpLocalContent/          # Gói mod UE5 Pak v11 cài sẵn (2.71 MB)
├── scripts/
│   ├── build_and_install_viethoa.py  # Công cụ đóng gói, xác thực SHA-256, cài/gỡ
│   ├── validator.py                  # Bộ kiểm tra thẻ/biến & Protobuf serializer
│   ├── qa_audit.py                   # Kiểm định chất lượng bản dịch
│   ├── sp_antiban_guard.py           # Kiểm tra Anti-Ban Pre-Login & dọn telemetry
│   ├── sp_mod_inspector.py           # Kiểm tra ACE & toàn vẹn BasePaks (chỉ đọc)
│   └── sp_pak_probe.py               # Phân tích header UE5 Pak v11 / IoStore
├── tools/
│   ├── sp_pak_tool.exe          # Công cụ Rust (repak) đóng gói/giải nén/kiểm tra Pak v11
│   └── sp_pak_tool_src/         # Mã nguồn Rust đầy đủ của sp_pak_tool
└── docs/
    └── glossary.md              # Bảng thuật ngữ & quy chuẩn Việt hóa Silver Palace
```

## Lưu ý an toàn
- Đây là mod giao diện/ngôn ngữ chỉ thay đổi bảng chuỗi text, hoàn toàn không can thiệp bộ nhớ hay gameplay. Tuy nhiên với mọi game online có hệ thống chống gian lận (ACE), bạn nên luôn kiểm tra trạng thái **Anti-Ban** trước khi vào game và gỡ mod bằng `GoBo_VietHoa.bat` trước các đợt bảo trì/cập nhật lớn.
