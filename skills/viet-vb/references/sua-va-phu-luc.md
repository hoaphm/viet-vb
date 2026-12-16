# Sửa bản người dùng, revision, phụ lục

Đọc khi một vòng `sua` gặp revision của tác giả khác, lỗi cấu trúc, xóa đoạn hoặc thêm phụ lục.

## Revision

Xem [cách đọc selector và bằng chứng revision](officecli-docx.md#revision). Nếu revision khác tác giả chặn phần sửa, hướng dẫn người dùng xử lý trong Word; không tự accept/reject.

## Đổi lại chỗ vừa sửa
Người dùng hay nói "à khoan, đổi lại thành X" khi chưa mở Word. Chỗ đó đang mang tracked change **của chính mình**, mà officecli từ chối find/replace đè lên revision wrapper. `sua` tự xử: ghi đè run `ins` của chính mình, ra **một** cặp `del`/`ins` sạch (`1.850 → 2.300`, không xếp hai lớp), yêu cầu mới có hiệu lực ngay. Cứ chạy `--thay` như bình thường.

Tracked change của **tác giả khác** (người dùng, Word) thì `sua` KHÔNG đụng: bỏ qua riêng chỗ đó, vẫn làm các chỗ khác, rồi liệt kê ở cuối. Khi thấy khối "bị bỏ qua", chuyển nguyên văn cho user kèm câu: accept/reject trong Word rồi yêu cầu lại chỗ đó.

## Xóa đoạn để lại dòng trống

`officecli` đánh dấu del ở cấp run, không hỗ trợ `paraMarkDel` (dấu đoạn), nên sau khi user Accept một đoạn `--xoa` vẫn còn một dòng trống. Kiểm bằng `officecli query <file> 'p:empty'` sau khi user accept; dòng nào thừa thì `officecli remove` đoạn đó. Nói trước để user không tưởng file bị lỗi.

## Khi officecli từ chối vì revision hoặc cấu trúc

Lỗi `pending pPrChange`/`rPrChange`, selector sai hoặc `--from` không tương thích với `--prop` là điểm dừng, không phải lý do hạ cấp sang ghi đè.

1. Sau một lệnh sửa lỗi, **đọc lại file hiện hành trước mọi lệnh sửa tiếp theo**: kiểm tra `~$*.docx`, `officecli view … text`, `get` các ô/đoạn liên quan và đếm revision. Xác định thao tác nào đã áp dụng; không đoán từ exit code hay thông báo lỗi.
2. Không đổi sang `set --prop text=` để lách revision. Không clone donor đang có revision định dạng chờ duyệt. Chọn donor sạch cùng vai trò; sau clone, kiểm tra kiểu chữ, cỡ, căn lề, thụt dòng và revision trước khi điền.
3. Nếu không có donor sạch, thử một lần chèn đoạn trực tiếp với `revision.type=ins` và `revision.author=Agent`, định dạng cần thiết khai báo ngay lúc tạo. Đọc lại cấu trúc ô để xác nhận thứ tự, cỡ chữ và không trùng. Nếu thao tác bị từ chối hoặc kết quả sai, dừng, giữ phần bị kẹt nguyên trạng và báo rõ; không dựng lại file.
4. Sau thao tác có thể đã áp dụng một phần, không chạy lại nguyên chuỗi lệnh. Đọc lại revision và nội dung rồi tiếp tục từ trạng thái thật.

| Tình huống | Bằng chứng cần có |
|---|---|
| Lệnh báo lỗi giữa chuỗi | Đọc lại nội dung/revision và trạng thái trên đĩa; lỗi không chứng minh không có thay đổi một phần. |
| Clone/chèn trong ô Kính gửi | Đọc từng paragraph trong cell; xác nhận không trùng, đúng thứ tự, đúng cỡ chữ và định dạng. |
| `set text` báo updated | `officecli query <file> 'revision'`; xác nhận revision bao phủ nội dung mới/cũ cần người dùng duyệt. |
| Bảng mới xuất hiện | Kiểm tra revision riêng trong bảng; nếu bảng chèn trực tiếp, nói rõ bảng không có Track Changes. |

## Phụ lục từ ảnh hoặc bảng nguồn

Chép nguyên văn các ô đọc được. Ô bị cắt/mờ: để trống hoặc dùng đúng ký hiệu người dùng yêu cầu; không suy từ tổng, quy luật số học hay tài liệu khác. Không tự phân bổ số lượng/trách nhiệm giữa nhà thầu nếu nguồn không thể hiện.

Thêm dẫn chiếu phụ lục tại đoạn chính liên quan, rồi chèn phụ lục sau khối chữ ký/nơi nhận theo yêu cầu. Sau lưu/mở lại, kiểm tra số hàng/cột và từng ô. Nếu chỉ tiêu đề có revision mà bảng không, nêu rõ bảng được chèn trực tiếp, không có tracked changes.
