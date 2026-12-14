# Bài làm Ngày 27 · FinOps

Họ tên: Trần Đăng Khoa
Mã sinh viên: 2A202603364

Các số liệu dưới đây được tính từ fixture hoặc kịch bản giả lập có seed cố định. Chi phí dự báo dùng bảng giá của lab và giả định lưu lượng ghi ở từng mục. Độ trễ ở bài 7 lấy từ fixture. Hướng dẫn chạy lại nằm trong [biên bản kiểm tra](AUDIT.md).

## Bài 1 · Unit economics

1. Haiku tốn **$0.0005/call**, rẻ bằng **1/20** Sonnet ($0.0100/call). Tính cả model, tool và chuyển người, Haiku tốn **$0.648571/ticket được agent giải quyết**, gấp **3,93 lần** Sonnet ($0.165217). Chi phí chuyển người chiếm **$45/$45.40 = 99,12%** tổng chi phí Haiku vì agent chỉ giải quyết 70/100 ticket, so với 92/100 của Sonnet. [Cost ledger](cost_ledger.md)
2. Gọi chi phí mỗi lần chuyển người là \(h\) USD. Hai cấu hình hòa vốn khi \((3.20+8h)/92=(0.40+30h)/70\), tức \(h=187.20/2200\approx \$0.08509\). Dưới mức đó Haiku có chi phí trên mỗi ticket giải quyết thấp hơn theo mô hình của lab. Trên mức đó Sonnet có lợi thế.
3. Mỗi request hoặc token đo hoạt động đã tiêu thụ. Một ticket có thể gọi model nhiều lần, dùng tool rồi vẫn chuyển người. Chia tổng chi phí của mọi ticket cho số ticket agent giải quyết giúp chi phí retry và thất bại xuất hiện trong cùng chỉ số phục vụ quyết định.

## Bài 2 · Visibility & attribution

1. Trên 12 dòng log mẫu, **acme** đứng đầu các tenant có tên trong prod với **$0.1320**, tức **40,8%** của $0.32375. Nhóm không gán tenant là **$0.0270 (8,3%)**. Nếu khoản này thuộc hết về lawfirm, chi phí lawfirm sẽ là $0.1430 và thứ hạng sẽ đảo. Coverage theo *chi phí* của ba tag bắt buộc là **94,21%**. Thiếu tenant và thiếu tag bắt buộc là hai phép đo riêng vì tenant nằm ngoài bộ ba bắt buộc. [Showback](showback.md)
2. Gateway nên lấy `user_id` từ principal đã xác thực (kể cả service account hợp lệ), `feature` từ cấu hình route và `model` từ lựa chọn thực sự gửi tới provider. Kiểm sau khi điền các giá trị có thẩm quyền, trước mỗi call hoặc retry. Trả lỗi cấu hình rõ ràng nếu còn thiếu và theo dõi spend coverage riêng theo môi trường để xác nhận luật hoạt động.
3. Bắt đầu bằng **showback** để tenant đối soát và sửa nguồn tag trước khi phát sinh bút toán. Rủi ro là tenant thiếu động lực giảm spend khi báo cáo chưa tác động ngân sách. Có thể gắn người chịu trách nhiệm xử lý chênh lệch và tiêu chí đối soát trước khi chuyển sang chargeback.

## Bài 3 · Routing & cascade theo Pareto

1. Với gate 90% và chi phí chuyển người bằng 0, sweep chọn **0.6** trên 1.000 ticket giả lập. Cascade đạt **90,5%** resolution, gửi **17,4%** ticket sang Sonnet và tốn **$0.001994/ticket được giải quyết**, tiết kiệm **75,64%** so với Sonnet-only ($0.008186, resolution 98,3%). Trong sweep cascade, cả 11 cấu hình đều nằm trên frontier, trong đó 0.0–0.3 trùng một điểm. Khi thêm Sonnet-only, ngưỡng 1.0 bị dominate vì cùng resolution với chi phí cao hơn. [Sweep CSV](pareto.csv) · [Biểu đồ](pareto.png)
2. Với **$1.50/lần** chuyển người, lựa chọn trong sweep chuyển sang **1.0** (resolution 98,3%, $0.034536/resolved). Số trường hợp thất bại chi phối tử số. Nếu Sonnet-only cũng được xét, nó rẻ hơn ở cùng resolution ($0.034127/resolved) vì bỏ lần gọi Haiku ở mỗi ticket. [Phân tích độ nhạy](analysis_results.md)
3. Ở mức **1.0**, mọi ticket gọi Haiku rồi Sonnet. Với human cost bằng 0, tổng chi phí tăng từ khoảng $8.0470 lên $8.4493, tương đương tăng 5% trên mỗi ticket được giải quyết vì số ticket giải quyết giữ nguyên.
4. Dùng dữ liệu holdout có nhãn theo tenant, nhóm độ khó và loại tác vụ. Kiểm calibration của confidence, lỗi tự tin cao, khoảng tin cậy của resolution, p95 latency/TTFT khi gọi nối tiếp, retry và chi phí chuyển người thực. Dùng canary có giám sát và rollback khi chất lượng hoặc SLO lệch.

## Bài 4 · Prompt caching

1. Điều kiện hòa vốn là \(h=(w-1)/(w-r)\), với \(w\) là hệ số ghi, \(r\) là hệ số đọc. Sonnet hòa vốn ở **20,83%** (5 phút) và **51,28%** (1 giờ). Chọn 1 giờ khi reuse sau phút thứ 5 đủ bù premium ghi. So trực tiếp, \(h_{1h}>(0.75+1.20h_{5m})/1.95\). Nếu TTL 5 phút đã đạt 80% hit thì TTL 1 giờ phải vượt khoảng **87,69%** để rẻ hơn. [Đường hòa vốn](cache_break_even.png) · [Bảng chi phí](analysis_results.md)
2. Cache so khớp chính xác chuỗi prefix tới breakpoint. Order ID ở đầu làm prefix đổi giữa các đơn dù system, policy và tools giống nhau, nên các đơn mới vẫn ghi cache với premium. Mô phỏng 10 request bỏ qua TTL cho **2 hit/8 miss** với ID đứng trước và **9 hit/1 miss** với phần ổn định đứng trước. Trên lưu lượng có nhiều ID duy nhất, hit rate layout đầu có thể gần 0%.
3. Ở TTL 5 phút, 80% hit, chi phí là \(0.016(0.8\times0.05+0.2\times1.25)+0.0004+0.005=\$0.01004\)/request. Output chiếm **$0.005/$0.01004 ≈ 49,80%**. Giảm token output bằng cấu trúc trả lời gọn hơn và kiểm lại chất lượng. Cùng lưu lượng 100.000 request/ngày trong 30 ngày, mô hình dự báo giảm từ **$64.200 xuống $30.120/tháng (53,08%)**.
4. **BLOCKED.** Không có executable llama.cpp và model GGUF phù hợp được xác nhận trong môi trường thử. Hit rate mô phỏng ở trên bỏ qua TTL. Chưa đo TTFT của llama.cpp.

## Bài 5 · Semantic-cache trap

1. Ở ngưỡng **0.85**, 8/16 cặp được tái sử dụng, trong đó 7 sai, nên false-hit rate là **87,50%**. Ví dụ, trả tình trạng của đơn khác có thể hướng khách tới thao tác sai hoặc tiết lộ thông tin ngoài phạm vi đơn họ hỏi. Entity guard giữ 1 hit đúng và chặn cả 7 hit sai ở mức này. Cả hai chế độ bỏ sót 7/8 cặp cùng đáp án (87,50%). [Bảng ngưỡng và false miss](analysis_results.md)
2. Ngưỡng **0.95** cho **0 hit** trên fixture, bỏ cả 8 paraphrase đúng. False-hit rate 0% ở hàng đó là quy ước khi mẫu số bằng 0. Ở 0.80, guard giữ 3 paraphrase, chặn 8 hit sai và còn 5 false miss.
3. Guard chỉ so tập mã có chữ số. Phủ định, ngày viết bằng chữ, vai trò hoặc thứ tự của hai mã, phiên bản chính sách và phạm vi quyền có thể thay đáp án dù tập mã khớp. Với dữ liệu theo khách hàng, khóa cache cần chứa tenant, phạm vi quyền và phiên bản dữ liệu liên quan.
4. **BLOCKED.** Phiên làm việc thiếu `GEMINI_API_KEY` khả dụng. Nếu embedding thật đẩy điểm paraphrase lên mà vẫn phân biệt được ID, precision/recall có thể cùng cải thiện. Nếu near-miss cũng tăng điểm, vùng chồng lấn có thể giữ nguyên hoặc lớn hơn. Cần đo điểm và cùng bảng true hit/false hit/false miss trên 16 cặp để phân biệt hai khả năng.

## Bài 6 · Log sampling

1. Tập seed 7 giảm từ **50.000 xuống 8.538 log**, tương đương **5,86×** hay **82,92%**. Policy giữ toàn bộ trace có ERROR/WARN, chậm hoặc đắt và giữ thêm các log của trace thường. Chỉ riêng nhóm giữ bắt buộc đã giới hạn mức giảm. Cả **98/98 ERROR** còn lại. Giá giả định 4 KB/log cho **$0.105000 → $0.017930** trên tập này. [Số trace, log và dự báo chi phí](analysis_results.md)
2. Một bucket ổn định theo trace ID giữ các bước cùng mức log theo nhóm và lặp lại được. DEBUG của trace thường nằm trong tập được giữ INFO, giúp nối lại ngữ cảnh khi debug. Tung riêng theo event có thể giữ một bước mà làm mất các bước giải thích nó.
3. Head sampling quyết định trước khi biết tổng latency và chi phí. Nó có thể bỏ một request nhìn bình thường lúc bắt đầu nhưng cuối cùng chậm, đắt hoặc gặp ERROR/WARN sau nhiều lần gọi tool.
4. Tăng sampling tạm thời cho nhóm route/tenant đang điều tra với hạn mức event hoặc byte, thời hạn kết thúc và kiểm soát trường nhạy cảm. Giữ nhóm ERROR/WARN và outlier theo policy, theo dõi throughput và dùng số liệu ingest/index để kiểm tra ngân sách trước khi mở rộng.

## Bài 7 · Cut-validation gate

1. **Haiku-only rẻ nhất**, $0.00049/resolved (giảm 94,02% so với fixture baseline), nhưng eval **0.818** dưới 0.900 và giảm **10,2 điểm phần trăm**, vượt giới hạn 2 điểm. Cascade 0.6 là ứng viên duy nhất PASS. Nó đạt eval **0.905**, p95 latency **3.900 ms**, p95 TTFT **700 ms** và giảm chi phí **75,70%** theo fixture. Chênh lệch nhỏ với 75,64% ở bài 3 đến từ chi phí đã làm tròn trong JSON. [Kết quả 4 ứng viên](cut_gate_results.md)
2. Scale-to-zero có eval 0.920 nhưng p95 latency/TTFT đạt **9.400/8.900 ms**, vượt SLO **4.000/800 ms**. Giữ một replica warm cho request tương tác và scale-to-zero phần dung lượng burst hoặc batch. Cần đo cold-start, p95 TTFT và lượng chi phí giữ được trên tải đêm đại diện trước khi triển khai.
3. Dynamic prefix vẫn giữ eval và độ trễ trong SLO nhưng chi phí **tăng 11,11%**. Điều kiện tiết kiệm bảo vệ mục tiêu của thay đổi. Nếu bật cache, đưa phần ổn định lên trước rồi chạy lại gate với hit rate đo từ lượt replay.
4. Chạy gate trong CI với tập eval được version hóa trước khi đổi config router, TTL hoặc autoscaling. Bắt buộc lưu metrics và mã lỗi. Sau khi qua CI, chạy canary với SLO và rollback tự động. Ngoại lệ khẩn cấp cần người sở hữu chất lượng dịch vụ và người chịu ngân sách cùng duyệt, có lý do, thời hạn và log quyết định.
