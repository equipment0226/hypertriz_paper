# 모듈별 정확도 (MA-01 ~ MA-06)

**지금 상태: 계획, 표본, 묶음, 지시문, 스크립트를 첫 판정 전에 고정했다(커밋 `bc8fe22`). 심사는 진행 중이다. 저장소에는 판정도 결과도 아직 없다. `tables/layout/`의 표는 칸이 빈 배치다.**

최상위 README가 가리키는 `MA-01/` 같은 평가별 폴더는 따로 만들지 않았고 여섯 평가를 모두 이 폴더에 둔다.

## 1. 무엇을 재는가

이 워크플로에만 있는 단계가 낸 것이 맞는지를 단계별로 잰다. 절 번호는 최상위 README 2.2절의 표와 같다.

| 평가 | 재는 것 | 논문 절 | 연구 질문에서 맡는 일 |
| --- | --- | --- | --- |
| MA-01 문제 재정의 | 나눈 문제가 원문에 충실하고 서로 다른가, 경로 분류가 맞는가 | 3.3, 4.7 | 확장 쪽 단계의 모듈 점검 |
| MA-02 자원과 범위 | 범위가 한 덩어리로 짚히고 문제와 이어지는가 | 3.4, 4.7 | 확장 쪽 단계의 모듈 점검 |
| MA-03 추가 국소 문제와 IFR | 더한 국소 문제가 근거가 있고 원래 쌍과 다른가 | 3.5, 4.7 | 확장 쪽 단계의 모듈 점검 |
| MA-04 계층적 병합 | 합친 안이 같은 해법인가, 따로 둔 안에 중복이 남았는가 | 3.7, 4.7 | 연구 질문 3(수렴의 충실도) |
| MA-05 다른 분야 사례와 효과 | 사례와 효과가 해법에 맞게 쓰였는가 | 3.8, 4.7 | 연구 질문 3 |
| MA-06 상위 해법 선별 | 골라낸 해법과 앞에 놓인 해법이 더 유용한가 | 3.9, 4.7 | 연구 질문 3 |

## 2. 대상과 표본

세 층을 따로 재고 합치지 않는다.

| 층 | 대상 | 표본 |
| --- | --- | --- |
| 정규 20문항(주 결과) | 운영 실행의 리포트, 결과 표, 로그 | 3,613개 |
| Q-018(따라가 보이는 예) | 같은 자료. MA-06은 하지 않는다 | 1,136개 |
| MCP 경로의 조건 A 실행 | 자원과 국소 문제의 원문. 여섯 실행이 끝난 뒤 | 아직 뽑지 않음 |

앞의 두 층을 합해 4,749개다. 항목 종류별 전체 수와 표본 수는 `PROTOCOL.md` 3절, 저장된 기록에 없어 잴 수 없는 것은 `INVENTORY.md`에 있다.

## 3. 조건

- 심사 모델: `claude-sonnet-5-6`. 도구는 Read와 Write뿐이고 웹 검색은 쓰지 않는다.
- 입력: 묶음 파일 하나(지시문, 기준, 문제의 원문, 항목). 시스템이 내린 결정은 보이지 않는다.
- 3회 심사, 한 묶음은 25개 이하, 회차마다 205묶음(MA-01 11, MA-02 18, MA-03 38, MA-04 65, MA-05 53, MA-06 20), 시드 20270101.
- 항목을 만든 쪽의 모델: Q-018은 `claude-haiku-4-5-20251001`(로그에 있음). 정규 20건의 모델명은 기록 없음. 로그의 공급자 기록으로 같은 회사라는 것만 안다.

## 4. 절차

1. 리포트와 로그에서 항목을 뽑는다(`extract_reports.py`).
2. 시드로 표본을 뽑고 묶음을 만든다(`sample_items.py`, `make_batches.py`).
3. 계획서와 해시를 커밋한다(`bc8fe22`).
4. 회차마다 이끄는 세션 하나가 심사자를 띄운다. 심사자 하나가 묶음 하나를 맡는다.
5. 세 회차가 끝나면 심사자를 감사하고(`../tools/judge/audit_judges.py`), 다수결과 일치도를 내고(`merge_verdicts.py`), 표를 만든다(`analyze.py`).

명령의 전문은 [`../tools/ma/README.md`](../tools/ma/README.md)에 있다.

## 5. 산출물

지금 있는 파일이다.

| 파일 | 내용과 열 |
| --- | --- |
| `PROTOCOL.md` | 계획서. 고치지 않는다 |
| `INVENTORY.md` | 21건의 기록에서 잴 수 있는 것과 없는 것 |
| `inventory_counts.csv` | 문항별 개수. `question`, `problems_*`(문제), `scopes_*`와 `scope_*`(범위), `local_rows_log`(국소 문제), `traces_*`와 `trace_pairs*`(국소 문제의 대리 글), `raw_ideas`, `final_solutions`, `solutions_with_versions`, `other_versions`, `also_covers`, `neighbour_pairs`, `solutions_with_cases`, `cases`, `cases_marked_general_knowledge`, `solutions_with_effects`, `effects`, `key_picks`, `front_page`, `branch_*`, `tier_known`, `problem_pairs`, `lane_from_log` |
| `order_check.csv` | 리포트의 카드 순서 점검. `question`, `problem_card`, `adjacent_pairs`, `descents`, `descents_expected_if_random`, `tiers` |
| `sampling_table.csv` | 표본 크기. `module`, `group`, `type`, `kind`, `questions`, `frame`(전체), `n`(표본), `taken`, `min_per_question`, `max_per_question`, `half_width_pp_p50`, `half_width_pp_p80`, `half_width_pp_p90` |
| `sample_ids.csv` | 뽑힌 항목의 번호. `id`, `module`, `type`, `kind`, `group`, `q`, `frame_q`, `sample_q` |
| `manifest.json` | 시드, 표본, 지시문, 스크립트, 묶음 615개의 SHA-256 |
| `tables/layout/*.tex` | 칸이 빈 LaTeX 표 36개. `_regular`는 정규 20문항, `_exception`은 Q-018 |

심사가 끝나면 나오는 표다.

| 파일 | 열 |
| --- | --- |
| `merged/reliability.csv` | `module`, `group`, `type`, `criterion`, `items`, `items_with_3_votes`, `unanimous_share`, `pairwise_agreement`, `fleiss_kappa`, `low_agreement`, `items_without_result` |
| `merged/problems.csv` | `batch_id`, `key`, `criterion`, `problem` |
| `results/precision.csv` | `module`, `group`, `kind`, `outcome`, `n`, `yes`, `precision_pct`, `wilson_low`, `wilson_high`, `questions`, `boot_low`, `boot_high`, `weighted_pct`, `question_mean_pct`, `no_result`, `low_agreement` |
| `results/per_question.csv`, `breakdown.csv` | 위의 비율을 문항별, 기준별(`by`, `value`)로 나눈 것 |
| `results/contrasts.csv` | `contrast`, `n_first`, `n_second`, `difference_pp`, `boot_low`, `boot_high`, `questions`, `low_agreement` |
| `results/matrices.csv`, `lane_confusion.csv` | 시스템의 결정과 심사자의 판정을 견준 대조표 |
| `results/ranking_per_question.csv`, `ranking_summary.csv` | MA-06의 정밀도와 순서 지표 |

묶음 파일은 크기 때문에 올리지 않았다. 다시 만들면 같은 해시가 나온다.

## 6. 점검과 결과

아래는 `RECORD_LOG.md`를 쓸 때(2027-01-01) 커밋 `10b29eb`의 파일로 다시 돌린 것이다.

| 점검 | 결과 |
| --- | --- |
| 처음부터 다시 만든 `manifest.json`, 표본, 개수 표, 빈 표, `PROTOCOL.md`가 저장소의 것과 같은가 | 같다(줄바꿈 차이 제외) |
| `INVENTORY.md` | 효과 이름 대조(70.5%) 문장 하나만 다르다. 그 문장은 공개하지 않는 목록이 있어야 나온다 |
| 스크립트 14개(설정 파일 하나 포함)와 지시문 6개의 해시 | `manifest.json`과 같다 |
| 난수 판정으로 끝까지 돌리는 `selftest.py` | `17 of 17 checks passed`. 평가 결과가 아니다 |

커밋 `bc8fe22`를 만들 때 돌린 점검의 출력은 기록 없음.

## 7. 계획과 달라진 점

[`../DEVIATIONS.md`](../DEVIATIONS.md)의 2행(평가를 목록에 더함)과 17행(한 번에 띄우는 심사자 수를 10에서 20으로). `make_tasks.py`가 만드는 지시문에는 아직 "열 개씩"으로 적혀 있다.

## 8. 다시 검증하는 방법

저장소 최상위에서 돌린다. `OUT`은 저장소 밖의 빈 폴더다.

```
python -I evaluations/tools/ma/extract_reports.py . OUT
python -I evaluations/tools/ma/sample_items.py OUT/items OUT/sample
python -I evaluations/tools/ma/make_batches.py OUT/sample/sample.jsonl OUT/contexts.json OUT/judging
diff --strip-trailing-cr OUT/judging/manifest.json evaluations/MA/manifest.json   # 출력 없음
diff --strip-trailing-cr OUT/sample/sample_ids.csv evaluations/MA/sample_ids.csv   # 출력 없음
python -I evaluations/tools/ma/selftest.py OUT/items OUT/contexts.json OUT/selftest   # 17 of 17 checks passed (몇 분 걸림)
git log --date=iso --format="%h %ad" -- evaluations/MA/PROTOCOL.md   # bc8fe22 한 줄
```

판정이 올라온 뒤에는 `merge_verdicts.py`와 `analyze.py`를 다시 돌려 표를 견준다. 심사 시각이 커밋 `bc8fe22`(2027-01-01 18:21:21 +0900)보다 뒤인지도 본다.

## 9. 한계와 아직 하지 않은 것

- 세 회차의 심사, 병합, 분석이 끝나지 않았다. 몇 묶음이 끝났는지도 저장소에는 기록 없음.
- 조건 A 실행의 표본을 뽑지 않았다. 뽑으면 판정 전에 그 해시를 커밋한다.
- 사람이 판정하는 표본(모듈마다 30개)은 빈 표를 만드는 코드만 있다. 채운 것은 없다.
- 자원의 정확도와 병합의 재현율은 21건의 기록으로 잴 수 없다.
- 심사 모델은 시스템이 쓴 모델과 같은 회사의 것이다. 사람의 판정과 견주기 전에는 모두 예비 결과다. 나머지 한계는 `PROTOCOL.md` 6절에 있다.
