"""Block 3.3 — 5-bucket MECE failure breakdown of the dev-baseline run.

Every FAILED trial (final attempt status 'fail' or 'error') gets exactly ONE bucket: the first rule that fires.

  5a Harness / Infra Error        status == 'error' OR termination_reason in {'infra_error', 'max_turns'}
  4 Simulator / Ambiguity Breakdown   audit.sim_drift_evidence(...) fires OR audit.has_uncertainty(...)
  2 Tool Schema / Arg Error       a WRITE tool call returned "Error: ..." and no LATER call to the same tool name
                                  succeeded (the agent never recovered)
  1 Policy / Reasoning Violation  replaying the successful write calls in order on a fresh env, at least one
                                  violates policy_rules.check_action (evaluated on the DB *before* that call)
  5b Harness / Infra Error        some TOOL message contains "[truncated by harness]" AND the trajectory has no
                                  successful write call (the agent never saw the data it needed)
  3 Context / State Tracking Loss  the agent performed FEWER successful write calls than the golden answer has,
                                  or wrote to an order that no golden action touches
  Other                           none of the above (should stay < 15 %)

Evaluation order: 5a -> 4 -> 2 -> 1 -> 5b -> 3 -> Other (MECE by construction).
"""
from __future__ import annotations

from collections import Counter

from benchmarks.tau2_bench_lite import RetailEnv, WRITE_TOOLS, load_fresh_db

from . import audit
from .common import FAILURE_BUCKETS, OTHER_BUCKET, tool_calls_with_results
from .ofat import final_attempts
from .policy_rules import check_action

TRUNC = "[truncated by harness]"


def classify_failure(rec: dict, task: dict, rules: dict, fresh_db: dict | None = None) -> tuple[str, str]:
    """Return (bucket, evidence) for ONE failed final attempt."""
    fresh_db = fresh_db or load_fresh_db()
    calls = tool_calls_with_results(rec)
    good_writes = audit.successful_write_calls(rec)

    # Rule 5a: Harness / Infra Error
    if rec.get("status") == "error" or rec.get("termination_reason") in {"infra_error", "max_turns"}:
        return (
            "Harness / Infra Error",
            f"status={rec.get('status')}, termination_reason={rec.get('termination_reason')}",
        )

    # Rule 4: Simulator / Ambiguity Breakdown
    sd_ev = audit.sim_drift_evidence(rec, task, fresh_db, rules)
    if sd_ev is not None:
        return "Simulator / Ambiguity Breakdown", sd_ev
    if audit.has_uncertainty(rec, rules):
        return "Simulator / Ambiguity Breakdown", "user message contains uncertainty marker"

    # Rule 2: Tool Schema / Arg Error (unrecovered write error)
    logged_ids = {m["tool_call_id"] for m in rec.get("messages", []) if m.get("role") == "tool"}
    for idx, (tc, res) in enumerate(calls):
        name = tc.get("name")
        if name in WRITE_TOOLS and res.startswith("Error:"):
            recovered = any(
                tc2.get("name") == name and tc2.get("id") in logged_ids and not res2.startswith("Error")
                for tc2, res2 in calls[idx + 1:]
            )
            if not recovered:
                return "Tool Schema / Arg Error", f"unrecovered {name} error: {res}"

    # Rule 1: Policy / Reasoning Violation
    env = RetailEnv()
    for tc in good_writes:
        violated = check_action(env.db, tc["name"], tc["arguments"])
        if violated:
            return "Policy / Reasoning Violation", f"{tc['name']} violated {', '.join(violated)}"
        env.call(tc["name"], tc["arguments"])

    # Rule 5b: Harness truncation without any successful write call
    if not good_writes and any(
        TRUNC in m.get("content", "") for m in rec.get("messages", []) if m.get("role") == "tool"
    ):
        return "Harness / Infra Error", "tool output truncated by harness with 0 successful write calls"

    # Rule 3: Context / State Tracking Loss
    golden_writes = [a for a in task.get("golden_actions", []) if a.get("name") in WRITE_TOOLS]
    golden_orders = {a["arguments"].get("order_id") for a in golden_writes}
    if len(good_writes) < len(golden_writes):
        return (
            "Context / State Tracking Loss",
            f"performed {len(good_writes)} successful write(s) vs {len(golden_writes)} golden write(s)",
        )
    for tc in good_writes:
        oid = tc.get("arguments", {}).get("order_id")
        if oid not in golden_orders:
            return (
                "Context / State Tracking Loss",
                f"wrote to order {oid} not touched by golden actions ({sorted(golden_orders)})",
            )

    return OTHER_BUCKET, "other end-state mismatch"


def failure_breakdown(records: list[dict], tasks: dict, rules: dict) -> list[dict]:
    """One row per failed trial, sorted by (task_id, trial): task_id, trial, attempt, status, bucket, evidence."""
    fresh = load_fresh_db()
    rows = []
    for (tid, trial), r in sorted(final_attempts(records).items()):
        if r["status"] == "pass":
            continue
        bucket, ev = classify_failure(r, tasks[tid], rules, fresh)
        rows.append({"task_id": tid, "trial": trial, "attempt": r["attempt"], "status": r["status"],
                     "bucket": bucket, "evidence": ev})
    return rows


def prioritise(rows: list[dict], leverage: dict[str, float]) -> list[dict]:
    """Frequency x Fix-Leverage matrix. One row per bucket in FAILURE_BUCKETS + [OTHER_BUCKET] with keys
    bucket, count, share (= count / total failures, round 4), leverage, priority_score (= share * leverage,
    round 4), rank (1 = highest score; ties broken by higher count, then bucket name). Sorted by rank."""
    counts = Counter(r["bucket"] for r in rows)
    total = len(rows)
    items: list[dict] = []
    for bucket in FAILURE_BUCKETS + [OTHER_BUCKET]:
        cnt = counts[bucket]
        share = round(cnt / total, 4) if total > 0 else 0.0
        lev = float(leverage[bucket])
        score = round(share * lev, 4)
        items.append({
            "bucket": bucket,
            "count": cnt,
            "share": share,
            "leverage": lev,
            "priority_score": score,
        })
    items.sort(key=lambda d: (-d["priority_score"], -d["count"], d["bucket"]))
    for rank, item in enumerate(items, start=1):
        item["rank"] = rank
    return items
