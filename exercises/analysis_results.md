# Phân tích bổ sung · Day 27

Các kết quả bên dưới dùng giá trong bài lab và dữ liệu offline.

## Routing · 1.000 ticket giả lập, seed 42

| Human USD/ticket | Ngưỡng chọn | Resolution | Escalation | USD/resolved | Sonnet USD/resolved | Tiết kiệm so với Sonnet |
|---:|---:|---:|---:|---:|---:|---:|
| $0.00 | 0.6 | 90.5% | 17.4% | $0.001994 | $0.008186 | +75.64% |
| $0.01 | 0.6 | 90.5% | 17.4% | $0.003044 | $0.008359 | +63.58% |
| $0.10 | 0.8 | 97.1% | 42.0% | $0.006871 | $0.009916 | +30.70% |
| $0.50 | 0.9 | 98.0% | 70.7% | $0.016405 | $0.016833 | +2.55% |
| $1.50 | 1.0 | 98.3% | 100.0% | $0.034536 | $0.034127 | -1.20% |

## Prompt caching · Sonnet, 8.000 prefix + 200 suffix + 500 output

Dự báo cho 100.000 request/ngày trong 30 ngày, với hit rate giả định và giữ nguyên lượng output.

| Hit rate | 5 phút/tháng | 1 giờ/tháng |
|---:|---:|---:|
| 0% | $76,200 | $112,200 |
| 20% | $64,680 | $93,480 |
| 50% | $47,400 | $65,400 |
| 80% | $30,120 | $37,320 |
| 90% | $24,360 | $27,960 |
| 100% | $18,600 | $18,600 |

Baseline không cache: $64.200/tháng. Điểm hòa vốn xấp xỉ 20,83% (5 phút) và 51,28% (1 giờ).

## Semantic cache · 16 cặp gắn nhãn, embedding trigram offline

| Ngưỡng | Guard | Hits | True hits | False hits | False misses | False-hit rate | False-miss rate |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0.80 | Tắt | 11 | 3 | 8 | 5 | 72.73% | 62.50% |
| 0.80 | Bật | 3 | 3 | 0 | 5 | 0.00% | 62.50% |
| 0.85 | Tắt | 8 | 1 | 7 | 7 | 87.50% | 87.50% |
| 0.85 | Bật | 1 | 1 | 0 | 7 | 0.00% | 87.50% |
| 0.90 | Tắt | 7 | 1 | 6 | 7 | 85.71% | 87.50% |
| 0.90 | Bật | 1 | 1 | 0 | 7 | 0.00% | 87.50% |
| 0.95 | Tắt | 0 | 0 | 0 | 8 | 0.00% | 100.00% |
| 0.95 | Bật | 0 | 0 | 0 | 8 | 0.00% | 100.00% |

False-hit rate = false hits / hits, quy ước bằng 0 khi không có hit. False-miss rate = false misses / số cặp cùng đáp án.

## Log sampling · Theo policy cố định, seed 7

| Chỉ số | Ban đầu | Giữ lại | Loại | Tỉ lệ giữ |
|---|---:|---:|---:|---:|
| Trace có ít nhất một log | 5,000 | 1,015 | 3,985 | 20.30% |
| Log | 50,000 | 8,538 | 41,462 | 17.08% |
| ERROR | 98 | 98 | 0 | 100.00% |

Với giả định 4 KB/log, cost ingest + index trên tập giả lập là $0.105000 → $0.017930, giảm $0.087070 (82.92%, 5.86× volume).
Dự báo ở 1 triệu log/ngày: $2.1000 → $0.3586/ngày.

## Demo offline ở thư mục gốc

Demo cascade báo phần trăm tiết kiệm theo tổng chi phí. Câu trả lời bài 3 dùng chi phí trên mỗi ticket được giải quyết.

<details><summary>finops_trace_tagging.py · exit 0</summary>

```text
[BLOCKED] Thiếu tag bắt buộc! Mọi LLM call phải có: user_id, feature, model.

=== BÁO CÁO FINOPS (CHỈ PROD) ===
Tổng chi phí: $0.7155

--- Per Feature (Ưu tiên tối ưu) ---
  summary             : $0.5000 (69.9%)
  support_chat        : $0.2000 (28.0%)
  faq_bot             : $0.0155 (2.2%)

--- Per Model (So sánh cost/value) ---
  claude-sonnet-5-5   : $0.7000 (97.8%)
  claude-haiku-5-5    : $0.0155 (2.2%)

--- Per Tenant (Multi-tenant billing) ---
  acme_corp           : $0.5155 (72.0%)
  startup_x           : $0.2000 (28.0%)

--- Per User (Tìm power user) ---
  u_001               : $0.5000 (69.9%)
  u_002               : $0.2000 (28.0%)
  u_003               : $0.0155 (2.2%)

--- Per Cohort / Plan (Margin analysis) ---
  enterprise          : $0.5155 (72.0%)
  free                : $0.2000 (28.0%)
```

</details>

<details><summary>model_cascade_pareto.py · exit 0</summary>

```text
Baseline (100% Sonnet): Resolution=98.3% | Total=$8.0470 | $/resolved=$0.00819

Threshold | Escalate | Resolution | Total Cost | $/Resolved | SLO Gate
--------------------------------------------------------------------------
      0.0 |    0.0% |     81.8% | $   0.4023 | $  0.00049 | FAIL
      0.1 |    0.0% |     81.8% | $   0.4023 | $  0.00049 | FAIL
      0.2 |    0.0% |     81.8% | $   0.4023 | $  0.00049 | FAIL
      0.3 |    0.0% |     81.8% | $   0.4023 | $  0.00049 | FAIL
      0.4 |    5.6% |     84.7% | $   0.8581 | $  0.00101 | FAIL
      0.5 |   10.7% |     87.4% | $   1.2650 | $  0.00145 | FAIL
      0.6 |   17.4% |     90.5% | $   1.8048 | $  0.00199 | PASS
      0.7 |   24.0% |     93.8% | $   2.3375 | $  0.00249 | PASS
      0.8 |   42.0% |     97.1% | $   3.7720 | $  0.00388 | PASS
      0.9 |   70.7% |     98.0% | $   6.0767 | $  0.00620 | PASS
      1.0 |  100.0% |     98.3% | $   8.4493 | $  0.00860 | PASS

==> NGƯỠNG TỐI ƯU: threshold = 0.6 (Resolution 90.5%, tiết kiệm 77.6% so với 100% Sonnet)
```

</details>
