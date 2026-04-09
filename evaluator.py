"""
evaluator.py
Item-level evaluation logic.
"""


def normalize(s: str) -> str:
    return str(s).lower().strip()


def item_matches(expected: dict, actual_items: list):
    """
    expected item에 대해 actual_items에서 best match를 찾아
    (matched, qty_ok, unit_ok, cat_ok) 반환.
    name: 부분 포함(contains) 매칭
    """
    exp_name = normalize(expected["name"])
    candidates = [
        it for it in actual_items
        if exp_name in normalize(it.get("name", ""))
        or normalize(it.get("name", "")) in exp_name
    ]
    if not candidates:
        return False, False, False, False

    best = candidates[0]
    qty_ok  = (expected["quantity"] is None) or (best.get("quantity") == expected["quantity"])
    unit_ok = (expected["unit"]     is None) or (normalize(best.get("unit", "")) == normalize(expected["unit"]))
    cat_ok  = (expected["category"] is None) or (normalize(best.get("category", "")) == normalize(expected["category"]))
    return True, qty_ok, unit_ok, cat_ok


def evaluate_items(expected_items, actual_items: list):
    """
    expected_items 목록 전체를 평가.
    반환: (per_item_results, stats_dict)
      - expected_items=None  → (None, None)  검증 생략
      - expected_items=[]    → empty check
    """
    if expected_items is None:
        return None, None

    if not expected_items:
        ok = len(actual_items) == 0
        return [], {
            "items_expected": 0, "items_found": 0,
            "name_ok": float(ok), "qty_ok": float(ok),
            "unit_ok": float(ok), "cat_ok": float(ok),
            "all_ok":  float(ok),
        }

    results = []
    for exp in expected_items:
        matched, qty_ok, unit_ok, cat_ok = item_matches(exp, actual_items)
        results.append({
            "expected": exp,
            "matched":  matched,
            "qty_ok":   qty_ok,
            "unit_ok":  unit_ok,
            "cat_ok":   cat_ok,
            "all_ok":   matched and qty_ok and unit_ok and cat_ok,
        })

    n = len(results)
    stats = {
        "items_expected": n,
        "items_found":    sum(1 for r in results if r["matched"]),
        "name_ok":        sum(1 for r in results if r["matched"]) / n,
        "qty_ok":         sum(1 for r in results if r["qty_ok"])  / n,
        "unit_ok":        sum(1 for r in results if r["unit_ok"]) / n,
        "cat_ok":         sum(1 for r in results if r["cat_ok"])  / n,
        "all_ok":         sum(1 for r in results if r["all_ok"])  / n,
    }
    return results, stats


def aggregate_item_stats(all_results: list) -> dict | None:
    """모든 결과에서 item_stats를 집계해 전체 통계 반환."""
    evaluated = [
        r for r in all_results
        if r.get("item_stats") and r["item_stats"]["items_expected"] > 0
    ]
    if not evaluated:
        return None

    total = sum(r["item_stats"]["items_expected"] for r in evaluated)
    def wsum(key):
        return sum(r["item_stats"][key] * r["item_stats"]["items_expected"] for r in evaluated)

    return {
        "total_items": total,
        "name_ok":  wsum("name_ok"),
        "qty_ok":   wsum("qty_ok"),
        "unit_ok":  wsum("unit_ok"),
        "cat_ok":   wsum("cat_ok"),
        "all_ok":   wsum("all_ok"),
    }
