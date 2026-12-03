# Thumbnail long-form (quy định 03/12/2026)

> Thay mọi quy tắc thumbnail long-form cũ (`longform-theme.md` mục 8, `visual-spec.md` mục "Thumbnail":
> nền neon hồng/xanh ngọc, 2–3 từ Anton). Shorts vẫn dùng cover riêng (`shorts-spec.md`, `shorts_thumb.py`).
> Script: `scripts/lf_thumb.py`.

## Kênh mẫu: @basketballreach

Xem 40 thumbnail mới nhất (03/12/2026, video 18K–422K view). Những điểm giống nhau trên cả 40 ảnh:

| Đặc điểm | Đo được |
|---|---|
| Chữ trên thumbnail | **0 / 40**. Không chữ, không số, không mũi tên, không badge, không viền. Tiêu đề video lo phần chữ |
| Nền | 40 / 40 **tối, đen trắng** (khán đài mờ, đã khử màu, tối đi, vignette) hoặc gần đen |
| Cầu thủ | **Đủ màu**, tách nền sạch, **rất nét** (clarity, độ tương phản và độ bão hoà đều cao), có bóng mềm phía sau nên trông nổi khối |
| Khung hình | **Từ đầu đến ngực** (hoặc thắt lưng nếu tay đang ăn mừng). Đầu sát mép trên, thân bị mép dưới cắt. Mặt to, chiếm phần lớn khung |
| Số người | 1 người khoảng 10 ảnh · 2 người khoảng 6 · **3 người khoảng 19** (phổ biến nhất) · 5 người khoảng 4 |
| Bố cục nhóm | Người chính ở giữa, to nhất, đứng trước. Hai bên nhỏ hơn khoảng 15 %, lùi ra sau, chồng mép lên nhau |
| Biểu cảm | Luôn có cảm xúc rõ, khớp tiêu đề: gào, cười lớn, ngạc nhiên, liếc mắt, ôm đầu, nhăn mặt |
| Áo | Áo đội **hiện tại**, thấy rõ chữ hoặc màu đội. Ảnh chuyên nghiệp chụp trong trận (Getty/AP/Imagn) |
| Logo đội | Chỉ khi chủ đề là "đội nào…" (ví dụ Luka đứng giữa các logo đội) |

## Quy tắc

1. **Không chữ.** 0 từ trên thumbnail. Câu hỏi hoặc lời hứa nằm ở tiêu đề video.
2. **Mặt cầu thủ rõ và to.** Người chính chiếm **≥ 35 % diện tích khung** (`lf_thumb.py` in ra con số
   này và cảnh báo khi dưới 30 %). Khung từ đầu đến ngực; đầu cách mép trên ≤ 5 %.
3. **Ảnh nguồn là ảnh báo chí chất lượng cao, KHÔNG lấy từ clip làm nội dung.** Thumbnail không cần
   khớp footage trong video. Tìm ảnh đẹp nhất, nét nhất, đúng cảm xúc:
   - Ảnh bài báo ESPN: bỏ hậu tố kích thước trong URL để lấy bản gốc
     (`a.espncdn.com/photo/2026/1202/r1754353_600x400_3-2.jpg` → `.../r1754353.jpg`, tới 4000 px).
     Danh sách ảnh lấy qua API tin của đội (`site.web.api.espn.com/apis/site/v2/sports/basketball/nba/news?team=<id>`).
   - Ảnh og:image của bài báo NBA.com, CBS, Yahoo, The Athletic, AP, trang đội, Getty editorial preview.
   - **Đầu cầu thủ phải cao ≥ 350 px trong ảnh gốc và nét** (script đo độ nét và cảnh báo khi dưới 150).
     Ảnh có người cần lấy đứng ở hậu cảnh bị nhoè thì bỏ, tìm ảnh khác.
   - Không dùng khung hình trích từ video, ảnh chụp màn hình TV hay ảnh AI vẽ mặt người thật.
4. **Áo đúng đội hiện tại** (mùa 2026-27 nhiều sao đã đổi đội). Kiểm tra trước khi chọn ảnh.
5. **Cảm xúc khớp tiêu đề:**
   | Tiêu đề kiểu | Biểu cảm nên chọn |
   |---|---|
   | "… is becoming a SUPERSTAR", "… are FINALLY figuring it out" | gào ăn mừng, cười lớn |
   | "… have one HUGE problem", "… should be WAY better" | nghiêm, nhăn mặt, nhìn lên |
   | "real or fake?", "can they actually…?" | nghi ngờ, liếc mắt, nhướn mày |
   | "… is OUT OF CONTROL", tin sốc | ôm đầu, há miệng ngạc nhiên |
6. **Một chủ thể thì dùng `splash`**: giữ khán đài thật của chính ảnh đó, đổi sang đen trắng, làm tối và mờ;
   cầu thủ giữ màu, được làm nét. **Nhiều người thì dùng `group`**: 2–5 người cắt nền, người chính ở giữa.
   Chủ đề cả đội hoặc cả giải thường dùng 3 người.
7. **Không neon, không viền, không badge, không mũi tên, không emoji.** Thumbnail không theo theme
   "Vice neon" của video; màu duy nhất trên ảnh là màu áo và da cầu thủ.
8. **Xuất 1280×720 JPG.** Xem file `_check.jpg`: bản nhỏ 320×180 và 168×94 (cỡ hiện trên điện thoại)
   vẫn phải nhận ra mặt và biểu cảm.

## Cách làm

```
# 1 cầu thủ: giữ khán đài thật, đen trắng; --box quanh đúng một người, --keep 0.5 = đầu đến ngực
python scripts/lf_thumb.py splash photo.jpg thumb.jpg --box 0.15,0,0.83,1 --keep 0.52 --cx 0.52

# 3 cầu thủ: trái, GIỮA (người chính), phải; --bg là một ảnh khán đài bất kỳ
python scripts/lf_thumb.py group thumb.jpg left.jpg hero.jpg right.jpg \
    --box1 ... --box2 ... --box3 ... --bg arena.jpg
```

- Mặc định script dùng model `birefnet-portrait` (cắt tóc và viền tốt nhất), chạy khoảng 30–60 giây mỗi ảnh trên CPU.
- Script tự làm các bước sau:
  - thu viền mask vào một chút để không bị quầng sáng;
  - xoá người khỏi lớp nền trước khi làm mờ, nếu không áo trắng sẽ loang ra quanh viền;
  - làm nét hai tầng (clarity rồi chi tiết);
  - tăng độ tương phản 10 % và độ bão hoà 18 %;
  - đổ bóng mềm sau người, thêm vignette lên nền.
- Muốn thêm phương án: thử 2–3 ảnh nguồn khác nhau hoặc `--keep` khác nhau, rồi chọn bản đọc rõ nhất ở cỡ 168×94.

## Checklist
- [ ] 0 chữ trên ảnh
- [ ] Người chính chiếm ≥ 35 % khung, mặt rõ ở cỡ 168×94
- [ ] Ảnh nguồn chụp chuyên nghiệp, không phải frame video; script không báo "soft" hay "head only"
- [ ] Áo đúng đội hiện tại; biểu cảm khớp tiêu đề
- [ ] Nền đen trắng tối, cầu thủ đủ màu; không quầng sáng quanh viền
- [ ] Ghi nguồn ảnh vào `facts.md` của dự án
