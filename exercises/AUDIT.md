# Kiểm tra cuối · Day 27 FinOps

- Nhánh `main`, baseline `b8db8caf5f00276f640ff77e498a39a42a03b512`. Working tree sạch trước khi làm.
- Windows native, uv 0.13.10 và CPython 3.12.16. NumPy 2.5.5, pytest 9.2.0. Hai hình dùng Pillow 13.0.0.
- Baseline thu thập đủ 55 test và cả 55 thất bại tại các hàm khung. Lần kiểm tra cuối có 55/55 public test PASS và 9/9 kiểm tra bổ sung PASS.
- 31 TODO hoàn thành. Bảy file triển khai được sửa trong thư mục bài tương ứng. Báo cáo, bộ kiểm tra bổ sung và script sinh evidence nằm trong `exercises/`.

## Chạy lại

Từ thư mục gốc, dùng Python 3.10+ với `numpy` và `pytest` theo [dependencies](requirements.txt). Môi trường uv thông thường có thể chạy các lệnh PowerShell sau.

```powershell
uv venv --python 3.12
uv pip install -r exercises/requirements.txt
& .\.venv\Scripts\python.exe -m pytest exercises -q
& .\.venv\Scripts\python.exe -m pytest exercises/audit_checks.py -q
& .\.venv\Scripts\python.exe exercises/reproduce.py
uv pip install "Pillow>=11"
& .\.venv\Scripts\python.exe exercises/reproduce.py --plots
```

Trong phiên audit, Windows Application Control chặn executable trong `.venv`. Lệnh uv dùng Python đã có trong thư mục quản lý của uv để cài dependency vào `.venv/Lib/site-packages`. Test và script chạy từ cùng trình thông dịch với `PYTHONPATH` trỏ tới thư mục dependency đó. Khi cần chạy lại theo bố trí này:

```powershell
$labPython = Join-Path $env:APPDATA 'uv/python/cpython-3.12-windows-x86_64-none/python.exe'
$env:PYTHONPATH = (Resolve-Path .venv/Lib/site-packages).Path
$env:PYTHONUTF8 = '1'
& $labPython -m pytest exercises -q
& $labPython -m pytest exercises/audit_checks.py -q
& $labPython exercises/reproduce.py --plots
```

`reproduce.py` ghi lại cost ledger, output CLI của showback và cut gate, sweep Pareto, phân tích bổ sung và output hai demo offline. Cờ `--plots` tạo hai PNG. Kịch bản routing và log sampling dùng seed mặc định 42 và 7. [Báo cáo phân tích](analysis_results.md)

## Rubric và bằng chứng

| Bài | TODO | Public test PASS | Evidence |
|---|---:|---:|---|
| EX01 | 4/4 | 11/11 | [Cost ledger](cost_ledger.md) |
| EX02 | 5/5 | 8/8 | [Showback](showback.md) |
| EX03 | 5/5 | 8/8 | [Sweep CSV](pareto.csv) · [Pareto PNG](pareto.png) |
| EX04 | 5/5 | 6/6 | [Bảng chi phí](analysis_results.md) · [Break-even PNG](cache_break_even.png) |
| EX05 | 5/5 | 9/9 | [Bảng threshold và entity guard](analysis_results.md) |
| EX06 | 5/5 | 6/6 | [Bảng volume, retention và chi phí](analysis_results.md) |
| EX07 | 2/2 | 7/7 | [Kết quả gate và exit code](cut_gate_results.md) |

Phần tự động xác minh được 55/55 public test. Bản trả lời gồm toàn bộ câu hỏi bắt buộc và ghi trạng thái ở các câu hỏi thí nghiệm tùy chọn. README giao TA công bố ngưỡng điểm và đánh giá lập luận. Điểm báo cáo, điểm bonus và trọng số chờ TA xác nhận. Không có submission checker riêng trong repo.

## Kiểm tra độc lập

Lần kiểm tra nộp bài đối chiếu lại từ baseline và tính lại bằng phép toán độc lập với các hàm triển khai. EX01 và EX04 dùng phân số. EX02 và EX07 dùng giá trị thập phân từ JSON gốc. EX03 và EX06 dựng lại dữ liệu từ seed. EX05 đếm trigram bằng bộ đếm thưa và tính lại cosine trên JSONL. Kết quả khớp số liệu công bố trong báo cáo và CSV.

- Đã sửa sai số cộng dồn của cascade làm kết quả đổi nhẹ khi chỉ đảo thứ tự ticket.
- Đã sửa nearest rank cho percentile dương rất nhỏ và chặn đầu vào không hữu hạn trong cut gate. Trước khi sửa, chi phí ứng viên NaN có thể qua gate.
- Bảng semantic cache ghi thêm false-miss rate. Tại 0.85, cả hai chế độ bỏ sót 7/8 cặp cùng đáp án (87,50%).

- [Audit checks](audit_checks.py) kiểm tra chi phí long-context kết hợp cache, reasoning và Batch, đối soát spend, ngưỡng bằng confidence, Pareto tie, phép tính caching, vector rỗng, mã có dấu gạch nối, sampling và các điều kiện biên của gate.
- Các đầu ra được sinh lại và đối chiếu theo hash. Hai PNG được mở để kiểm tra nhãn và dữ liệu. Link nội bộ, khoảng trắng và Git diff được rà soát.
- So sánh với baseline xác nhận public test, các fixture, bảng giá, SLO, README, code demo và dependency files giữ nguyên. Đã kiểm tra các mẫu credential phổ biến trong tập tin nộp.
- Cut gate chạy đủ bốn ứng viên. Exit 0 cho cascade 0.6. Exit 1 cho ba trường hợp vi phạm. Cả hai demo offline chạy exit 0. [Cut gate](cut_gate_results.md) · [Demo](analysis_results.md)
- Matplotlib không import được do Windows chặn module `pyexpat`. Biểu đồ được sinh và kiểm tra bằng Pillow.

| Mục tùy chọn | Trạng thái | Evidence |
|---|---|---|
| Pareto và độ nhạy routing | PASS | [Pareto](pareto.png) · [Chi phí chuyển người](analysis_results.md) |
| Độ nhạy caching và biểu đồ hòa vốn | PASS | [Biểu đồ](cache_break_even.png) · [Dự báo](analysis_results.md) |
| Semantic threshold, entity guard và chi phí log | PASS | [Bảng kết quả](analysis_results.md) |
| Kiểm tra biên bổ sung, hai demo offline | PASS | [Audit checks](audit_checks.py) · [Output demo](analysis_results.md) |

## Khai báo sử dụng AI

Theo phạm vi được giảng viên cho phép, Codex hỗ trợ phân tích đề, thiết lập môi trường, triển khai và debug, chạy kiểm thử, tính toán số liệu, tạo báo cáo và thực hiện audit. Khai báo này mô tả phần việc Codex đã thực hiện. Việc tự kiểm chứng hoặc xác nhận của học viên do học viên thực hiện.
