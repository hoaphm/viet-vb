# officecli trên .docx — cơ chế đã đo

Đọc khi thao tác thật trên file: dựng bản sao, thay chữ, kiểm bằng chứng, gặp lỗi revision.

## Batch: một lệnh nhiều thao tác

`officecli batch <file> --input cmds.json` chạy cả mảng trong một lần mở/ghi. Đo thật: 10 lệnh `set` tuần tự 9,2s → batch 1,0s; vòng sửa 6 chỗ + validate 6,0s → 2,4s.

```json
[
  {"command":"set","path":"/body/tbl[1]/tr[2]/tc[1]/p[1]","props":{"find":"……/PMUMT-GM","replace":"1234/PMUMT-GM"}},
  {"command":"add","parent":"/body","from":"/body/p[@paraId=2ACD7506]","after":"/body/p[@paraId=10856EF9]"},
  {"command":"set","path":"/body/p[6]","props":{"text":"1. Thời gian: …","bold":"true","size":"14pt","font":"Times New Roman"}},
  {"command":"remove","path":"/body/p[@paraId=7D2A051A]"}
]
```

- `command` là verb trần (`set`/`add`/`remove`/`move`/`swap`/`get`/`query`), tham số là field anh em: `parent`, `path`, `type`, `props`, `after`/`before`, `from`.
- `props` nhận `find`/`replace` khi `set`. Với `add` có `from`, `props.text` bị **bỏ qua âm thầm** (không lỗi, không cảnh báo) — luôn ghép một `set` ngay sau `add` trỏ `p[N]` vừa tạo, cả hai trong cùng batch:
  `{"command":"add","…","after":"…"},{"command":"set","path":"/body/p[6]","props":{"text":"…","bold":"true"}}`
- Mặc định atomic: một item lỗi thì không áp dụng gì. Cần áp phần đúng thì thêm `--best-effort`.
- Lỗi kiểu `(0 matched)` vẫn là item thành công: đọc lại `view text`, đừng tin dòng "Updated".
- Ghi ra đĩa vẫn cần `officecli save` sau batch (hoặc để resident tự ghi khi idle 2–10s).
- Đường dẫn `p[N]` dịch sau mỗi `add`/`remove` trong batch; dùng `p[@paraId=…]` cho item sau, hoặc `p[N]` đã tính sẵn theo thứ tự áp dụng.

## Đường dẫn

- `officecli view <file> text` in `/body/p[N]` trước lần ghi đầu; sau lần ghi đầu tiên, nó in `/body/p[@paraId=…]`.
- Hai dạng cùng trỏ một đoạn, `get`/`set`/`remove` nhận cả hai.
- `p[N]` là chỉ số: sau `add`/`remove` đoạn, chỉ số dịch. Đọc lại `view text` sau mỗi thay đổi cấu trúc.
- Đoạn trong ô: `/body/tbl[n]/tr[1]/tc[k]/p[m]`.
- `query` không nhận `paraId` làm khóa lọc (báo "unknown key"); dùng đường dẫn.

## Thay chữ giữ định dạng

- `set <đoạn|ô> --find 'cũ' --replace 'mới'`: thay tại chỗ, giữ định dạng run. Dùng cho mọi chỗ thay chữ trong văn bản mẫu.
- `set <đoạn> --prop text=…`: gộp cả đoạn thành một run lấy định dạng run đầu. Đoạn đậm/nghiêng/cỡ xen kẽ sẽ mất phần xen kẽ. Chỉ dùng khi cả đoạn là chỗ cần thay và được phép đổi định dạng.
- Đoạn trộn định dạng (ví dụ `Nơi nhận:` 12pt đậm nghiêng, dòng `+ Giám đốc` có run 11pt lẫn cỡ khác): thay từng cụm bằng `--find/--replace`, hoặc thêm run rồi `set` run.
- `--find` không khớp: cảnh báo `matched 0 occurrences`, file không đổi. Đọc lại nội dung, đừng giả định đã sửa.

## Nhân bản và thêm đoạn

- `add <file> /body --from <donor> --after <neo>`: chép đoạn donor, giữ định dạng. Donor phải cùng vai trò (tiêu đề từ tiêu đề, lời văn từ thân, dòng trong ô từ dòng trong chính ô đó).
- `add … --type paragraph --prop 'text=…' --prop revision.type=ins --prop revision.author=<tác giả>`: chèn có dấu vết; định dạng phải khai ngay lúc tạo, không chép sau.

## Revision

| Selector | Tác dụng thật |
|---|---|
| `/revision[@author=Agent]` | chỉ revision của Agent |
| `/revision[@author=KhongTonTai]` | no-op, revision còn nguyên |
| `/revision` (trần) | xoá revision của **mọi** tác giả, kể cả sửa tay của user |

Lệnh accept/reject nào cũng in `Updated … revision.action=accept`, kể cả khi không khớp gì. Đếm lại bằng `officecli query <file> revision`; con số trong lời in của lệnh không phải bằng chứng.

`revision.type=del` chỉ nhận ở cấp run, không nhận ở cấp đoạn: `--xoa` đánh dấu từng run, dấu đoạn (`paraMarkDel`) còn lại nên sau accept có thể còn một dòng trống. Kiểm bằng `officecli query <file> 'p:empty'` rồi `officecli remove` đoạn thừa.

## Resident và Word

- officecli giữ bản trong bộ nhớ theo đường dẫn. Trước khi đọc file vừa được Word lưu, `close` rồi `open`; không `save` bản resident cũ lên file vừa sửa tay.
- `cp` đè lên đường dẫn đang có resident: `close` trước, nếu không `open` phục vụ bản trong bộ nhớ chứ không phải file vừa chép.

## Lỗi revision/cấu trúc

- Thông điệp `pending pPrChange`, `rPrChange`, `already inside`, `--from` không tương thích với `--prop`: điểm dừng, không hạ cấp sang `set --prop text=`.
- Lệnh báo lỗi giữa chuỗi có thể đã áp dụng một phần: đọc lại `view text` và đếm revision trước khi chạy lệnh tiếp.
- Donor đang mang revision định dạng chờ duyệt thì chọn donor sạch khác.

## Bằng chứng

```bash
officecli save F; officecli close F; officecli open F
officecli view F text
officecli query F revision            # đếm ins/del, đối chiếu nội dung
officecli validate F
python3 scripts/vn-vb.py soat F
officecli view F html                 # so với html của mẫu, chỉ chữ thay được phép khác
soffice --headless --convert-to pdf F --outdir <thư mục>   # bố cục, số trang, khối ký
```

`soat` đọc field PAGE thẳng từ `word/header*.xml` và đếm phông từ `document.xml` + `styles.xml`. `officecli get /header[n]` không xổ field trong content control (sdt), `view stats` chỉ đếm phông eastAsia — đừng dùng hai lệnh đó để kết luận thiếu số trang/phông.

## Shape, textbox

`view text` có thể không hiện chữ trong textbox/shape; `query textbox` rỗng không chứng minh không có khối ký. Dò `officecli get <file> /body --depth 6` (tìm `picture`/`drawing`, đoạn neo), rồi `officecli dump <file> <paragraph-path>` để đọc textbox. Không trích được thì nói rõ giới hạn, không tuyên bố đã xác minh người ký.
