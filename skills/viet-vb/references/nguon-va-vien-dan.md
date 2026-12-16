# Tra nguồn, viện dẫn, chỉ thị

Đọc khi thiếu dữ kiện, phải tra vault/memory, hai nguồn lệch nhau, hoặc cần chuẩn hóa viện dẫn/viết tắt.

## Tra nguồn

Tra hồ sơ hiện hành trước; trường còn thiếu hoặc người dùng nói “đã cung cấp” thì tra Obsidian/Hindsight trước khi hỏi lại.

| Nguồn/tình huống | Hành động |
|---|---|
| Obsidian | **REQUIRED SUB-SKILL:** `obsidian-vault`. Liệt kê vault; nếu `vault://` trống, đọc cấu hình Obsidian của máy để tìm vault thật. Không dùng đường dẫn ví dụ của skill như cấu hình thực tế. |
| Ghi chú đã chuyển chỗ | Tìm tên/nội dung trong các ghi chú hiện hành bằng glob/grep có giới hạn phạm vi. Mở file gốc đúng đường dẫn mới; `.smart-env`, cache và `.trash` chỉ là đầu mối, không phải bản hiện hành. |
| Hindsight/memory | Đọc schema công cụ recall hiện có, tìm theo dự án + đơn vị + trường thiếu. Dùng ký ức để tìm hồ sơ hoặc nhận diện dữ kiện user từng xác nhận; ghi rõ nguồn ký ức khi chưa đối chiếu tài liệu. Không giả vờ đã tra nếu công cụ không khả dụng. |
| Hai nguồn lệch nhau | Ghi đúng từng giá trị, đối chiếu bản ký/scan gốc; OCR tên, số, ngày phải xem lại ảnh. Chưa phân xử được thì `……` và nêu mâu thuẫn, không tự “chuẩn hóa” số/ký hiệu. |

Tên pháp nhân, số/ngày hợp đồng, số tiền và trách nhiệm pháp lý cần hồ sơ nguồn hoặc xác nhận trực tiếp của user; memory không biến thành chứng cứ đã đọc. Tài liệu cũ có thể xác nhận tên đơn vị nhưng không tự xác nhận người ký, cơ quan chủ quản hay tình trạng hiện nay. Không ghi dữ kiện riêng dự án thành quy tắc cố định trong skill.

Ví dụ: ghi chú ghi `799/PMUMY-HĐTV`, memory ghi `799/PMUMT-HĐTV` → đọc bản ký; chưa đọc được thì để `……`, không sửa một chữ vì “mã cơ quan thường là PMUMT”.

## Viện dẫn và viết tắt

1. **Viện dẫn:** theo [Nghị định 30](nd30-the-thuc.md#6-nội-dung-ô-6), lần đầu ghi loại, số/ký hiệu, ngày, cơ quan ban hành và trích yếu; luật/pháp lệnh chỉ ghi loại và tên. Lần sau dùng loại và số/ký hiệu khi đã nhận diện đầy đủ. Thiếu dữ kiện thì tra hồ sơ, chưa xác định được dùng `……`.
2. **Chọn từ dẫn — `Căn cứ` hay `Trên cơ sở`:** so cấp của cơ quan ban hành văn bản được dẫn với cơ quan ban hành văn bản đang viết.
   - `Căn cứ` — văn bản dẫn của cơ quan **cấp cao hơn hoặc ngang cấp**; gồm cả hợp đồng, biên bản, văn bản do chính cơ quan ban hành hoặc giữa cơ quan ban hành với đối tác.
   - `Trên cơ sở` — văn bản dẫn của cơ quan **cấp thấp hơn** (đơn vị trực thuộc, nhà thầu, chính quyền xã so với cơ quan cấp trên).
   - Văn bản không có số (biên bản, báo cáo chưa cấp số): ghi loại + ngày, bỏ phần số; vẫn theo đúng từ dẫn ở trên.
   - Cơ quan khác hệ thống thứ bậc (Sở Xây dựng tỉnh với Ban QLDA thuộc Bộ, cơ quan trung ương với địa phương không trực thuộc): coi là **ngang cấp**, dùng `Căn cứ`.

   Mỗi văn bản được dẫn **một đoạn riêng**, theo thứ tự: loại văn bản, số, ngày, cơ quan ban hành, trích yếu (`về việc …`); kết mỗi đoạn bằng `;`, đoạn cuối bằng `.`.
   Tên cơ quan, địa danh trong đoạn dẫn **ghi nguyên văn như hồ sơ/đề bài**, không rút gọn; đọc lại từng tên xã/huyện/tỉnh trước khi chốt.

   Ví dụ cấp thấp hơn: “Trên cơ sở Văn bản số 5635/UBND-KT ngày 03/12/2026 của Ủy ban nhân dân (UBND) xã Mỹ An Hưng về việc khắc phục sạt lở công trình đường gom tuyến chính N2B thuộc Dự án đầu tư nâng cấp tuyến Cao Lãnh - Lộ Tẻ trên địa phận xã Mỹ An Hưng”.
   Ví dụ ngang cấp: “Căn cứ Hợp đồng thi công xây dựng công trình số 766/PMUMT-HĐXL ngày 22/3/2024 giữa Ban QLDA Mỹ Thuận và Liên danh Cầu 7 Thăng Long – Xây dựng Nghệ An – Trường Thành – Coinco 703 – Thi Sơn”.
3. **Tên đơn vị và viết tắt:** hình thức lần đầu ở `SKILL.md` (Viết tắt lần đầu). Cặp đã dùng thống nhất: “Ban Quản lý dự án (QLDA) Mỹ Thuận” → “Ban QLDA Mỹ Thuận”; “Ủy ban nhân dân (UBND) tỉnh Đồng Tháp” → “UBND tỉnh Đồng Tháp”; “tư vấn giám sát (TVGS)”, “tư vấn thiết kế (TVTK)”. Với chữ viết tắt hoặc tên pháp nhân chưa xác định, tra nguồn hoặc hỏi, không tự đặt tên đầy đủ.

Ví dụ lần đầu: “Công văn số 2629/PMUMT-ĐHDA3 ngày 02/10/2026 của Ban Quản lý dự án (QLDA) Mỹ Thuận” và “Công văn số 3038/UBND-ĐTQH ngày 10/9/2026 của Ủy ban nhân dân (UBND) tỉnh Đồng Tháp”. Sau đó dùng “Ban QLDA Mỹ Thuận” và “UBND tỉnh Đồng Tháp”.

Khi rà soát bản người dùng đã sửa, đề xuất các chỗ cần bổ sung viện dẫn/khai triển viết tắt; chỉ áp dụng trong phạm vi được đồng ý bằng tracked changes, giữ nguyên những phần khác.

**Soát thứ tự viết tắt:** chỉ nói đã rà soát sau khi kiểm tra theo thứ tự đọc: đầu trang, Kính gửi, căn cứ, trích yếu, thân, nơi nhận và phụ lục. Lập thứ tự xuất hiện; lần đầu viết tên đầy đủ kèm viết tắt trong ngoặc, những lần sau dùng dạng đã giới thiệu. Không tự mở rộng tên pháp nhân từ chữ tắt; tra hồ sơ hoặc hỏi.

**Đổi thứ tự liệt kê chủ thể:** tìm mọi vị trí thực sự liệt kê cùng nhóm và đổi đồng bộ bằng tracked changes. Giữ nguyên đoạn chỉ giao trách nhiệm riêng cho một bên. Nếu người dùng xác nhận một bên đứng đầu liên danh, xếp bên đó trước trong các danh sách; không tự suy từ tên gọi.

