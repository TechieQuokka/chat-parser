"""
main.py
멀티 모델 테스트 진입점.
모델을 순서대로 실행하고, 마지막에 모델간 비교 표를 출력한다.
전체 출력은 results_YYYYMMDD_HHMMSS.txt 로도 저장된다.
"""
import io
import json
import random
import sys
import time
import argparse
from copy import deepcopy

from data    import SAMPLES
from runner  import run_model, build_model_summary_row
from printer import print_comparison_table


class Tee:
    """stdout을 화면 + 내부 버퍼에 동시 출력."""
    def __init__(self):
        self._buf    = io.StringIO()
        self._stdout = sys.stdout

    def write(self, data):
        self._stdout.write(data)
        self._buf.write(data)

    def flush(self):
        self._stdout.flush()

    def getvalue(self) -> str:
        return self._buf.getvalue()


# ── 테스트할 모델 목록 ─────────────────────────────────────────────────────────
MODELS = [
    "gemma3n:e4b",
    "qwen3.5:9b",
    "gemma4:e4b",
    "gemma3:12b-it-qat",
    "gemma3:12b",
    "deepseek-r1:14b",
    "qwen3:14b",
    "phi4:latest",
]

KEEP_ALIVE  = "3m"
RESULT_FILE = "results_multi.json"


def parse_args():
    p = argparse.ArgumentParser(description="Multi-model LLM eval")
    p.add_argument("--models",     nargs="+", default=None,
                   help="실행할 모델 이름 목록 (기본: 전체)")
    p.add_argument("--seed",       type=int,  default=None,
                   help="셔플 시드 고정 (기본: 시간 기반 랜덤)")
    p.add_argument("--no-verbose", action="store_true",
                   help="개별 케이스 출력 생략 (요약만 출력)")
    return p.parse_args()


def main():
    args = parse_args()

    models  = args.models if args.models else MODELS
    verbose = not args.no_verbose
    seed    = args.seed if args.seed is not None else int(time.time())

    # ── stdout Tee 시작 ────────────────────────────────────────────────────────
    tee = Tee()
    sys.stdout = tee

    # 모든 모델에 동일한 순서로 테스트하기 위해 셔플을 한 번만 수행
    random.seed(seed)
    shuffled = deepcopy(SAMPLES)
    random.shuffle(shuffled)

    print("=" * 100)
    print(f"  Multi-Model LLM Eval")
    print(f"  models      : {models}")
    print(f"  samples     : {len(SAMPLES)}  (purchase 10 / refund 10 / exchange 10 / other 10)")
    print(f"  shuffle seed: {seed}")
    print(f"  keep_alive  : {KEEP_ALIVE}")
    print(f"  verbose     : {verbose}")
    print("=" * 100 + "\n")

    all_runs     = []
    summary_rows = []

    for model in models:
        print("\n" + "#" * 100)
        print(f"#  MODEL: {model}")
        print("#" * 100)

        try:
            run = run_model(
                model            = model,
                shuffled_samples = shuffled,
                keep_alive       = KEEP_ALIVE,
                verbose          = verbose,
            )
        except Exception as e:
            print(f"  [ERROR] {model} skipped: {e}")
            continue

        all_runs.append(run)
        summary_rows.append(build_model_summary_row(run))

    # ── 최종 비교 표 ────────────────────────────────────────────────────────────
    print_comparison_table(summary_rows)

    # ── JSON 저장 ──────────────────────────────────────────────────────────────
    output = {
        "seed":    seed,
        "models":  models,
        "summary": summary_rows,
        "runs": [
            {
                "model":      r["model"],
                "results":    r["results"],
                "times":      [round(t, 2) for t in r["times"]],
                "cmd_errors": r["cmd_errors"],
                "agg":        r["agg"],
            }
            for r in all_runs
        ],
    }
    with open(RESULT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2, default=str)

    # ── TXT 저장 (stdout 복원 후) ──────────────────────────────────────────────
    log_content = tee.getvalue()
    sys.stdout  = tee._stdout          # 원래 stdout 복원

    ts       = time.strftime("%Y%m%d_%H%M%S")
    txt_file = f"results_{ts}.txt"
    with open(txt_file, "w", encoding="utf-8") as f:
        f.write(log_content)

    print(f"  results saved -> {RESULT_FILE}")
    print(f"  log     saved -> {txt_file}")
    print("done")


if __name__ == "__main__":
    main()
