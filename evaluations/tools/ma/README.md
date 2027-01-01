# 모듈별 정확도 평가 도구 (MA-01 ~ MA-06)

Python 3 표준 라이브러리만 쓴다. 저장소의 기록을 읽기만 하고 고치지 않는다. 모델을 부르는 코드는 없다.

| 파일 | 하는 일 |
| --- | --- |
| `extract_reports.py` | 21건의 리포트와 로그에서 판정할 항목을 뽑는다(`items/MA-0X.jsonl`, `tables/`) |
| `extract_stage_records.py` | 21건에 없는 자원, 범위 정의, 국소 문제를 조건 A 실행의 단계별 답에서 뽑는다 |
| `sampling_plan.json`, `sample_items.py` | 문항별로 나눈 표본. 전체 수, 표본 수, 예상 구간의 반폭을 표로 낸다 |
| `prompts/MA-0X.md` | 심사 지시문 |
| `ma-judge-s56.md` | 심사자(하위 에이전트)의 정의. 모델과 도구를 고정한다 |
| `make_batches.py` | 지시문과 항목을 함께 담은 묶음 파일(25개 이하, 세 회차), 이름표 대응표, 해시 목록 |
| `make_tasks.py`, `check_verdicts.py` | 회차마다의 작업 목록과 이끄는 세션의 지시문, 판정 파일이 있는지 점검. 만든 목록에는 그 컴퓨터의 경로가 들어가므로 올리지 않는다 |
| `make_label_sheets.py` | 사람이 채울 판정표(모듈마다 30개) |
| `merge_verdicts.py` | 다수결, 항목별 일치, Fleiss의 카파, 읽지 못한 답의 목록 |
| `analyze.py` | 비율과 구간, 대조표, 나누어 본 값, 순위 지표, `REPORT.md` |
| `latex_tables.py` | 대조표와 비율 표를 LaTeX `array`로 쓴다. 혼자 돌리면 칸을 비운 배치만 만든다 |
| `mask_pairs.py`, `check_masking.py` | MA-04의 쌍을 이름 한 줄씩으로 다시 낸다(MA-04b). 형식만으로 시스템의 결정을 가려낼 수 있는지 시험한다 |
| `selftest.py` | 실제 항목에 난수 판정을 넣어 끝까지 돌려 본다 |
| `write_docs.py` | `INVENTORY.md`, `PROTOCOL.md`를 표에서 만든다 |

## 순서

`REPO`는 이 저장소, `OUT`은 결과 폴더다.

```
python -I extract_reports.py REPO OUT
python -I sample_items.py OUT/items OUT/sample
python -I make_batches.py OUT/sample/sample.jsonl OUT/contexts.json OUT/judging
python -I make_tasks.py OUT/judging
python -I make_label_sheets.py OUT/sample/sample.jsonl OUT/contexts.json OUT/human_labels
python -I latex_tables.py OUT/tables/layout
python -I write_docs.py REPO OUT
python -I selftest.py OUT/items OUT/contexts.json OUT/selftest
```

여기서 계획서와 `manifest.json`을 커밋한다. 그다음 회차마다 세션 하나에 `judging/leader_round<N>.txt`를 준다. 심사자는 파일 읽기와 쓰기만 되는 고정된 하위 에이전트이고, 판정을 `judging/verdicts/round<N>/<묶음>.json`에 쓴다.

```
python -I merge_verdicts.py OUT/judging OUT/judging/verdicts OUT/sample/sample.jsonl OUT/merged
python -I analyze.py OUT/sample/sample.jsonl OUT/merged/merged.jsonl OUT/merged/reliability.csv OUT/results
```

단계 기록은 대조 실험이 끝난 뒤 `extract_stage_records.py OUT/contexts.json OUT/stage/MA-stage.jsonl <조건 A 실행 폴더들>`로 뽑는다. 이미 고정한 표본과 섞지 않도록 다른 결과 폴더에서 `sample_items.py <빈 폴더> ... --stage`로 표본과 묶음을 만든다.

## 알아 둘 점

- `items/`는 크고 언제든 다시 만들 수 있다. 저장소의 `evaluations/MA/`에는 문서, 표본의 번호, 해시 목록, 집계 표만 둔다.
- `judging/key_map.jsonl`, `sample/`, `human_labels/label_map.csv`는 심사자에게 보이지 않는다.
- 묶음에 아이디어 번호나 문항 번호가 보이면 `make_batches.py`가 멈춘다.
- 해시는 줄바꿈을 LF로 맞추어 계산한다.

## 평가의 자리와 조건

- MA-01 ~ MA-06에 쓴다. 논문의 절, 연구 질문, 대상과 표본, 심사 모델, 산출물의 열 이름은 [`../../MA/README.md`](../../MA/README.md)에 있다.
- **지금 상태: MA-01 ~ MA-06의 심사와 분석이 끝났다(`../../MA/METHOD.md`). 사전 등록한 판은 커밋 `bc8fe22`이고, 외부 검토 뒤에 스크립트 8개를 고쳤다.**

## 점검, 달라진 점, 다시 검증하는 방법

- 해시: `sampling_plan.json`과 `prompts/MA-01.md` ~ `MA-06.md`의 SHA-256이 `../../MA/manifest.json`의 값과 같아야 한다(줄바꿈은 LF로 맞춤). 스크립트는 커밋 `bc8fe22`의 것과 견준다.
- 자체 점검: `selftest.py`의 마지막 줄이 `22 of 22 checks passed`여야 한다. 2027-01-01에 그렇게 나왔다. 난수 판정이므로 평가 결과가 아니다.
- 재현: "순서"의 첫 세 명령으로 만든 `OUT/judging/manifest.json`이 `scripts_sha256`만 빼고 `../../MA/manifest.json`과 같아야 한다.
- 달라진 점: [`../../DEVIATIONS.md`](../../DEVIATIONS.md) 17행. 한 번에 띄우는 심사자가 20으로 늘었으나 `make_tasks.py`가 만드는 지시문은 고치지 않았다. 회차를 이끄는 세션에 준 실제 지시문: 기록 없음.
- 심사자 감사는 `../judge/audit_judges.py`로 했다. 결과는 `../../MA/audit/`에 있다.

## 한계와 아직 하지 않은 것

`write_docs.py`로 `INVENTORY.md`를 다시 만들면 효과 이름 대조 문장 하나가 빠진다. 그 문장의 근거인 목록은 공개하지 않는다. `extract_stage_records.py`는 끝난 조건 A 실행 8건에 시험으로 돌렸다. 그 표본은 아직 뽑지 않았고 심사하지 않았다.
