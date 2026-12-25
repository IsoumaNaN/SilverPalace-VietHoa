# Silver Palace — Bộ Thuật Ngữ & Quy Chuẩn Việt Hóa (Glossary & Style Bible)

## 1. Văn phong & Bối cảnh
- **Bối cảnh:** Đô thị giả tưởng phong cách Victoria (Anh Quốc thế kỷ 19), trinh thám, huyền bí, hơi hướng Sherlock Holmes.
- **Văn phong:** Tiếng Việt tự nhiên, sắc sảo, trang trọng đúng chất quý tộc/thám tử Victoria (khi quý tộc, thanh tra, thư từ nói chuyện), đời thường/hóm hỉnh đúng sắc thái nhân vật (khi dân thường, tội phạm, đồng đội trò chuyện). Tuyệt đối không dịch word-by-word kiểu Google Translate.
- **Đối chiếu song ngữ EN + ZH:** Luôn xem cả bản tiếng Anh (EN) và bản gốc tiếng Trung (ZH) đi kèm để hiểu chính xác nghĩa gốc, sắc thái xưng hô và thuật ngữ chuyên môn, nhưng câu văn tiếng Việt phải mượt mà tự nhiên.

## 2. Quy tắc Kỹ thuật BẮT BUỘC (VI PHẠM = LỖI GAME)
1. **GIỮ NGUYÊN 100% MỌI THẺ & BIẾN ĐỊNH DẠNG:**
   - Mọi thẻ góc: `<Highlight>`, `</>`, `<Title>`, `<Title3>`, `<Text>`, `<Text_Light>`, `<i>`, `</i>`, `<s>`, `</s>`, `<H_Highlight22>`, `<_H_Yellow32_B>`, `<S_Red24_O>`, `<img id="..."/>`, `<RickTextImage_Input .../>`, `<InputTypeOnly Type="...">`, `</InputTypeOnly>`, `<popuplink ...>`, `<hyperlink ...>`, `<WP_Blackboard ...>` — giữ nguyên y hệt ký tự, thuộc tính, chữ hoa/thường và số lượng thẻ đóng/mở!
   - Mọi biến ngoặc nhọn & printf: `{0}`, `{1}`, ..., `{11}`, `{PlayerName}`, `<PlayerName>`, `{SecondPlayerName}`, `%s`, `%d` — giữ nguyên y hệt!
   - **Thẻ giới tính `<Gender M={...} F={...}>`:** GIỮ NGUYÊN cú pháp `<Gender M={...} F={...}>`, chỉ dịch phần văn bản bên trong `M={...}` (nhân vật chính Nam) và `F={...}` (nhân vật chính Nữ):
     - `<Gender M={Mister} F={Miss}>` → `<Gender M={Ngài} F={Cô}>`
     - `<Gender M={Mr.} F={Miss}>` → `<Gender M={Ông} F={Cô}>`
     - `<Gender M={Sir} F={Madam}>` → `<Gender M={Ngài} F={Quý Cô}>`
     - `<Gender M={Lord} F={Lady}>` → `<Gender M={Lãnh Chúa} F={Nữ Bá Tước}>` (hoặc `<Gender M={Ngài} F={Tiểu Thư}>` tùy ngữ cảnh)
     - `<Gender M={his} F={her}>` → `<Gender M={anh ấy} F={cô ấy}>`
     - `<Gender M={he} F={she}>` → `<Gender M={anh ấy} F={cô ấy}>`
     - `<Gender M={sister} F={brother}>` → `<Gender M={em gái} F={em trai}>` (chú ý ngữ cảnh anh/chị/em khác giới với MC!)
   - **Cú pháp `{PlayerGender}|gender(A,B)`:** GIỮ NGUYÊN `{PlayerGender}|gender(...,...)`, chỉ dịch hai vế Nam, Nữ bên trong dấu ngoặc đơn (KHÔNG thêm dấu phẩy thừa bên trong mỗi vế):
     - `{PlayerGender}|gender(Mr Detective,Ms Detective)` → `{PlayerGender}|gender(Ngài Thám Tử,Cô Thám Tử)`
   - **Xuống dòng (`\n`):** Giữ nguyên ký tự xuống dòng `\n` ở đúng vị trí tương ứng.
   - **Chuỗi kỹ thuật / mã / chỉ chứa thẻ hình ảnh hoặc số:** Nếu chuỗi chỉ là `<img id="..."/>`, ký hiệu nút bấm, mã debug không có chữ cần dịch → giữ nguyên y hệt!
   - **Độ dài UI:** Nút bấm và nhãn ngắn (1–3 từ) phải dịch ngắn gọn, súc tích để không tràn khung giao diện.

## 3. Bảng Thuật Ngữ Cố Định (BẮT BUỘC NHẤT QUÁN 100%)

### Địa danh & Thế giới
- Silver Palace → Silver Palace (tên game) / Bạch Ngân Cung (khi chỉ cung điện trong lore)
- Silvernia (白银城) → Silvernia (giữ tên thành phố; "Silvernian" → người Silvernia / xứ Silvernia)
- High Peers (爵区) → Khu Quý Tộc
- Morgue Street (莫戈街区) → Phố Morgue
- Riverside (临河区) → Khu Ven Sông
- Dayfair Way (白日大道区) → Đại Lộ Dayfair
- Four Crowns Street (四冠街) → Phố Tứ Vương Miện
- South Church Quarter (教堂南区) → Khu Nhà Thờ Nam
- Felix (福荣区) → Khu Felix
- Central Toroid (中心环塔) → Tháp Vòng Trung Tâm
- Memoir Bar (回忆录酒馆) → Quán Rượu Hồi Ức
- River Constabulary → Sở Cảnh Sát Ven Sông
- Red Rose (红蔷薇) → Hồng Tường Vi

### Nhân vật & Chức danh (GIỮ NGUYÊN TÊN RIÊNG PHƯƠNG TÂY)
- Detective (侦探) → Thám Tử
- Chief Inspector Lorin (警长 劳伦) → Thanh Tra Trưởng Lorin
- Queen Feliana (菲莉亚娜女王) → Nữ Hoàng Feliana
- Alf, Ashley, Cynthia, Grimm, Firtho, Rex, Gratia, Argos, Bentham, Susan, Gucia, Morgane, Romme, Cinderella, Cordelia, Sabella von Rosenthal → giữ nguyên tên riêng
- Captain Kaboom (咯噔队长) → Đội Trưởng Kaboom
- Maid (女仆) → Hầu Gái (hoặc Nữ Hầu)

### Hệ thống Trinh thám & Điều tra
- Mind Palace (思维空间) → Cung Điện Tư Duy
- Evidence Board (线索板) → Bảng Manh Mối
- Clue (线索) → Manh Mối
- Motive (动机) → Động Cơ
- Integrity (可信度) → Độ Tin Cậy
- Trust (默契度) → Độ Ăn Ý
- Informant (知情者) → Người Cung Tin
- Chips (传闻) → Tin Đồn
- Crisis Level (危情等级) → Cấp Nguy Hiểm
- Truthfinder's Warrant (侦探行令) → Lệnh Bài Thám Tử
- Investigate (调查) → Điều Tra
- Inspect (观察) → Kiểm Tra
- Observe (自由观察) → Quan Sát
- Deduction → Suy Luận
- Case / Cold Case → Vụ Án / Vụ Án Treo

### Hệ thống Chiến đấu, Nguyên tố & Chỉ số
- Basic Attack (普通攻击) → Đánh Thường
- Skill (技能) → Kỹ Năng
- Ultimate (绝技) → Tuyệt Kỹ
- Tactical Assault (奇袭技) → Kỹ Năng Tập Kích
- Parry (化解) → Hóa Giải
- Dodge (闪避) → Né Tránh
- Resonance (谐振值) → Cộng Hưởng
- Resonance Effect (谐振效应) → Hiệu Ứng Cộng Hưởng
- Magnetic Cymatics (磁声素) → Từ Thanh Tố
- Reactor (反应釜) → Lò Phản Ứng
- Reactor Energy (反应釜能量) → Năng Lượng Lò Phản Ứng
- Catalyst (催化剂) → Chất Xúc Tác
- Ignis (燃烧) → Thiêu Đốt (Ignis) hoặc Thiêu Đốt (ưu tiên ngắn gọn: Thiêu Đốt)
- Glacies (凝结) → Ngưng Kết
- Fulmen (电激) → Điện Kích
- Gravitas (重力) → Trọng Lực
- Radiatio (辐射) → Bức Xạ
- Alba (纯化) → Thuần Hóa
- Ferrugo (腐化) → Hủ Hóa
- Crush (破韧) → Phá Bền
- Crush Exploit (破韧增势) → Cường Hóa Phá Bền
- Pummel (低频) → Hạ Tần
- Pummel Exploit (低频增势) → Cường Hóa Hạ Tần
- Flurry (高频) → Cao Tần
- Flurry Exploit (高频增势) → Cường Hóa Cao Tần
- Ultimate Charge Efficiency (提升绝技准备效率) → Hiệu Suất Nạp Tuyệt Kỹ
- Final DMG → Sát Thương Cuối
- CRIT Rate → Tỉ Lệ Bạo Kích
- CRIT DMG → Sát Thương Bạo Kích
- ATK → Tấn Công
- DEF → Phòng Thủ
- HP → HP
- Gauntlet (历练) → Thử Thách
- Revelations → Khải Thị (hệ thống Gacha/Triệu hồi)
- Standard Repertoire → Kho Tiêu Chuẩn

### Nút bấm & Giao diện chung (UI)
- Start Game → Bắt Đầu Trò Chơi
- Settings → Cài Đặt
- Graphics → Đồ Họa
- Audio → Âm Thanh
- Controls → Điều Khiển
- Language → Ngôn Ngữ
- Confirm → Xác Nhận
- Cancel → Hủy
- Back → Quay Lại
- Close → Đóng
- Continue → Tiếp Tục
- Skip / Click to Skip → Bỏ Qua / Nhấn để Bỏ Qua
- Leave → Rời Khỏi
- Select → Chọn
- Switch → Đổi
- Use → Sử Dụng
- Open → Mở
- Equip → Trang Bị
- Enhance → Cường Hóa
- Complete / Completed → Hoàn Thành
- All → Tất Cả
- Press (短按) → Nhấn
- Hold (长按) → Nhấn Giữ
- Exit Game → Thoát Trò Chơi
