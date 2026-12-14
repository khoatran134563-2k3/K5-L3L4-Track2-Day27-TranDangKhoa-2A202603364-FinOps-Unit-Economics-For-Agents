# Cut-validation gate · Bài 7

Nguồn số liệu là fixture JSON của bài 7. Độ trễ bên dưới được tính bằng nearest rank.

Gate yêu cầu eval ≥ 0.900, giảm eval ≤ 0.020, p95 latency ≤ 4000 ms, p95 TTFT ≤ 800 ms và chi phí giảm nghiêm ngặt so với baseline.

| Cấu hình | Eval | Giảm eval (điểm %) | p95 latency (ms) | p95 TTFT (ms) | USD/resolved | Tiết kiệm | Kết quả | Mã lỗi |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Baseline | 0.920 | 0.0 | 3350 | 560 | $0.00819 | — | — | — |
| cascade Haiku → Sonnet, ngưỡng 0.6 | 0.905 | 1.5 | 3900 | 700 | $0.00199 | +75.70% | PASS | — |
| 100% Haiku 5.5 | 0.818 | 10.2 | 1900 | 300 | $0.00049 | +94.02% | FAIL | eval_below_min, eval_regression |
| bật prompt cache nhưng đặt order ID lên đầu prompt | 0.920 | 0.0 | 3350 | 560 | $0.00910 | -11.11% | FAIL | no_savings |
| self-hosted, scale-to-zero ban đêm | 0.920 | 0.0 | 9400 | 8900 | $0.00680 | +16.97% | FAIL | latency_p95, ttft_p95 |

## Kết quả CLI

### cut_cascade_th06.json

```text
Ứng viên: cascade Haiku → Sonnet, ngưỡng 0.6
  eval 0.905 (baseline 0.920) | p95 latency 3900 ms | p95 TTFT 700 ms | cost thay đổi -76%
  => PASS
exit=0
```

### cut_haiku_only.json

```text
Ứng viên: 100% Haiku 5.5
  eval 0.818 (baseline 0.920) | p95 latency 1900 ms | p95 TTFT 300 ms | cost thay đổi -94%
  - FAIL [eval_below_min] eval score dưới ngưỡng tối thiểu
  - FAIL [eval_regression] eval score giảm quá mức cho phép so với baseline
exit=1
```

### cut_prefix_order_id_first.json

```text
Ứng viên: bật prompt cache nhưng đặt order ID lên đầu prompt
  eval 0.920 (baseline 0.920) | p95 latency 3350 ms | p95 TTFT 560 ms | cost thay đổi +11%
  - FAIL [no_savings] cost per resolved ticket không giảm
exit=1
```

### cut_scale_to_zero.json

```text
Ứng viên: self-hosted, scale-to-zero ban đêm
  eval 0.920 (baseline 0.920) | p95 latency 9400 ms | p95 TTFT 8900 ms | cost thay đổi -17%
  - FAIL [latency_p95] p95 latency vượt SLO
  - FAIL [ttft_p95] p95 time-to-first-token vượt SLO
exit=1
```
