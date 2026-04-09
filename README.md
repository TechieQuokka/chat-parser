# chat-parser — Multi-Model LLM Eval

쇼핑 트랜잭션 자연어 문장을 구조화된 JSON으로 파싱하는 능력을 여러 로컬 LLM(Ollama)에 대해 벤치마크하는 도구입니다.

---

## 프로젝트 구조

```
chat-parser/
├── main.py        # 진입점 — 모델 순서대로 실행, 비교 표 출력, 결과 저장
├── data.py        # 시스템 프롬프트 + 40개 테스트 샘플 정의
├── runner.py      # Ollama API 호출, 워밍업/릴리즈, 단일 모델 평가 실행
├── evaluator.py   # 아이템 레벨 정확도 평가 로직
├── printer.py     # ASCII 표 출력 (케이스별 / 모델 요약 / 전체 비교)
├── results_multi.json          # 최신 실행 JSON 결과
└── results_YYYYMMDD_HHMMSS.txt # 전체 stdout 로그
```

---

## 작동 방식

1. **시스템 프롬프트** (`data.py`) — LLM에게 정확히 아래 JSON 스키마만 반환하도록 지시합니다.

   ```json
   {"cmd": "", "items": [{"name": "", "quantity": 0, "unit": "", "category": ""}]}
   ```

   - `cmd`: `purchase` / `refund` / `exchange` / `other`
   - `unit`: 단수형 고정 (`bottle`, `can`, `bag`, `pack`, `pcs` 등 18종)
   - `category`: 15개 카테고리 (`fruit`, `dairy`, `meat`, `beverage`, `snack` 등)

2. **테스트 샘플** — 카테고리별 10개씩 총 40개, 매 실행마다 동일 시드로 셔플해 모든 모델에 동일한 순서로 제공합니다.

3. **평가 기준**
   - **CMD 정확도**: 분류 명령어가 기대값과 일치하는 비율
   - **아이템 레벨**: `name`(부분 매칭), `quantity`, `unit`, `category` 각각 정확도
   - **종합 점수(100점)**: `cmd×0.4 + all_item×0.3 + qty×0.15 + unit×0.08 + cat×0.07 (-5pt/파싱에러)`

---

## 설치 및 실행

### 요구사항

- Python 3.11+
- [Ollama](https://ollama.com) 로컬 실행 (`http://localhost:11434`)
- `requests` 패키지

```bash
pip install requests
```

### 모델 준비

```bash
ollama pull gemma4:e4b
ollama pull gemma3:12b-it-qat
# ... 원하는 모델
```

Ollama 서버 실행 시 CORS 설정이 필요할 수 있습니다.

```bash
OLLAMA_ORIGINS=* ollama serve
```

### 실행

```bash
# 전체 모델 실행
python main.py

# 특정 모델만 실행
python main.py --models gemma4:e4b phi4:latest

# 개별 케이스 출력 생략 (요약만)
python main.py --no-verbose

# 셔플 시드 고정
python main.py --seed 42
```

결과는 `results_multi.json`(JSON)과 `results_YYYYMMDD_HHMMSS.txt`(전체 로그)로 저장됩니다.

---

## 벤치마크 결과 (2026-04-09)

> 실행 환경: `seed=1775714547`, 샘플 40개 (purchase 10 / refund 10 / exchange 10 / other 10), `keep_alive=3m`

### CMD 분류 정확도 + 응답속도

```
+------------------------+----------+-----------+---------+---------+------------------------------+
| model                  | cmd_acc  | parse_err | avg(s)  | min(s)  | max(s)                       |
+------------------------+----------+-----------+---------+---------+------------------------------+
| gemma3n:e4b            | 87.5%▼   | 0건★       | 1.58s   | 0.47s   | 2.94s                        |
| qwen3.5:9b             | 95.0%    | 0건★       | 2.29s   | 0.86s   | 5.28s                        |
| gemma4:e4b             | 97.5%★   | 0건★       | 1.32s★  | 0.51s   | 2.64s                        |
| gemma3:12b-it-qat      | 95.0%    | 0건★       | 2.29s   | 0.66s   | 4.92s                        |
| gemma3:12b             | 95.0%    | 0건★       | 2.19s   | 0.69s   | 4.63s                        |
| deepseek-r1:14b        | 95.0%    | 0건★       | 3.63s▼  | 0.73s   | 9.28s                        |
| qwen3:14b              | 95.0%    | 0건★       | 2.32s   | 0.58s   | 5.04s                        |
| phi4:latest            | 97.5%★   | 0건★       | 2.73s   | 0.55s   | 6.57s                        |
+------------------------+----------+-----------+---------+---------+------------------------------+
  ★ = best   ▼ = worst
```

### 아이템 파싱 정확도

```
+------------------------+--------+----------+----------+----------+----------+--------------------+
| model                  | items  | name     | qty      | unit     | cat      | ALL                |
+------------------------+--------+----------+----------+----------+----------+--------------------+
| gemma3n:e4b            | 73     | 96%      | 93%      | 82%▼     | 90%      | 78%▼               |
| qwen3.5:9b             | 73     | 95%      | 93%      | 93%      | 86%      | 84%                |
| gemma4:e4b             | 73     | 97%      | 96%      | 95%      | 96%★     | 92%★               |
| gemma3:12b-it-qat      | 73     | 99%★     | 97%★     | 97%★     | 93%      | 90%                |
| gemma3:12b             | 73     | 97%      | 96%      | 95%      | 89%      | 86%                |
| deepseek-r1:14b        | 73     | 96%      | 96%      | 92%      | 88%      | 84%                |
| qwen3:14b              | 73     | 97%      | 97%★     | 97%★     | 86%      | 86%                |
| phi4:latest            | 73     | 93%▼     | 92%▼     | 90%      | 85%▼     | 82%                |
+------------------------+--------+----------+----------+----------+----------+--------------------+
```

### 종합 랭킹

```
+----+------------------------+----------+----------+---------+---------+---------+----------------+
| rank| model                  | score/100| cmd(40)  | all(30) | qty(15) | unit(8) | cat(7)         |
+----+------------------------+----------+----------+---------+---------+---------+----------------+
| 🥇  | gemma4:e4b             | 95.2pt   | 39.0pt   | 27.5pt  | 14.4pt  | 7.6pt   | 6.7pt          |
| 🥈  | gemma3:12b-it-qat      | 94.0pt   | 38.0pt   | 27.1pt  | 14.6pt  | 7.8pt   | 6.5pt          |
| 🥉  | qwen3:14b              | 92.3pt   | 38.0pt   | 25.9pt  | 14.6pt  | 7.8pt   | 6.0pt          |
|   4.| gemma3:12b             | 92.1pt   | 38.0pt   | 25.9pt  | 14.4pt  | 7.6pt   | 6.2pt          |
|   5.| deepseek-r1:14b        | 90.9pt   | 38.0pt   | 25.1pt  | 14.4pt  | 7.3pt   | 6.1pt          |
|   6.| phi4:latest            | 90.6pt   | 39.0pt   | 24.7pt  | 13.8pt  | 7.2pt   | 5.9pt          |
|   7.| qwen3.5:9b             | 90.5pt   | 38.0pt   | 25.1pt  | 14.0pt  | 7.5pt   | 6.0pt          |
|   8.| gemma3n:e4b            | 85.3pt   | 35.0pt   | 23.4pt  | 14.0pt  | 6.6pt   | 6.3pt          |
+----+------------------------+----------+----------+---------+---------+---------+----------------+
  score = cmd×0.4 + all_item×0.3 + qty×0.15 + unit×0.08 + cat×0.07  (-5pt/parse_err)
```

### 항목별 1위 / 최하위

| 항목 | 1위 (★) | | 최하위 (▼) | |
|---|---|---|---|---|
| CMD 정확도 | gemma4:e4b | 97.5% | gemma3n:e4b | 87.5% |
| 응답속도 | gemma4:e4b | 1.32s | deepseek-r1:14b | 3.63s |
| 품목명 인식 | gemma3:12b-it-qat | 99% | phi4:latest | 93% |
| 수량 정확도 | gemma3:12b-it-qat | 97% | phi4:latest | 92% |
| 단위 정확도 | gemma3:12b-it-qat | 97% | gemma3n:e4b | 82% |
| 카테고리 | gemma4:e4b | 96% | phi4:latest | 85% |
| 종합(item ALL) | gemma4:e4b | 92% | gemma3n:e4b | 78% |

---

## gemma4:e4b 상세 결과 (종합 1위)

> 40케이스 전체 파싱 성공, 파싱 에러 0건

### 케이스별 요약

| # | expect | got | cmd | 아이템 정확도 | 응답시간 |
|---|---|---|---|---|---|
| 1 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 1.12s |
| 2 | exchange | exchange | v | name:75% qty:75% unit:75% cat:75% | 1.80s |
| 3 | **other** | **purchase** | **X** | name:100% qty:100% unit:100% cat:100% | 1.38s |
| 4 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 0.94s |
| 5 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 1.35s |
| 6 | other | other | v | name:100% qty:100% unit:100% cat:100% | 0.95s |
| 7 | exchange | exchange | v | name:100% qty:100% unit:100% cat:100% | 1.34s |
| 8 | other | other | v | empty:v | 0.51s |
| 9 | other | other | v | empty:v | 0.54s |
| 10 | exchange | exchange | v | name:100% qty:100% unit:100% cat:100% | 1.40s |
| 11 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 0.95s |
| 12 | other | other | v | name:100% qty:100% unit:100% cat:100% | 0.90s |
| 13 | exchange | exchange | v | (skip) | 0.87s |
| 14 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 1.33s |
| 15 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 1.33s |
| 16 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 0.91s |
| 17 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 2.64s |
| 18 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 2.18s |
| 19 | other | other | v | name:100% qty:100% unit:100% cat:100% | 1.37s |
| 20 | exchange | exchange | v | name:100% qty:75% unit:100% cat:100% | 2.29s |
| 21 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 0.95s |
| 22 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 2.25s |
| 23 | exchange | exchange | v | name:100% qty:100% unit:100% cat:100% | 1.82s |
| 24 | refund | refund | v | name:100% qty:100% unit:100% cat:67% | 1.79s |
| 25 | exchange | exchange | v | name:67% qty:67% unit:33% cat:67% | 1.35s |
| 26 | exchange | exchange | v | name:100% qty:100% unit:100% cat:100% | 1.35s |
| 27 | exchange | exchange | v | name:100% qty:100% unit:0% cat:100% | 0.93s |
| 28 | other | other | v | empty:X | 0.97s |
| 29 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 1.79s |
| 30 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 1.77s |
| 31 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 0.91s |
| 32 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 2.19s |
| 33 | refund | refund | v | name:100% qty:100% unit:100% cat:100% | 1.35s |
| 34 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 1.40s |
| 35 | other | other | v | empty:v | 0.55s |
| 36 | other | other | v | empty:X | 0.95s |
| 37 | exchange | exchange | v | name:100% qty:100% unit:100% cat:100% | 1.35s |
| 38 | refund | refund | v | (skip) | 0.80s |
| 39 | other | other | v | name:100% qty:100% unit:100% cat:100% | 0.98s |
| 40 | purchase | purchase | v | name:100% qty:100% unit:100% cat:100% | 1.29s |

**total: 40 / ok: 40 / fail: 0 — cmd_acc: 97.5% — avg: 1.3s / min: 0.5s / max: 2.6s**

**ITEM ACC: name 71/73 (97%) / qty 70/73 (96%) / unit 69/73 (95%) / cat 70/73 (96%) / ALL 67/73 (92%)**

### CMD 오분류 (1건)

| 케이스 | 입력 | expect | got |
|---|---|---|---|
| #03 | "I placed an order for 6 bottles of sparkling water and 1 box of cereal last week -- any update on the delivery?" | other | purchase |

배송 조회 문의를 주문으로 오분류. `other` 경계 케이스에서 공통적으로 발생하는 패턴.

### 아이템 오류 (6건)

| 케이스 | 아이템 | 오류 내용 |
|---|---|---|
| #02 | `paper towel` | NOT FOUND — 교환 대상(replacement) 아이템 누락 |
| #20 | `apple juice` | qty 오류 (기대: 2) |
| #24 | `cereal` | category 오류 (기대: grain) |
| #25 | `greek yogurt` | unit 오류 (기대: pcs) |
| #25 | `guacamole` | NOT FOUND — 교환 대상 아이템 누락 |
| #27 | `chocolate` | unit 오류 (기대: bar) |

---

## 주요 관찰

- **`gemma4:e4b`** — 종합 1위(95.2pt). CMD 정확도와 응답속도 모두 1위. 파라미터 수 대비 가장 균형 잡힌 성능.
- **`gemma3:12b-it-qat`** — 아이템 파싱 세부 정확도(name·qty·unit) 1위. JSON 구조 준수가 가장 일관적.
- **`qwen3:14b`** — qty·unit 공동 1위, 종합 3위. 수량/단위 정규화 능력이 뛰어남.
- **`gemma3n:e4b`** — CMD 분류 정확도 최하위(87.5%), `other` 카테고리를 `purchase`로 오분류하는 경향.
- **`deepseek-r1:14b`** — 응답속도 최하위(avg 3.63s). reasoning 모드 비활성화(`"think": false`) 후에도 상대적으로 느림.
- **`phi4:latest`** — CMD 정확도(97.5%)는 높지만 아이템 파싱 세부 항목(qty·cat)이 상대적으로 낮아 종합 6위.
- 모든 모델이 파싱 에러 0건 — JSON 포맷 강제(`"format": "json"`) 효과.

---

## 점수 계산 공식

```
score = cmd_acc × 0.40
      + all_item_acc × 0.30
      + qty_acc × 0.15
      + unit_acc × 0.08
      + cat_acc × 0.07
      - parse_errors × 5.0pt
```
