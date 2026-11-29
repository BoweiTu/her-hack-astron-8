#!/usr/bin/env python3
"""对照运行前冻结的验收标准，逐条判定最新一次运行是否命中预测。

用法：python check_acceptance.py
输入：acceptance_criteria.json（冻结的预测） + evidence_outputs/evidence_run_report.json（本次运行）
输出：控制台逐条 PASS/FAIL 表 + evidence_outputs/acceptance_report.json
"""

import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
CRITERIA = BASE / "acceptance_criteria.json"
RUN = BASE / "evidence_outputs" / "evidence_run_report.json"
OUT = BASE / "evidence_outputs" / "acceptance_report.json"


def get(obj, *keys):
    for k in keys:
        if isinstance(obj, list):
            obj = obj[k]
        elif isinstance(obj, dict):
            obj = obj.get(k)
        else:
            return None
        if obj is None:
            return None
    return obj


def main():
    criteria = json.loads(CRITERIA.read_text(encoding="utf-8"))
    run = json.loads(RUN.read_text(encoding="utf-8"))
    results = run["results"]

    rows = []
    ok_n = 0

    for p in criteria["predictions"]:
        kind = p["kind"]
        actual = None
        passed = False

        if kind == "checklist_item":
            items = get(results, p["sample"], "checklist_audit", "items") or []
            hit = next((x for x in items if x.get("source_line") == p["source_line"]), None)
            if hit:
                actual = "%s / %s" % (hit.get("status"), "；".join(hit.get("issues", [])) or "-")
                passed = (
                    hit.get("status") == p["expect_status"]
                    and any(p["expect_issue_contains"] in i for i in hit.get("issues", []))
                )
            else:
                actual = "未找到该行条目"

        elif kind == "indicator_answer":
            items = get(results, "sample_02_protection_case", "indicator_audit", "items") or []
            hit = next((x for x in items if x.get("id") == p["id_"]), None)
            actual = hit.get("answer") if hit else "未找到"
            passed = actual == p["expect_answer"]

        elif kind == "indicator_answer_in":
            items = get(results, "sample_02_protection_case", "indicator_audit", "items") or []
            hit = next((x for x in items if x.get("id") == p["id_"]), None)
            actual = hit.get("answer") if hit else "未找到"
            passed = actual in p["expect_answers"]

        elif kind == "indicator_failed_count":
            actual = get(results, "sample_02_protection_case", "indicator_audit", "failed")
            passed = actual == p["expect_value"]

        elif kind == "evidence_score":
            actual = get(results, "sample_02_protection_case", "indicator_audit", "evidence_score")
            passed = actual == p["expect_value"]

        elif kind == "checklist_pass_range":
            ca = get(results, p["sample"], "checklist_audit") or {}
            n = ca.get("passed_items")
            actual = "%s/%s" % (n, ca.get("total_items"))
            passed = n is not None and p["expect_min"] <= n <= p["expect_max"]

        elif kind == "total_elapsed_under":
            tot = sum(float(get(results, k, "total_elapsed_sec") or 0) for k in results)
            actual = "%.2f s" % tot
            passed = tot < p["expect_max"]

        if passed:
            ok_n += 1
        rows.append({
            "id": p["id"],
            "desc": p["desc"],
            "expected": p.get("expect_answer") or p.get("expect_status")
                        or p.get("expect_value") or p.get("expect_answers")
                        or ("%s–%s" % (p.get("expect_min"), p.get("expect_max")) if p.get("expect_min") is not None else "< %s" % p.get("expect_max")),
            "actual": actual,
            "verdict": "PASS" if passed else "FAIL",
        })

    print("=" * 78)
    print("  运行前冻结的验收标准 vs 本次实际运行")
    print("  冻结时间 : %s" % criteria.get("frozen_at", "(未记录)"))
    print("  本次运行 : %s" % run.get("timestamp_local"))
    print("=" * 78)
    for r in rows:
        mark = "PASS" if r["verdict"] == "PASS" else "FAIL"
        print("[%s] %-3s %s" % (mark, r["id"], r["desc"][:62]))
        print("         预测=%s   实际=%s" % (r["expected"], r["actual"]))
    print("-" * 78)
    print("命中 %d / %d" % (ok_n, len(rows)))
    print("=" * 78)

    OUT.write_text(json.dumps({
        "checked_against_run": run.get("timestamp_local"),
        "frozen_at": criteria.get("frozen_at"),
        "total": len(rows),
        "passed": ok_n,
        "rows": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("明细已写入: %s" % OUT)


if __name__ == "__main__":
    main()
