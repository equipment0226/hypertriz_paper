# POPULATION-CHECK: 평가 모집단의 제외 기준 점검 (사후 분석)

**무엇을 했나.** 운영 실행 21건(평가 모집단 20건과 논문 3장의 설계 예시 Q-018)에서 (1) 검토 단계에 들어간 해법 수와 검토를 마친 수, 새로 부른 호출과 앞 실행에서 재사용한 호출의 수를 실행마다 읽고, (2) 앞 실행의 호출을 재사용한 Q-001을 뺐을 때 논문이 쓰는 합계가 얼마나 달라지는지 계산했다. 새 실행도 새 판정도 없다. 이 저장소에 이미 있는 파일만 읽었다.

**왜 했나.** 외부 검수가 Q-018을 모집단에서 뺀 기준과, 앞 실행의 호출을 이어받은 Q-001을 모집단에 둔 까닭을 물었다(2027-01-01). Q-018의 제외는 실행 결과를 본 뒤에 저자가 정한 것이어서, 그 판단의 근거가 되는 수와 Q-001을 뺀 값을 함께 남긴다. 평가 계획에 없던 분석이다.

## 결과

| 실행 | 검토에 들어간 해법 | 검토를 마친 해법 | 완료율 | 새로 부른 호출 | 재사용한 호출 |
| --- | --- | --- | --- | --- | --- |
| Q-018(모집단 밖) | 517 | 257 | 49.7% | 6,344 | 1,796 |
| Q-001 | 54 | 54 | 100.0% | 608 | 653 |
| 모집단 20건의 합 | 1,619 | 1,566 | 문항별 90.5~100.0% | 27,403 | 653 |

- 모집단 20건의 검토 완료율은 문항별로 90.5%(Q-030)에서 100.0%다. Q-018은 49.7%다.
- 호출을 재사용한 실행은 21건 가운데 Q-001과 Q-018 둘뿐이다. 모집단의 호출 28,056회는 새로 부른 27,403회와 Q-001이 재사용한 653회의 합이다.

| 집합 | 문항 | 원시 아이디어 | 병합 뒤 고유 해법 | 최종 해법 | 채택 원안 | 완화 대응 | 엄격 대응 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 모집단 20건 | 20 | 43,273 | 1,644 | 1,565 | 129 | 85 (65.9%) | 20 (15.5%) |
| Q-001 제외 | 19 | 41,228 | 1,590 | 1,511 | 123 | 81 (65.9%) | 20 (16.3%) |

- Q-001을 빼도 완화 대응의 비율은 같고(65.9%), 엄격 대응의 비율은 15.5%에서 16.3%가 된다. Q-001에는 엄격 대응이 없다.

문항별 수는 [`review_completion.csv`](review_completion.csv), 두 집합의 합계는 [`q001_sensitivity.csv`](q001_sensitivity.csv)에 있다.

## 방법

- **검토 완료와 호출.** `Q-XXX/logs/run_terminal.json`의 `attributes.execution_summary`에서 `successful_research_count`, `simulator_input_count`, `successful_simulation_count`를 읽었다. 완료율은 뒤의 둘의 비다. 호출은 `attributes.agent_usage`의 단계마다 `calls`(새로 부른 호출)와 `reused`(앞 실행에서 재사용한 호출)를 더했다.
- **합계.** 원시 아이디어와 병합 뒤 고유 해법은 [`../TRACK-COUNTS/per_question.csv`](../TRACK-COUNTS/per_question.csv)의 `raw_ideas`, `unique_after_merge`다. 최종 해법, 채택 원안, 대응 수는 [`../SUMMARY-COVERAGE/summary_coverage_per_question.csv`](../SUMMARY-COVERAGE/summary_coverage_per_question.csv)의 `candidates`, `adopted`, `full_relaxed`, `full_strict`다.
- **최종 해법의 수.** 평가 파일에 실린 후보 수(`candidates`)를 썼다. 검토를 마친 수의 합 1,566과 하나 다른 곳은 Q-005다(검토 완료 192, 평가 파일의 후보 191).
- **스크립트.** [`../tools/population_check.py`](../tools/population_check.py).

## 한계

- Q-018의 제외는 미리 정한 기준에 따른 것이 아니다. 실행이 중단되어 이어서 끝났고 검토 완료율이 절반에 못 미친 것을 본 뒤에 정했다. 완료율이 얼마 아래이면 뺀다는 규칙은 평가 계획에 없었다.
- Q-001이 재사용한 호출의 앞 실행이 왜 끝나지 않았는지는 이 저장소의 기록으로 알 수 없다. `Q-001/logs/run_mapping.json`에는 이어받은 실행의 번호(`replay_source_run_id`)만 있다.
- 재사용한 호출의 산출물이 새로 불렀을 때와 같았을지는 재지 않았다.
- Q-001을 뺀 값은 영향을 보이려는 것이며 주 분석을 바꾸지 않는다.

## 다시 검증하는 방법

저장소 최상위에서, `OUT`은 빈 폴더다.

```
python -I evaluations/tools/population_check.py . OUT
diff -r OUT evaluations/POPULATION-CHECK   # README.md만 한쪽에 있다고 나온다
```

스크립트가 찍는 줄 가운데 셋은 다음과 같아야 한다.

```
review completion in the population: min 90.5, max 100.0, all reviewed 1566 of 1619
Q-018: review 257 of 517 (49.7%), calls new 6344, reused 1796
without Q-001: raw ideas 41228, unique 1590, final 1511, adopted 123, relaxed 81 (65.9%), strict 20 (16.3%)
```

작성: Claude Fable 5.2(집계, 이 글).
