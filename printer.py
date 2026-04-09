"""
printer.py
ASCII 표 출력 전담 모듈.
"""
import json

WIDTH = 100  # 기본 표 너비


# ── 기본 헬퍼 ──────────────────────────────────────────────────────────────────

def hline(left="+", right="+", fill="-", width=WIDTH):
    return left + fill * (width - 2) + right


def wrap(text: str, max_w: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_w:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def row(content: str, prefix="| ", width=WIDTH) -> str:
    inner_w = width - len(prefix) - 1
    return "\n".join(
        f"{prefix}{ln:<{inner_w}}|"
        for ln in wrap(content, inner_w)
    )


def pct(v: float) -> str:
    return f"{v * 100:.0f}%"


# ── 개별 케이스 출력 ────────────────────────────────────────────────────────────

def print_entry(i, sample, result, elapsed, status, cmd_match, item_results, item_stats):
    text         = sample["text"]
    expected_cmd = sample["cmd"]
    flag  = "OK"  if status == "ok" else "ERR"
    cflag = "v"   if cmd_match      else "X"

    print(hline())
    if status == "ok":
        actual_cmd = result.get("cmd", "?")
        header = (f"[{i:02d}] [{flag}] [cmd:{cflag}]  "
                  f"expect:{expected_cmd:<10} got:{actual_cmd:<10} ({elapsed:.1f}s)")
    else:
        header = f"[{i:02d}] [{flag}]  expect:{expected_cmd:<10} ({elapsed:.1f}s)  {status}"
    print(row(header))
    print(hline("|", "|"))
    print(row("INPUT : " + text))

    if status == "ok":
        json_str = json.dumps(result, ensure_ascii=False)
        print(row("OUTPUT: " + json_str))

        if item_results is not None and len(item_results) > 0:
            print(hline("|", "|"))
            for ir in item_results:
                exp = ir["expected"]
                indicators = (
                    f"name:{'v' if ir['matched'] else 'X'}  "
                    f"qty:{exp['quantity']}{'v' if ir['qty_ok'] else 'X'}  "
                    f"unit:{exp['unit'] or '-'}{'v' if ir['unit_ok'] else 'X'}  "
                    f"cat:{exp['category'] or '-'}{'v' if ir['cat_ok'] else 'X'}"
                )
                print(row(f"  ITEM [{exp['name']:22s}]  {indicators}"))
        elif item_stats is not None and item_stats["items_expected"] == 0:
            print(hline("|", "|"))
            actual_count = len(result.get("items", []))
            empty_ok = item_stats["all_ok"] == 1.0
            print(row(f"  ITEMS: expected empty, got {actual_count} item(s)  [{'v' if empty_ok else 'X'}]"))
    else:
        print(row("OUTPUT: (error)"))


# ── 단일 모델 요약 표 ──────────────────────────────────────────────────────────

def print_model_summary(model_name, all_results, times, cmd_errors, agg):
    W = WIDTH
    # 컬럼 너비
    c = [4, 10, 10, 5, 42, 12]

    def sep(l="+", m="+", r="+"):
        return l + m.join("-" * w for w in c) + r

    def th(*cols):
        return "|" + "|".join(f" {str(v):<{c[i]-1}}" for i, v in enumerate(cols)) + "|"

    def td(*cols):
        return "|" + "|".join(f" {str(v):<{c[i]-1}}" for i, v in enumerate(cols)) + "|"

    print("\n" + "=" * W)
    print(f" SUMMARY  [{model_name}]".center(W))
    print("=" * W)
    print(sep())
    print(th("#", "expect", "got", "cmd", "items", "time"))
    print(sep())

    for r_ in all_results:
        idx  = r_["index"]
        exp  = r_["expected_cmd"]
        got  = r_["actual_cmd"] or "ERR"
        cmd  = "v" if r_["cmd_correct"] else "X"
        el   = f"{r_['elapsed']}s"

        istats = r_.get("item_stats")
        if istats is None:
            items_col = "(skip)"
        elif istats["items_expected"] == 0:
            items_col = "empty:" + ("v" if istats["all_ok"] == 1.0 else "X")
        else:
            items_col = (
                f"name:{pct(istats['name_ok'])} "
                f"qty:{pct(istats['qty_ok'])} "
                f"unit:{pct(istats['unit_ok'])} "
                f"cat:{pct(istats['cat_ok'])}"
            )
            max_w = c[4] - 1
            if len(items_col) > max_w:
                items_col = items_col[:max_w - 2] + ".."

        print(td(idx, exp, got, cmd, items_col, el))

    print(sep())

    total   = len(all_results)
    ok_cnt  = sum(1 for r_ in all_results if r_["status"] == "ok")
    cmd_acc = round((ok_cnt - len(cmd_errors)) / ok_cnt * 100, 1) if ok_cnt else 0
    avg_t   = round(sum(times) / len(times), 1) if times else 0

    print(f"| total:{total:<5} ok:{ok_cnt:<5} fail:{total-ok_cnt:<5} "
          f"cmd_acc:{cmd_acc}%  avg:{avg_t}s  "
          f"min:{min(times):.1f}s  max:{max(times):.1f}s"
          + " " * max(0, W - 74) + "|")
    print(sep())

    # item-level accuracy
    if agg:
        n = agg["total_items"]
        print(f"| ITEM ACC  "
              f"name:{agg['name_ok']:.0f}/{n}({pct(agg['name_ok']/n)})  "
              f"qty:{agg['qty_ok']:.0f}/{n}({pct(agg['qty_ok']/n)})  "
              f"unit:{agg['unit_ok']:.0f}/{n}({pct(agg['unit_ok']/n)})  "
              f"cat:{agg['cat_ok']:.0f}/{n}({pct(agg['cat_ok']/n)})  "
              f"all:{agg['all_ok']:.0f}/{n}({pct(agg['all_ok']/n)})"
              + " " * max(0, W - 96) + "|")
        print(sep())

    if cmd_errors:
        print(f"\n  [CMD mismatch {len(cmd_errors)} case(s)]")
        for idx, exp, got, txt in cmd_errors:
            short = txt[:70] + "..." if len(txt) > 70 else txt
            print(f"  [{idx:02d}] expect={exp:<10} got={got:<10} <- \"{short}\"")
    else:
        print("\n  [CMD: all correct]")

    item_fails = [
        (r_["index"], r_["input"][:50], ir)
        for r_ in all_results if r_.get("item_results")
        for ir in r_["item_results"] if not ir["all_ok"]
    ]
    if item_fails:
        print(f"  [ITEM mismatch {len(item_fails)} field(s)]")
        for idx, txt, ir in item_fails:
            exp = ir["expected"]
            flags = []
            if not ir["matched"]:
                flags.append("NOT FOUND")
            else:
                if not ir["qty_ok"]:  flags.append(f"qty(want {exp['quantity']})")
                if not ir["unit_ok"]: flags.append(f"unit(want {exp['unit']})")
                if not ir["cat_ok"]:  flags.append(f"cat(want {exp['category']})")
            print(f"  [{idx:02d}] '{exp['name']}' -> {', '.join(flags)}  (\"{txt}...\")")
    else:
        print("  [ITEM: all correct]")


# ── 멀티 모델 벤치마크 비교 표 ────────────────────────────────────────────────

def _rank_marker(val, all_vals, lower_is_better=False):
    """1위면 '★', 꼴찌면 '▼', 나머지 ''"""
    if len(all_vals) < 2:
        return ""
    best  = min(all_vals) if lower_is_better else max(all_vals)
    worst = max(all_vals) if lower_is_better else min(all_vals)
    if val == best:
        return "★"
    if val == worst:
        return "▼"
    return ""


def print_comparison_table(model_summaries: list[dict]):
    """
    model_summaries: [
      { "model": str, "cmd_acc": float, "avg": float,
        "parse_err": int,
        "name_ok": float, "qty_ok": float, "unit_ok": float,
        "cat_ok": float, "all_ok": float, "total_items": int }
    ]
    """
    if not model_summaries:
        print("  (no results to compare)")
        return

    W = WIDTH

    # ── 섹션 1: CMD 분류 + 파싱 에러 ─────────────────────────────────────────
    print("\n" + "=" * W)
    print(" BENCHMARK RESULTS".center(W))
    print("=" * W)

    # 컬럼: model | cmd_acc | parse_err | avg | min | max
    c1 = [24, 10, 11, 9, 9, 9]
    c1[-1] += W - (sum(c1) + len(c1) + 1)

    def sep1():
        return "+" + "+".join("-" * w for w in c1) + "+"

    def row1(*cols):
        return "|" + "|".join(f" {str(v):<{c1[i]-1}}" for i, v in enumerate(cols)) + "|"

    cmd_vals   = [ms["cmd_acc"]   for ms in model_summaries]
    avg_vals   = [ms["avg"]       for ms in model_summaries]
    err_vals   = [ms.get("parse_err", 0) for ms in model_summaries]

    print(sep1())
    print(row1("model", "cmd_acc", "parse_err", "avg(s)", "min(s)", "max(s)"))
    print(sep1())
    for ms in model_summaries:
        cm = _rank_marker(ms["cmd_acc"],          cmd_vals)
        am = _rank_marker(ms["avg"],              avg_vals, lower_is_better=True)
        em = _rank_marker(ms.get("parse_err", 0), err_vals, lower_is_better=True)
        print(row1(
            ms["model"][:c1[0]-1],
            f"{ms['cmd_acc']}%{cm}",
            f"{ms.get('parse_err',0)}건{em}",
            f"{ms['avg']:.2f}s{am}",
            f"{ms.get('min_t', 0):.2f}s",
            f"{ms.get('max_t', 0):.2f}s",
        ))
    print(sep1())
    print(f"  ★ = best   ▼ = worst")

    # ── 섹션 2: 아이템 파싱 정확도 ───────────────────────────────────────────
    print("\n" + "-" * W)
    print(" ITEM-LEVEL ACCURACY".center(W))
    print("-" * W)

    # 컬럼: model | total | name | qty | unit | cat | all
    c2 = [24, 8, 10, 10, 10, 10, 10]
    c2[-1] += W - (sum(c2) + len(c2) + 1)

    def sep2():
        return "+" + "+".join("-" * w for w in c2) + "+"

    def row2(*cols):
        return "|" + "|".join(f" {str(v):<{c2[i]-1}}" for i, v in enumerate(cols)) + "|"

    def ipct(ms, key):
        n = ms.get("total_items", 0)
        if n == 0:
            return "N/A"
        return pct(ms[key] / n)

    name_vals = [ms.get("name_ok", 0) / max(ms.get("total_items", 1), 1) for ms in model_summaries]
    qty_vals  = [ms.get("qty_ok",  0) / max(ms.get("total_items", 1), 1) for ms in model_summaries]
    unit_vals = [ms.get("unit_ok", 0) / max(ms.get("total_items", 1), 1) for ms in model_summaries]
    cat_vals  = [ms.get("cat_ok",  0) / max(ms.get("total_items", 1), 1) for ms in model_summaries]
    all_vals  = [ms.get("all_ok",  0) / max(ms.get("total_items", 1), 1) for ms in model_summaries]

    print(sep2())
    print(row2("model", "items", "name", "qty", "unit", "cat", "ALL"))
    print(sep2())
    for i, ms in enumerate(model_summaries):
        n = ms.get("total_items", 0)
        nv, qv, uv, kv, av = name_vals[i], qty_vals[i], unit_vals[i], cat_vals[i], all_vals[i]
        print(row2(
            ms["model"][:c2[0]-1],
            str(n),
            f"{ipct(ms,'name_ok')}{_rank_marker(nv, name_vals)}",
            f"{ipct(ms,'qty_ok')}{_rank_marker(qv, qty_vals)}",
            f"{ipct(ms,'unit_ok')}{_rank_marker(uv, unit_vals)}",
            f"{ipct(ms,'cat_ok')}{_rank_marker(kv, cat_vals)}",
            f"{ipct(ms,'all_ok')}{_rank_marker(av, all_vals)}",
        ))
    print(sep2())

    # ── 섹션 3: 종합 점수 랭킹 ───────────────────────────────────────────────
    print("\n" + "-" * W)
    print(" OVERALL RANKING".center(W))
    print("-" * W)

    def score(ms):
        """
        종합 점수 (100점 만점)
          cmd_acc   40점
          all_ok    30점  (item 전체 일치)
          qty_ok    15점  (수량 — 실무 핵심)
          unit_ok    8점
          cat_ok     7점
          parse_err  -5점/건
        """
        n = max(ms.get("total_items", 1), 1)
        s  = ms["cmd_acc"]                         * 0.40
        s += (ms.get("all_ok",  0) / n * 100)      * 0.30
        s += (ms.get("qty_ok",  0) / n * 100)      * 0.15
        s += (ms.get("unit_ok", 0) / n * 100)      * 0.08
        s += (ms.get("cat_ok",  0) / n * 100)      * 0.07
        s -= ms.get("parse_err", 0)                * 5.0
        return round(max(s, 0), 1)

    ranked = sorted(model_summaries, key=score, reverse=True)

    c3 = [4, 24, 10, 10, 9, 9, 9, 9]
    c3[-1] += W - (sum(c3) + len(c3) + 1)

    def sep3():
        return "+" + "+".join("-" * w for w in c3) + "+"

    def row3(*cols):
        return "|" + "|".join(f" {str(v):<{c3[i]-1}}" for i, v in enumerate(cols)) + "|"

    print(sep3())
    print(row3("rank", "model", "score/100", "cmd(40)", "all(30)", "qty(15)", "unit(8)", "cat(7)"))
    print(sep3())

    medals = ["🥇", "🥈", "🥉"]
    for rank, ms in enumerate(ranked, 1):
        n   = max(ms.get("total_items", 1), 1)
        sc  = score(ms)
        medal = medals[rank-1] if rank <= 3 else f"  {rank}."

        cmd_contrib  = round(ms["cmd_acc"]                        * 0.40, 1)
        all_contrib  = round(ms.get("all_ok",  0) / n * 100      * 0.30, 1)
        qty_contrib  = round(ms.get("qty_ok",  0) / n * 100      * 0.15, 1)
        unit_contrib = round(ms.get("unit_ok", 0) / n * 100      * 0.08, 1)
        cat_contrib  = round(ms.get("cat_ok",  0) / n * 100      * 0.07, 1)

        print(row3(
            medal,
            ms["model"][:c3[1]-1],
            f"{sc}pt",
            f"{cmd_contrib}pt",
            f"{all_contrib}pt",
            f"{qty_contrib}pt",
            f"{unit_contrib}pt",
            f"{cat_contrib}pt",
        ))

    print(sep3())
    print(f"  score = cmd×0.4 + all_item×0.3 + qty×0.15 + unit×0.08 + cat×0.07  (-5pt/parse_err)")

    # ── 섹션 4: 항목별 1위/최하위 ────────────────────────────────────────────
    print()
    metrics_info = [
        ("CMD 정확도",   "cmd_acc",   False, lambda ms: f"{ms['cmd_acc']}%"),
        ("응답속도",      "avg",       True,  lambda ms: f"{ms['avg']:.2f}s"),
        ("파싱에러",      "parse_err", True,  lambda ms: f"{ms.get('parse_err',0)}건"),
        ("품목명 인식",   "name_ok",   False, lambda ms: ipct(ms, "name_ok")),
        ("수량 정확도",   "qty_ok",    False, lambda ms: ipct(ms, "qty_ok")),
        ("단위 정확도",   "unit_ok",   False, lambda ms: ipct(ms, "unit_ok")),
        ("카테고리",      "cat_ok",    False, lambda ms: ipct(ms, "cat_ok")),
        ("종합(item)",    "all_ok",    False, lambda ms: ipct(ms, "all_ok")),
    ]
    print(f"  {'항목':<14}  {'1위(★)':<28}  {'최하위(▼)'}")
    print(f"  {'-'*14}  {'-'*28}  {'-'*28}")
    for label, key, low, fmt in metrics_info:
        vals = [ms[key] if key in ms else ms.get(key, 0) for ms in model_summaries]
        best_ms  = min(model_summaries, key=lambda m: m.get(key, 0)) if low \
                   else max(model_summaries, key=lambda m: m.get(key, 0))
        worst_ms = max(model_summaries, key=lambda m: m.get(key, 0)) if low \
                   else min(model_summaries, key=lambda m: m.get(key, 0))
        bname = best_ms["model"][:22]
        wname = worst_ms["model"][:22]
        print(f"  {label:<14}  {bname:<18} {fmt(best_ms):<8}  {wname:<18} {fmt(worst_ms)}")
