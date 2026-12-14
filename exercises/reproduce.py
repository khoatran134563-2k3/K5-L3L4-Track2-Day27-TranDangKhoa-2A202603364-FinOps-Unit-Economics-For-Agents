"""Generate the Day 27 offline evidence from the supplied fixtures and seeded scenarios."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from math import fsum
from pathlib import Path

from ex01_unit_economics import cost_calculator as ledger
from ex02_attribution import attribution
from ex03_cascade_pareto import cascade
from ex04_prompt_caching import caching
from ex05_semantic_cache_trap import trap
from ex06_log_sampling import sampler
from ex07_cut_gate import gate

ROOT = Path(__file__).resolve().parent
THRESHOLDS = [i / 10 for i in range(11)]
QUALITY_GATE = 0.90
SONNET = cascade.LARGE


def write(name, content):
    (ROOT / name).write_text(content.rstrip() + "\n", encoding="utf-8")


def run_script(path, *args, expected_exit=0):
    result = subprocess.run(
        [sys.executable, str(path), *map(str, args)], cwd=ROOT, check=False,
        capture_output=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    if result.returncode != expected_exit:
        raise RuntimeError(f"{path} exited {result.returncode}\n{result.stdout}{result.stderr}")
    return result.stdout.strip()


def cost_ledger():
    lines = [
        "# Cost ledger · Bài 1",
        "",
        "Hai kịch bản giả lập gồm 100 ticket mỗi kịch bản. Chi phí chuyển người là giả định $1.50/lần.",
        "",
        "| Model | Calls | Agent resolved | Model cost | Tools | Human | Total | USD/call | USD/resolved |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    scenarios = [(SONNET, 3, 92), (cascade.SMALL, 4, 70)]
    for model, calls, resolved in scenarios:
        tickets = ledger.build_scenario(model, calls, resolved)
        model_cost = fsum(ledger.request_cost(m, u) for t in tickets for m, u in t.calls)
        tools = fsum(t.tool_cost_usd for t in tickets)
        human = fsum(t.human_escalation_cost_usd for t in tickets)
        total = fsum(map(ledger.ticket_cost, tickets))
        unit = ledger.cost_per_resolved_ticket(tickets)
        lines.append(
            f"| {model} | {len(tickets) * calls} | {resolved} | ${model_cost:.4f} | "
            f"${tools:.4f} | ${human:.4f} | ${total:.4f} | "
            f"${model_cost / (len(tickets) * calls):.4f} | ${unit:.6f} |"
        )
    rag = ledger.request_cost(SONNET, ledger.Usage(uncached_input=8200, output=500))
    lines.extend(["", f"RAG Sonnet, 8.200 input và 500 output, không cache: ${rag:.4f}/request."])
    write("cost_ledger.md", "\n".join(lines))


def gate_report():
    directory = ROOT / "ex07_cut_gate" / "data"
    baseline_path = directory / "baseline.json"
    baseline, slo = gate.load_json(baseline_path), gate.load_json(directory / "slo.json")
    lines = [
        "# Cut-validation gate · Bài 7",
        "",
        "Nguồn số liệu là fixture JSON của bài 7. Độ trễ bên dưới được tính bằng nearest rank.",
        "",
        f"Gate yêu cầu eval ≥ {slo['min_eval_score']:.3f}, giảm eval ≤ {slo['max_eval_drop']:.3f}, "
        f"p95 latency ≤ {slo['p95_latency_ms']} ms, p95 TTFT ≤ {slo['p95_ttft_ms']} ms "
        "và chi phí giảm nghiêm ngặt so với baseline.",
        "",
        "| Cấu hình | Eval | Giảm eval (điểm %) | p95 latency (ms) | p95 TTFT (ms) | USD/resolved | Tiết kiệm | Kết quả | Mã lỗi |",
        "|---|---:|---:|---:|---:|---:|---:|---|---|",
        f"| Baseline | {baseline['eval_score']:.3f} | 0.0 | {gate.percentile(baseline['latency_ms'], 95)} | "
        f"{gate.percentile(baseline['ttft_ms'], 95)} | ${baseline['cost_per_resolved']:.5f} | — | — | — |",
    ]
    transcripts = []
    for path in sorted(directory.glob("cut_*.json")):
        candidate = gate.load_json(path)
        passed, reasons = gate.validate_cut(baseline, candidate, slo)
        drop = baseline["eval_score"] - candidate["eval_score"]
        cost = candidate["cost_per_resolved"]
        saving = 1 - cost / baseline["cost_per_resolved"]
        lines.append(
            f"| {candidate['name']} | {candidate['eval_score']:.3f} | {100 * drop:.1f} | "
            f"{gate.percentile(candidate['latency_ms'], 95)} | {gate.percentile(candidate['ttft_ms'], 95)} | "
            f"${cost:.5f} | {saving:+.2%} | {'PASS' if passed else 'FAIL'} | {', '.join(reasons) or '—'} |"
        )
        output = run_script(ROOT / "ex07_cut_gate" / "gate.py", baseline_path, path, expected_exit=int(not passed))
        transcripts.append(f"\n### {path.name}\n\n```text\n{output}\nexit={int(not passed)}\n```")
    write("cut_gate_results.md", "\n".join(lines + ["", "## Kết quả CLI", *transcripts]))


def routing_analysis(lines):
    tickets = cascade.generate_eval_dataset()
    lines.extend([
        "## Routing · 1.000 ticket giả lập, seed 42",
        "",
        "| Human USD/ticket | Ngưỡng chọn | Resolution | Escalation | USD/resolved | Sonnet USD/resolved | Tiết kiệm so với Sonnet |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for human in (0, 0.01, 0.10, 0.50, 1.50):
        results = cascade.sweep(tickets, THRESHOLDS, human)
        best = cascade.choose_threshold(results, QUALITY_GATE)
        base = cascade.large_only(tickets, human)["cost_per_resolved"]
        cost = best["cost_per_resolved"]
        lines.append(
            f"| ${human:.2f} | {best['threshold']:.1f} | {best['resolution_rate']:.1%} | "
            f"{best['escalation_rate']:.1%} | ${cost:.6f} | ${base:.6f} | {1 - cost / base:+.2%} |"
        )
    return cascade.sweep(tickets, THRESHOLDS), cascade.large_only(tickets)


def caching_analysis(lines):
    lines.extend([
        "", "## Prompt caching · Sonnet, 8.000 prefix + 200 suffix + 500 output",
        "", "Dự báo cho 100.000 request/ngày trong 30 ngày, với hit rate giả định và giữ nguyên lượng output.",
        "", "| Hit rate | 5 phút/tháng | 1 giờ/tháng |", "|---:|---:|---:|",
    ])
    for rate in (0.0, 0.2, 0.5, 0.8, 0.9, 1.0):
        monthly = [
            caching.monthly_cost(caching.expected_request_cost(SONNET, 8000, 200, 500, rate, ttl), 100_000)
            for ttl in ("5m", "1h")
        ]
        lines.append(f"| {rate:.0%} | ${monthly[0]:,.0f} | ${monthly[1]:,.0f} |")
    lines.extend(["", "Baseline không cache: $64.200/tháng. Điểm hòa vốn xấp xỉ 20,83% (5 phút) và 51,28% (1 giờ)."])


def semantic_analysis(lines):
    scored = trap.score_pairs(trap.load_pairs())
    positives = sum(pair["same_answer"] for pair in scored)
    lines.extend([
        "", f"## Semantic cache · {len(scored)} cặp gắn nhãn, embedding trigram offline",
        "", "| Ngưỡng | Guard | Hits | True hits | False hits | False misses | False-hit rate | False-miss rate |",
        "|---:|---|---:|---:|---:|---:|---:|---:|",
    ])
    for threshold in (0.80, 0.85, 0.90, 0.95):
        for label, guard in (("Tắt", None), ("Bật", trap.entity_guard)):
            r = trap.evaluate_threshold(scored, threshold, guard)
            lines.append(
                f"| {threshold:.2f} | {label} | {r['hits']} | {r['true_hits']} | {r['false_hits']} | "
                f"{positives - r['true_hits']} | {r['false_hit_rate']:.2%} | "
                f"{(positives - r['true_hits']) / positives if positives else 0:.2%} |"
            )
    lines.extend(["", "False-hit rate = false hits / hits, quy ước bằng 0 khi không có hit. "
                  "False-miss rate = false misses / số cặp cùng đáp án."])


def sampling_analysis(lines):
    traces = sampler.generate_traces()
    result = sampler.summarize(traces)
    kept_traces = len({trace_id for trace_id, _ in sampler.apply_policy(traces)})
    kept, total = result["kept_logs"], result["total_logs"]
    before, after = (sampler.log_cost(n, 4) for n in (total, kept))
    lines.extend([
        "", "## Log sampling · Theo policy cố định, seed 7",
        "", "| Chỉ số | Ban đầu | Giữ lại | Loại | Tỉ lệ giữ |",
        "|---|---:|---:|---:|---:|",
        f"| Trace có ít nhất một log | {len(traces):,} | {kept_traces:,} | "
        f"{len(traces) - kept_traces:,} | {kept_traces / len(traces):.2%} |",
        f"| Log | {total:,} | {kept:,} | {total - kept:,} | {kept / total:.2%} |",
        f"| ERROR | {result['error_logs_total']} | {result['error_logs_kept']} | "
        f"{result['error_logs_total'] - result['error_logs_kept']} | "
        f"{result['error_logs_kept'] / result['error_logs_total']:.2%} |",
        "", f"Với giả định 4 KB/log, cost ingest + index trên tập giả lập là ${before:.6f} → "
        f"${after:.6f}, giảm ${before - after:.6f} ({1 - after / before:.2%}, {result['reduction']:.2f}× volume).",
        f"Dự báo ở 1 triệu log/ngày: ${20 * before:.4f} → ${20 * after:.4f}/ngày.",
    ])


def plots(results, baseline):
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.load_default(size=22)
    small = ImageFont.load_default(size=18)
    title_font = ImageFont.load_default(size=32)
    ink, blue, green, orange = "#213447", "#244964", "#167c80", "#b7441e"

    def chart(title, xlabel, ylabel, xlim, ylim, xticks, yticks):
        canvas = Image.new("RGB", (1200, 730), "white")
        draw = ImageDraw.Draw(canvas)

        def xy(x, y):
            return (150 + 990 * (x - xlim[0]) / (xlim[1] - xlim[0]),
                    583 - 490 * (y - ylim[0]) / (ylim[1] - ylim[0]))

        draw.text((150, 30), title, font=title_font, fill=ink)
        draw.text((150, 69), ylabel, font=small, fill=ink)
        draw.text((645, 642), xlabel, font=font, fill=ink, anchor="mm")
        for value, label in xticks:
            x, _ = xy(value, ylim[0])
            draw.line((x, 93, x, 583), fill="#e8edf0", width=1)
            draw.text((x, 607), label, font=small, fill=ink, anchor="mm")
        for value, label in yticks:
            _, y = xy(xlim[0], value)
            draw.line((150, y, 1140, y), fill="#e8edf0", width=1)
            draw.text((138, y), label, font=small, fill=ink, anchor="rm")
        draw.line((150, 93, 150, 583, 1140, 583), fill="#9aa9b5", width=2)
        return canvas, draw, xy

    def point(draw, xy, x, y, color, radius=6, label="", offset=(8, -20)):
        px, py = xy(x, y)
        draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=color)
        if label:
            draw.text((px + offset[0], py + offset[1]), label, font=small, fill=ink)

    def legend(draw, entries):
        for x, color, label in entries:
            draw.line((x, 689, x + 23, 689), fill=color, width=4)
            draw.text((x + 32, 689), label, font=small, fill=ink, anchor="lm")

    canvas, draw, xy = chart(
        "Cascade cost and resolution", "USD per resolved ticket", "Agent resolution rate",
        (0, 0.0094), (0.80, 1.01), [(i / 1000, f"${i / 1000:.3f}") for i in range(10)],
        [(i / 100, f"{i}%") for i in range(80, 101, 5)],
    )
    frontier = cascade.pareto_frontier([*results, baseline])
    chosen = cascade.choose_threshold(results, QUALITY_GATE)
    draw.line([xy(0, QUALITY_GATE), xy(0.0094, QUALITY_GATE)], fill="#788693", width=2)
    draw.line([xy(r["cost_per_resolved"], r["resolution_rate"]) for r in frontier], fill=green, width=3)
    for result in results[3:]:
        threshold = result["threshold"]
        label = "0.0-0.3" if threshold == 0.3 else f"{threshold:.1f}"
        offset = (7, 11) if threshold in (0.3, 1.0) else (8, -24)
        point(draw, xy, result["cost_per_resolved"], result["resolution_rate"], blue, label=label, offset=offset)
    point(draw, xy, baseline["cost_per_resolved"], baseline["resolution_rate"], green, radius=9, label="Sonnet", offset=(-43, -34))
    point(draw, xy, chosen["cost_per_resolved"], chosen["resolution_rate"], orange, radius=9,
          label="Selected", offset=(13, 9))
    legend(draw, [(150, blue, "Cascade thresholds"), (415, green, "Pareto frontier incl. Sonnet"),
                  (750, orange, "Selected cascade"), (985, "#788693", "90% gate")])
    canvas.save(ROOT / "pareto.png")

    canvas, draw, xy = chart(
        "Prompt caching break-even · Sonnet", "Cache hit rate", "USD per request",
        (0, 1), (0, 0.04), [(i / 10, f"{i * 10}%") for i in range(11)],
        [(i / 1000, f"${i / 1000:.3f}") for i in range(0, 41, 5)],
    )
    base = caching.expected_request_cost(SONNET, 8000, 200, 500)
    draw.line([xy(0, base), xy(1, base)], fill="#788693", width=2)
    for ttl, color in (("5m", green), ("1h", orange)):
        costs = [caching.expected_request_cost(SONNET, 8000, 200, 500, rate, ttl) for rate in (0, 1)]
        draw.line([xy(0, costs[0]), xy(1, costs[1])], fill=color, width=4)
        crossing = caching.break_even_hit_rate(SONNET, ttl)
        point(draw, xy, crossing, base, color, label=f"{crossing:.2%}")
    legend(draw, [(150, green, "5-minute TTL"), (380, orange, "1-hour TTL"), (640, "#788693", "No cache")])
    canvas.save(ROOT / "cache_break_even.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plots", action="store_true", help="Generate both charts (requires Pillow).")
    args = parser.parse_args()

    cost_ledger()
    write("showback.md", run_script(ROOT / "ex02_attribution" / "attribution.py"))
    gate_report()

    lines = ["# Phân tích bổ sung · Day 27", "", "Các kết quả bên dưới dùng giá trong bài lab và dữ liệu offline.", ""]
    results, baseline = routing_analysis(lines)
    cascade.write_csv(results, ROOT / "pareto.csv")
    caching_analysis(lines)
    semantic_analysis(lines)
    sampling_analysis(lines)
    lines.extend(["", "## Demo offline ở thư mục gốc"])
    lines.extend(["", "Demo cascade báo phần trăm tiết kiệm theo tổng chi phí. "
                  "Câu trả lời bài 3 dùng chi phí trên mỗi ticket được giải quyết."])
    for demo in ("finops_trace_tagging.py", "model_cascade_pareto.py"):
        transcript = run_script(ROOT.parent / demo)
        lines.extend(["", f"<details><summary>{demo} · exit 0</summary>", "",
                      "```text", transcript, "```", "", "</details>"])
    write("analysis_results.md", "\n".join(lines))

    if args.plots:
        plots(results, baseline)


if __name__ == "__main__":
    main()
