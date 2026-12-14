# Cost ledger · Bài 1

Hai kịch bản giả lập gồm 100 ticket mỗi kịch bản. Chi phí chuyển người là giả định $1.50/lần.

| Model | Calls | Agent resolved | Model cost | Tools | Human | Total | USD/call | USD/resolved |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| claude-sonnet-5-5 | 300 | 92 | $3.0000 | $0.2000 | $12.0000 | $15.2000 | $0.0100 | $0.165217 |
| claude-haiku-5-5 | 400 | 70 | $0.2000 | $0.2000 | $45.0000 | $45.4000 | $0.0005 | $0.648571 |

RAG Sonnet, 8.200 input và 500 output, không cache: $0.0214/request.
