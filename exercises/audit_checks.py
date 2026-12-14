"""Supplemental contract checks. Run explicitly with pytest exercises/audit_checks.py."""

from decimal import Decimal
from math import inf, isclose
from pathlib import Path

import pytest

from ex01_unit_economics import cost_calculator as ledger
from ex02_attribution import attribution
from ex03_cascade_pareto import cascade
from ex04_prompt_caching import caching
from ex05_semantic_cache_trap import trap
from ex06_log_sampling import sampler
from ex07_cut_gate import gate


def test_cost_combines_tiers_cache_reasoning_and_batch():
    usage = ledger.Usage(uncached_input=10_001, cache_write=10_000, cache_read=80_000,
                         output=2_000, reasoning=3_000)
    expected = (10_001 * 0.50 + 10_000 * 1.00 + 80_000 * 0.05 + 5_000 * 2.50) / 2_000_000
    assert ledger.request_cost(cascade.SMALL, usage, ttl="1h", batch=True) == pytest.approx(expected)
    assert ledger.request_cost(cascade.SMALL, ledger.Usage()) == 0.0
    assert ledger.cost_per_resolved_ticket([]) == inf


def test_attribution_reconciles_all_environments():
    logs = attribution.load_spend_logs()
    rows = [attribution.to_focus_row(log) for log in logs]
    for by in ("tenant", "feature"):
        for only_prod in (True, False):
            expected = sum(
                Decimal(str(log["spend"])) for log in logs
                if not only_prod or "env:prod" in log["request_tags"]
            )
            report = attribution.showback_markdown(rows, by=by, only_prod=only_prod)
            shares = [Decimal(line.split("$")[1].split()[0]) for line in report.splitlines()[2:-1]]
            # Each group is displayed to four decimals, so allow the total rounding error.
            assert abs(sum(shares) - expected) <= len(shares) * Decimal("0.00005")
    assert attribution.untagged_share([]) == 0.0


def test_cascade_boundary_and_empty_input():
    ticket = cascade.Ticket(0, 1000, 100, 0.6, True, False)
    at_threshold = cascade.evaluate_cascade([ticket], 0.6, 1.5)
    above_threshold = cascade.evaluate_cascade([ticket], 0.6001, 1.5)
    assert at_threshold["escalation_rate"] == 0
    assert at_threshold["cost_per_resolved"] == pytest.approx(0.00015)
    assert above_threshold["total_cost"] == pytest.approx(1.50315)
    assert above_threshold["cost_per_resolved"] == inf
    assert cascade.evaluate_cascade([], 0.6)["resolution_rate"] == 0
    assert cascade.large_only([])["cost_per_resolved"] == inf
    sample = cascade.generate_eval_dataset()
    assert cascade.evaluate_cascade(sample, 0.6) == cascade.evaluate_cascade(sample[::-1], 0.6)


def test_cascade_pareto_duplicates_and_quality_tie_break():
    high = {"cost_per_resolved": 1, "resolution_rate": 0.95}
    duplicate = dict(high, threshold=0.7)
    low = {"cost_per_resolved": 1, "resolution_rate": 0.90}
    expensive = {"cost_per_resolved": 2, "resolution_rate": 0.95}
    points = [low, high, duplicate, expensive]
    assert cascade.pareto_frontier(points) == [high, duplicate]
    assert cascade.choose_threshold(points, 0.95) is high
    assert cascade.choose_threshold(points, 1.0) is None


def test_cache_break_even_and_forecast_independent_arithmetic():
    for ttl, premium in (("5m", 1.25), ("1h", 2.0)):
        h = caching.break_even_hit_rate(cascade.LARGE, ttl)
        assert isclose((1 - h) * premium + 0.05 * h, 1.0)
    cached = (8_000 * (0.8 * 0.05 + 0.2 * 1.25) * 2 + 200 * 2 + 500 * 10) / 1_000_000
    assert caching.monthly_cost(cached, 100_000) == pytest.approx(30_120)
    assert caching.simulate_hits(iter(())) == (0, 0)


def test_semantic_cache_empty_embedding_and_hyphenated_identifiers():
    assert trap.cosine(trap.embed(""), trap.embed("test")) == 0.0
    assert trap.extract_entities("Mã #ab-c12 và SALE50.") == {"AB-C12", "SALE50"}
    scored = [{"cached": "#01", "incoming": "#02", "same_answer": False, "similarity": 0.85}]
    assert trap.evaluate_threshold(scored, 0.85)["false_hits"] == 1
    assert trap.evaluate_threshold(scored, 0.85, trap.entity_guard)["hits"] == 0
    assert trap.evaluate_threshold([], 0.85)["hit_rate"] == 0.0


def test_sampling_keeps_entire_critical_trace_and_preserves_order():
    logs = [{"level": level} for level in ("INFO", "DEBUG", "WARN", "ERROR")]
    critical = {"trace_id": "critical", "latency_s": 10.0, "cost_usd": 1.0, "logs": logs}
    normal = dict(critical, logs=logs[:2])
    assert sampler.must_keep_trace(critical)
    assert not sampler.must_keep_trace(normal)
    assert sampler.apply_policy([critical]) == [("critical", log["level"]) for log in logs]
    assert sampler.summarize([])["reduction"] == inf


def test_gate_exactly_on_quality_latency_and_ttft_limits():
    slo = {"min_eval_score": 0.90, "max_eval_drop": 0.02,
           "p95_latency_ms": 4000, "p95_ttft_ms": 800}
    baseline = {"eval_score": 0.92, "cost_per_resolved": 1.0}
    candidate = {"eval_score": 0.90, "latency_ms": [4000], "ttft_ms": [800], "cost_per_resolved": 0.99}
    assert gate.validate_cut(baseline, candidate, slo) == (True, [])
    assert gate.percentile([10, 20], 5e-324) == 10
    for field, invalid in (("cost_per_resolved", float("nan")), ("latency_ms", [float("nan")]),
                           ("ttft_ms", [inf]), ("eval_score", inf)):
        with pytest.raises(ValueError):
            gate.validate_cut(baseline, dict(candidate, **{field: invalid}), slo)
    current = dict(candidate, eval_score=0.8999, latency_ms=[4001], ttft_ms=[801], cost_per_resolved=1.0)
    assert gate.validate_cut(baseline, current, slo) == (
        False, ["eval_below_min", "eval_regression", "latency_p95", "ttft_p95", "no_savings"]
    )


def test_fixture_gate_percentiles_match_rank_counts():
    directory = Path(gate.__file__).parent / "data"
    for path in directory.glob("*.json"):
        if path.stem == "slo":
            continue
        source = gate.load_json(path)
        for values in (source["latency_ms"], source["ttft_ms"]):
            rank = (95 * len(values) + 99) // 100
            p95 = gate.percentile(values, 95)
            assert sum(value < p95 for value in values) < rank
            assert sum(value <= p95 for value in values) >= rank
