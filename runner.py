"""
runner.py
단일 모델에 대한 Ollama 호출 + 평가 실행.
"""
import re
import json
import time
import requests

from data      import SYSTEM_PROMPT, SAMPLES
from evaluator import evaluate_items, aggregate_item_stats
from printer   import print_entry, print_model_summary

ENDPOINT = "http://localhost:11434/api/generate"


def strip_think(raw: str) -> str:
    """<think>...</think> 블록 제거 (qwen3, deepseek-r1 등 reasoning 모델 대응)"""
    return re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()


# ── Ollama 호출 ────────────────────────────────────────────────────────────────

def call_ollama(model: str, text: str, keep_alive: str = "3m"):
    prompt = f"{SYSTEM_PROMPT}\n\nSentence: {text}"
    t0 = time.time()
    try:
        res = requests.post(
            ENDPOINT,
            json={
                "model":      model,
                "prompt":     prompt,
                "format":     "json",
                "stream":     False,
                "keep_alive": keep_alive,
                "think":      False,    # thinking 모드 일괄 비활성화
            },
            timeout=120,
        )
        res.raise_for_status()
        elapsed = time.time() - t0
        raw     = res.json().get("response", "")
        raw     = strip_think(raw)      # think 태그 잔존 시 이중 방어
        parsed  = json.loads(raw)
        return parsed, elapsed, "ok"
    except requests.exceptions.ConnectionError:
        return None, time.time() - t0, "connection_error"
    except json.JSONDecodeError as e:
        return None, time.time() - t0, f"json_error: {e}"
    except Exception as e:
        return None, time.time() - t0, f"error: {e}"


def warmup(model: str, keep_alive: str = "3m"):
    print(f"  warmup [{model}]...", end=" ", flush=True)
    try:
        requests.post(
            ENDPOINT,
            json={"model": model, "prompt": " ", "keep_alive": keep_alive, "stream": False},
            timeout=180,
        )
        print("done")
    except requests.exceptions.ConnectionError:
        print("FAILED")
        raise


def release(model: str):
    try:
        requests.post(
            ENDPOINT,
            json={"model": model, "prompt": " ", "keep_alive": 0, "stream": False},
            timeout=30,
        )
    except Exception:
        pass


# ── 단일 모델 실행 ─────────────────────────────────────────────────────────────

def run_model(model: str, shuffled_samples: list, keep_alive: str = "3m",
              verbose: bool = True) -> dict:
    """
    shuffled_samples 를 받아 model로 평가 실행.
    반환: {
      "model", "results": [...], "times": [...],
      "cmd_errors": [...], "agg": {...}
    }
    """
    warmup(model, keep_alive)

    all_results = []
    times       = []
    cmd_errors  = []

    for i, sample in enumerate(shuffled_samples, 1):
        text           = sample["text"]
        expected_cmd   = sample["cmd"]
        expected_items = sample.get("items")

        result, elapsed, status = call_ollama(model, text, keep_alive)

        item_results = item_stats = None

        if status == "ok":
            times.append(elapsed)
            actual_cmd = result.get("cmd", "?")
            cmd_match  = actual_cmd == expected_cmd
            if not cmd_match:
                cmd_errors.append((i, expected_cmd, actual_cmd, text))

            actual_items = result.get("items", [])
            item_results, item_stats = evaluate_items(expected_items, actual_items)

            all_results.append({
                "index":        i,
                "input":        text,
                "expected_cmd": expected_cmd,
                "actual_cmd":   actual_cmd,
                "cmd_correct":  cmd_match,
                "elapsed":      round(elapsed, 2),
                "status":       "ok",
                "output":       result,
                "item_results": item_results,
                "item_stats":   item_stats,
            })
        else:
            all_results.append({
                "index":        i,
                "input":        text,
                "expected_cmd": expected_cmd,
                "actual_cmd":   None,
                "cmd_correct":  False,
                "elapsed":      round(elapsed, 2),
                "status":       status,
                "output":       None,
                "item_results": None,
                "item_stats":   None,
            })
            if status == "connection_error":
                print("  connection error -- run: OLLAMA_ORIGINS=* ollama serve")
                break

        if verbose:
            cmd_match = all_results[-1]["cmd_correct"]
            print_entry(i, sample, result, elapsed, status, cmd_match, item_results, item_stats)

    agg = aggregate_item_stats(all_results)

    if verbose:
        print_model_summary(model, all_results, times, cmd_errors, agg)

    release(model)

    return {
        "model":      model,
        "results":    all_results,
        "times":      times,
        "cmd_errors": cmd_errors,
        "agg":        agg,
    }


def build_model_summary_row(run: dict) -> dict:
    """run_model() 결과를 비교 표 1행으로 변환."""
    times       = run["times"]
    all_results = run["results"]
    cmd_errors  = run["cmd_errors"]
    agg         = run["agg"] or {}

    ok_cnt    = sum(1 for r in all_results if r["status"] == "ok")
    parse_err = sum(1 for r in all_results if r["status"] not in ("ok", "connection_error"))
    cmd_acc   = round((ok_cnt - len(cmd_errors)) / ok_cnt * 100, 1) if ok_cnt else 0.0
    avg_t     = round(sum(times) / len(times), 2) if times else 0.0
    min_t     = round(min(times), 2) if times else 0.0
    max_t     = round(max(times), 2) if times else 0.0
    n         = agg.get("total_items", 0)

    return {
        "model":       run["model"],
        "cmd_acc":     cmd_acc,
        "parse_err":   parse_err,
        "avg":         avg_t,
        "min_t":       min_t,
        "max_t":       max_t,
        "total_items": n,
        "name_ok":     agg.get("name_ok", 0),
        "qty_ok":      agg.get("qty_ok",  0),
        "unit_ok":     agg.get("unit_ok", 0),
        "cat_ok":      agg.get("cat_ok",  0),
        "all_ok":      agg.get("all_ok",  0),
    }
