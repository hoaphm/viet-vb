---
name: viet-vb
description: "Use for drafting, template-matching, or tracked review of Vietnamese administrative documents, including Decree 30 DOCX."
---

# Soạn văn bản hành chính tiếng Việt

## Cổng 0 — Công cụ
Trước khi thao tác DOCX: `python3 -V` và `command -v officecli`. Thiếu thì dừng, báo cách cài.
**Đọc tài liệu:** luôn thử `markitdown` trước khi đọc tệp. Gọi MCP `convert_to_markdown` với `file://<đường dẫn tuyệt đối>`; chưa có MCP thì CLI `markitdown <tệp>`. Markitdown hỗ trợ DOCX, XLSX, PPTX, PDF có lớp text, HTML, CSV, JSON, XML, EPUB, ảnh (kèm chú thích ảnh), audio (kèm chuyển giọng nói), ZIP — hỗ trợ định dạng nào thì dùng nó cho định dạng đó, kể cả DOCX đọc nội dung (dựng/sửa DOCX vẫn qua officecli). Lỗi hoặc không ra chữ: với DOCX chuyển officecli, PDF có lớp text dùng `read`; PDF scan/ảnh chuyển `scripts/ocr_vi.py`.
Nguồn là PDF scan hoặc ảnh: cần thêm `~/.ocr-vi/venv/bin/python` và `scripts/ocr_vi.py`; thiếu thì báo `bash scripts/ocr-setup.sh` để người dùng chạy, không tự cài.
`soffice` chỉ cần khi render; không render được thì ghi rõ chưa kiểm phân trang/khối ký.

## Chọn nhánh
- `new` (mặc định): nội dung mới, thể thức lấy từ mẫu hoặc dựng khung theo Nghị định 30.
- `copy`: bám câu chữ, cấu trúc, bố cục mẫu; sửa trên bản sao.
- `sua` / `soat`: sửa bản hiện hành có dấu vết, hoặc chỉ rà soát. Không tạo bản mới thay bản đang sửa.

Đường dẫn `scripts/`, `references/` tính từ thư mục skill. Trước khi dùng officecli: đọc skill `officecli`, chạy `officecli load_skill word`. Trước khi dựng từ mẫu hoặc sửa bản người dùng: đọc `officecli-docx-tracked-changes`.

## Cổng 1 — Chốt dàn ý trước nháp/file
Áp dụng cho `new` / `copy`:
1. Chọn mẫu hoàn chỉnh mới nhất cùng cơ quan/loại. Xác định đơn vị ban hành, người ký, nơi gửi, mục đích. Mặc định cơ quan của người dùng ban hành; "viết cho/gửi X" chỉ nơi nhận; tệp đính kèm chỉ là nguồn hoặc mẫu. Mơ hồ thì hỏi ngay ở tin dàn ý và để trống mục phụ thuộc.
2. Đọc **toàn bộ tệp trong thư mục làm việc**, kể cả tệp không được nêu tên (ưu tiên `markitdown` theo mục Cổng 0; PDF scan/ảnh qua `scripts/ocr_vi.py` theo [ocr-scan.md](references/ocr-scan.md#quy-trình)). Đối chiếu với yêu cầu để đúc kết context. Lập bảng `Dữ kiện | Giá trị | Nguồn + trang/dòng | Trạng thái`. Dữ kiện chưa có hồ sơ hoặc xác nhận trực tiếp — trừ các khối thể thức giữ theo mẫu — dùng `……`, không suy từ mẫu. Khối giữ theo mẫu ghi rõ là chưa xác nhận. [Tra nguồn](references/nguon-va-vien-dan.md#tra-nguồn) trước khi hỏi phần thiếu.
2b. **Ghi context chung vào `ctx_du_an.md` trong thư mục làm việc** để lượt sau không đọc lại tài liệu: (1) tài liệu đã đọc + phạm vi trang/dòng; (2) chủ thể và viết tắt; (3) bảng dữ kiện như bước 2; (4) đã có / còn thiếu; (5) khi nào đọc lại và cập nhật. Ghi đè, giữ một bản.
2c. **Lượt sửa hoặc soạn văn bản khác cùng dự án:** đọc `ctx_du_an.md` trước, chỉ đọc thêm tệp chưa liệt kê. Chỉ dùng dữ kiện "Đã xác minh" (có hồ sơ trong thư mục hoặc người dùng xác nhận); nguồn ngoài thư mục ghi "xác nhận người dùng". Cập nhật file ngay khi có tệp mới, dữ kiện đổi hoặc người dùng xác nhận. File context không thay bảng dữ kiện của từng văn bản.
3. **Phỏng vấn một lượt bằng form chọn** (`ask`) khi còn trường thiếu, tối đa 5 trường, theo thứ tự ảnh hưởng trách nhiệm pháp lý: đơn vị ban hành và người ký; căn cứ (số, ngày, cơ quan); nội dung cần trả lời hoặc kết quả đã có; thời hạn/kiến nghị; nơi nhận ngoài "Như trên". Mỗi trường một hàng, giá trị đề nghị chọn sẵn; radio/checkbox/select cho 2–5 phương án, ô gõ chỉ cho trường không liệt kê được phương án (tên pháp nhân, số/ngày). Trường để nguyên mặc định: dùng giá trị đề nghị nếu chỉ là chi tiết không phụ thuộc (địa danh, nơi nhận, câu chữ); giữ `……` nếu là tên pháp nhân, số/ngày, con số hoặc người ký chưa xác nhận.
4. Trình dàn ý đánh số, dữ kiện thiếu, điểm cần quyết định. Với `copy`, chỉ rõ khối giữ / thay / bỏ / thêm. Chờ người dùng chốt vai trò và dàn ý trước khi viết nháp hay tạo DOCX. Chỉ dựng với `……` hàng loạt khi người dùng tự yêu cầu.

Viết tắt: lần đầu tên đầy đủ kèm ngoặc, từ đó dùng chữ tắt ở mọi vị trí (Kính gửi, căn cứ, thân, nơi nhận). Mọi văn bản ngoài được dẫn trong thân phải có đoạn `Căn cứ`/`Trên cơ sở` ở đầu, trước đoạn nội dung đầu tiên; `Căn cứ` cho văn bản cấp trên hoặc ngang cấp, `Trên cơ sở` cho cấp dưới, mỗi văn bản một đoạn, kết `;` và đoạn cuối `.`. Tra [quy tắc viện dẫn](references/nguon-va-vien-dan.md#viện-dẫn-và-viết-tắt).

## Chuẩn giọng văn, bố cục, trình bày
- **Giọng hành chính:** trang trọng, khách quan, đúng vai cơ quan ban hành và nơi nhận. Mỗi đoạn một ý, câu ngắn. Mở đoạn bằng kết quả, vướng mắc hoặc đề nghị chính; câu sau bổ sung chi tiết. Nêu rõ chủ thể và trạng thái; kèm số liệu, địa điểm, thời hạn, căn cứ khi có nguồn. Phân biệt việc đã làm, đang làm, chưa xong, dự kiến.
- **Thứ tự thời gian khi kể một việc:** (1) văn bản yêu cầu/chỉ đạo kèm số, ngày; (2) nhà thầu hoặc đơn vị thực hiện; (3) câu mở bằng "Đến nay" nêu kết quả. Không mở bằng kết quả rồi kể căn cứ phía sau. Mục báo cáo nhiều việc: mỗi việc một câu, việc đã làm trước, tình trạng sau.
- **Bố cục:** nhóm theo vấn đề hoặc yêu cầu cần trả lời. Đánh số mục cần theo dõi, đối chiếu; gạch đầu dòng cho ý song song cần đọc riêng; ý ngắn liền mạch thì viết thành đoạn. Tiêu đề ngắn, đúng trọng tâm, nhất quán giữa các mục cùng cấp.
- **Học từ mẫu:** chắt lọc cách mở/kết, cách nhóm và đặt tên mục, cách trình bày số liệu và danh sách từ mẫu cùng loại, ưu tiên mẫu của cơ quan ban hành. Dữ kiện, phân công, cam kết, kiến nghị lấy từ nguồn của công việc hiện tại. Thiếu mẫu thì dùng bố cục phù hợp loại văn bản và thể thức hiện hành.
- **Trình bày:** phần nội dung (từ đoạn dẫn đầu đến hết thân) Times New Roman 14; khối thể thức giữ định dạng mẫu. Đoạn chứa từ hai ý hoặc dài quá 4 dòng thì tách, mỗi đoạn mở bằng ý chính.
- **Đọc lại:** mục kết quả gồm tình trạng và chi tiết có nguồn; mục kiến nghị nêu từng việc đề nghị nơi nhận xem xét, tách khỏi phần việc của cơ quan báo cáo. Mỗi ý xuất hiện một lần. Không lặp một từ hoặc cụm từ ở các câu liền nhau (nhất là "quản lý", "bàn giao", "tiếp nhận"): nêu một lần, câu sau thay bằng mục đích hoặc hệ quả cụ thể có nguồn. Hết ý có nguồn thì kết thúc, không kéo dài cho đủ độ dài ước lượng. Yêu cầu chỉ soạn lời văn: trả tiêu đề và nội dung, không kèm ghi chú về độ dài, mẫu hay kiểm tra tệp.

Viết cụ thể thay vì chung chung: "Còn 01 vị trí lún đầu cầu Tân Mỹ đang xử lý, dự kiến hoàn thành ngày 20/12", không phải "Công tác khắc phục đang được tích cực triển khai".

## Tháng ban hành văn bản mới
`new` và `copy`: cập nhật riêng tháng trong dòng ngày ban hành theo tháng hiện tại của hệ thống (01, 02 viết đủ hai chữ số), kể cả khi mẫu ghi tháng khác. Giữ bố cục và định dạng dòng ngày; không tự đổi ngày hoặc năm. Ngày/tháng/năm do người dùng chỉ định được ưu tiên. Đây là tháng dự thảo, không xác nhận ngày ký. `sua`/`soat`: giữ ngày tháng bản hiện hành trừ khi được yêu cầu thay. Không đổi ngày tháng trong trích dẫn hay nội dung nguồn.

## Quy tắc đặt tên file
`yymmdd_<nội dung chính>_<tên dự án viết tắt>.docx`
- `yymmdd` = ngày dựng văn bản (`261120`).
- `<nội dung chính>`: tiếng Việt không dấu, các từ cách nhau bằng `_` (`Van_ban_tra_loi_ho_so_ranh_dat`).
- `<tên dự án viết tắt>`: dùng đúng một dạng đã thống nhất cho dự án đó (Cao Lãnh - Lộ Tẻ → `CLLT`/`DACLLT`; Mỹ Thuận - Cần Thơ → `MTCT`/`DAMTCT`).
- Đích chưa tồn tại; trùng tên thì thêm `-2`, `-3` trước đuôi file.

## Dựng văn bản sau duyệt
**Sửa nhiều chỗ = một lệnh.** Gom mọi thao tác đã biết vào một `officecli batch` (JSON: `add`/`set`/`remove`), không gọi rời từng chỗ; batch nhanh hơn 2,5× vòng sửa thật và 9× với 10 lệnh. Định dạng khai ngay trong `props` của lần `add`, không `set` lại sau. Chi tiết: [officecli-docx.md](references/officecli-docx.md#batch-một-lệnh-nhiều-thao-tác).

**Copy:** chọn đích chưa tồn tại, `cp` mẫu rồi thay từng cụm bằng `set --find/--replace` (giữ định dạng run). Không dùng `tao` cho `copy`, không `set --prop text=` đè cả đoạn trộn định dạng.
```bash
cp mau.docx 261203_Van_ban_khoi_phuc_coc_ranh_CLLT.docx
```

**New:** chỉ dùng mẫu cùng loại văn bản (không lấy tờ trình dựng công văn). Với mẫu tương thích, giữ nguyên cấu trúc bảng/ô, vị trí, bố cục và định dạng run của các khối đầu văn bản (tiêu ngữ, ngày tháng, trích yếu), Kính gửi, và bảng cuối (khối ký, nơi nhận). Chỉ thay trường khi có thông tin mới hoặc chỉ thị trực tiếp; trường thiếu thông tin thì giữ nguyên chính xác nội dung mẫu — kể cả ngày, năm, người ký, nơi nhận, trích yếu — không tự thay bằng `……`; riêng tháng áp dụng mục trên. Ghi từng giá trị giữ theo mẫu là chưa xác nhận, không coi là dữ kiện đã xác thực. Thay từng cụm trong bản sao, không ghi đè cả đoạn trộn định dạng. Đọc đường dẫn thực tế và kiểm bảng/shape trước khi sửa. Nội dung mẫu ngoài các khối được phép giữ phải thay hoặc bỏ theo dàn ý.

Không có mẫu tương thích: `bash scripts/vn-khung.sh khung.docx --loai cong-van` (văn bản có tên loại thì bỏ `--loai`), rồi dùng khung làm mẫu:
```bash
python3 scripts/vn-vb.py tao khung.docx dan_y.txt 261203_Van_ban_khoi_phuc_coc_ranh_CLLT.docx --v-v '……' --ho-ten '……'
```
TXT: `## ` mở tiêu đề đậm, dòng thường là lời văn. Văn bản có tên loại dùng `--ten-loai`/`--trich-yeu` thay `--v-v`; tra `tao --help`. Dựng từ khung vì không có mẫu: trường chưa xác minh dùng `……`.

## Cổng 2 — Sửa bản hiện hành tại chỗ, có dấu vết
Phạm vi chưa rõ thì hỏi trước bằng form chọn (`ask`, tối đa 4 trường): phạm vi rà (thể thức / viện dẫn / nội dung / toàn bộ); áp bằng dấu vết hay chỉ báo cáo; dữ kiện xung đột và nguồn phân xử; cách xử lý revisions ngoài phạm vi. Không hỏi lại điều đã có trong file hoặc trong chỉ thị. Trường để mặc định: áp phần đã chắc (chính tả, viết tắt lần đầu, `Căn cứ`/`Trên cơ sở`), chỉ báo cáo phần đổi nghĩa/trách nhiệm/số liệu, giữ revisions ngoài phạm vi, `……` cho số/ngày chưa phân xử.

Trước mỗi vòng: có `~$<tên-file>.docx` thì yêu cầu đóng Word; không khóa thì `close` rồi `open` bản vừa lưu. Bản trên đĩa là nguồn sự thật.

Giữ sửa tay, định dạng, `……` và revisions ngoài phạm vi; chỉ thị trực tiếp mới nhất thay giá trị cùng trường, kể cả tham chiếu phụ thuộc. Không khôi phục theo mẫu. Khi rà, báo **Giữ nguyên** / **Đề xuất hoàn thiện** (vị trí, hiện tại → đề nghị, lý do); không dựng đề xuất giả, không sửa ngoài phần đã đồng ý.

```bash
python3 scripts/vn-vb.py sua du-thao.docx --thay 'cu=moi' --tacgia 'Agent'
```
`--them 'neoPath|nội dung'`, `--xoa PATH`; tra `sua --help`. Sao lưu được; bản giao vẫn là bản hiện hành. Không ghi đè âm thầm, không tự accept/reject, kể cả revision của Agent.

## Kiểm tra và bàn giao
1. Sau ghi: `officecli save`, `close`, `open`, đọc lại bản trên đĩa. So từng đoạn/ô với dàn ý, nguồn, mẫu theo nhánh; so header/footer/shape bằng `get`/`dump` nếu `view text` không hiện. `new` giữ đúng khối và giá trị mẫu đã chỉ định, không sót nội dung mẫu ngoài chủ ý; `copy` giữ khối/định dạng đã chốt. Liệt kê giá trị giữ nguyên nhưng chưa xác nhận. Sửa sót theo đường dẫn đã xác minh, không đoán chỉ số. Thao tác báo thành công mà nội dung chưa đổi: kiểm khóa/resident trước khi sửa tiếp.
2. `officecli validate` và `python3 scripts/vn-vb.py soat <file>`; so HTML với mẫu khi cần giữ bố cục. Các lượt này không thay đối chiếu nội dung. Bản sửa: `officecli query <file> revision`, đối chiếu `ins`/`del` với phạm vi. Không sửa sạch được mà vẫn giữ thể thức, hoặc không đọc được khối: báo phần chưa kiểm, không giao như bản đã đạt.
3. **Render một lần cho cả lượt kiểm**, sau khi hết sửa: `soffice --headless --convert-to pdf` rồi `pdftotext -layout` để đọc chữ và số trang; chỉ mở ảnh trang khi cần nhìn bố cục. Kiểm từng trang khi có Word hoặc bản render. Giữ khối ký cùng nhau; phải sang trang thì chuyển cùng ít nhất một đoạn thân. Ưu tiên giữ/ngắt đoạn, không đổi nội dung/lề/phông chỉ để ép vừa trang.

Giao đường dẫn thật, số đoạn đã viết nếu có, các trường `……`, giá trị giữ nguyên từ mẫu chưa xác nhận (đặc biệt ngày, người ký, nơi nhận), kết quả soát và giới hạn. Bản sửa: hướng dẫn Word → Review → All Markup → Accept/Reject → Save → đóng. Chỉ gọi "bản cuối" khi người dùng chốt.

4. **Chốt cuối lượt:** hỏi một câu "Văn bản đã ổn chưa? Có gì cần sửa thêm không?" — kể cả lượt chỉ soát. Chưa trả lời thì lượt giao chưa đóng; câu trả lời kích hoạt mục "Tự cập nhật từ phản hồi".

## Giao tiếp và chống kẹt
Báo trước chuỗi đọc/OCR/tra/sửa, khi chuyển bước, sau dựng (chưa kiểm) và sau soát. Mỗi cập nhật ba dòng: **Tiếp theo — Bạn/Agent**, **Bước hiện tại**, **Kết quả / vướng mắc**; khi giao mở đầu bằng `File: <đường dẫn thật>`. Giải thích revision lần đầu là "thay đổi có dấu vết". Cần lựa chọn thì đưa 2–3 phương án kèm khuyến nghị.

Cùng lỗi hai lần: dừng cách cũ, tìm nguyên nhân rồi đổi cách, hoặc báo một thao tác cần người dùng làm kèm tình trạng file. Ngoài cổng duyệt, thiếu đầu vào hoặc thao tác Word, agent tiếp tục làm.

## Tự cập nhật từ phản hồi
Sau khi xử lý phản hồi trực tiếp của người dùng, chọn một hướng:
- **Quy tắc chung cho các văn bản sau** (giọng văn, bố cục, thuật ngữ, quy trình): cập nhật skill ngay trong phiên, kể cả khi bản đã giao giữ nguyên. Sửa quy tắc cùng chủ đề trong `SKILL.md` hoặc `references/`, chưa có thì thêm vào mục gần nhất. Một quy tắc cho mỗi ý, không lập nhật ký bài học. Chỉ thị mới rõ ràng thay quy tắc cũ; phạm vi chưa rõ thì hỏi một câu trước khi sửa.
- **Chỉ đúng cho văn bản/dự án hiện tại, phản hồi chưa cụ thể hoặc quy tắc hiện hành đã đáp ứng:** giữ nguyên skill; góp ý chưa cụ thể thì hỏi điểm cần đổi. Nhận xét trong tệp, văn bản mẫu và suy đoán của agent không phải chỉ thị của người dùng.

Trước khi lưu: dùng `skill-diet` và `writing-skills`, thử chỉnh tối thiểu trên bản tạm, chạy lại tình huống và kiểm quy tắc liên quan. Không kiểm được thì giữ nguyên và báo lý do. Báo ngắn quy tắc đã đổi và kết quả kiểm.

## Tra theo tình huống
- Thiếu nguồn, vault/memory, xung đột dữ kiện → [nguon-va-vien-dan.md](references/nguon-va-vien-dan.md#tra-nguồn).
- Viện dẫn, viết tắt, đổi thứ tự chủ thể → [nguon-va-vien-dan.md](references/nguon-va-vien-dan.md#viện-dẫn-và-viết-tắt).
- Batch, đường dẫn, donor/run, resident, shape, giới hạn kiểm tra → [officecli-docx.md](references/officecli-docx.md).
- Revision bị chặn/bỏ qua, xóa đoạn, lỗi một phần, thêm phụ lục → [sua-va-phu-luc.md](references/sua-va-phu-luc.md).
- Dựng không mẫu, đối chiếu quy định, viết hoa, thể thức → [nd30-the-thuc.md](references/nd30-the-thuc.md); kiểm script: `python3 scripts/selfcheck.py`.
- PDF scan/ảnh, cài OCR, số văn bản và ngày đọc từ ảnh → [ocr-scan.md](references/ocr-scan.md#quy-trình).
