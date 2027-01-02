# E-13 리포트에 적힌 DOI의 실재 여부

- 논문의 자리: 4.7절, 4.12절 타당성 위협(최상위 README 2.3절의 표). 3장의 리포트 절에서 한 번 가리킨다. 연구 질문 3(수렴의 충실도)에 쓴다.
- 물음: 웹 검색을 끈 21개 실행의 최종 리포트에 적힌 DOI가 실제로 등록된 번호인가, 등록된 문헌이 리포트가 설명한 그 문헌인가.
- 상태: 측정 끝(2027-01-01), 같은 날 정정. 외부 검토와 독립 검산 뒤에 Q-018을 분류 전에 나누고 판정을 발생마다 다시 적었다. 고유 DOI의 수는 그대로이고 발생 단위의 수는 달라졌다. 방법과 한계는 `METHOD.md`에, 정정의 까닭과 표는 그 끝의 정정 부록에 있다.

## 결과(고유 DOI)

| 분류 | 정규 20개 실행(450개) | Q-018(133개) |
| --- | --- | --- |
| 등록, 같은 문헌 | 38개, 8.4% | 20개, 15.0% |
| 등록, 다른 문헌 | 227개, 50.4% | 67개, 50.4% |
| 미등록 | 184개, 40.9% | 46개, 34.6% |
| 미등록, 문자열 잘림 | 1개, 0.2% | 0개 |

등록된 DOI 가운데 AI가 읽고 정한 것은 정규 265개 중 182개, Q-018 87개 중 70개다. 정규의 같은 문헌 수는 다툼이 있는 두 판정에 따라 37~39개 사이에서 움직인다(`METHOD.md` 정정 부록 4).

발생 단위(정규 469건): 같은 문헌 47, 다른 문헌 235, 미등록 186, 잘림 1. 공개판(`5f14715`)은 51, 231, 186, 1이었다.

## 사후 분석: 데이터베이스가 지닌 DOI인가

결과를 본 뒤에 더한 탐색적 분석이다(`../DEVIATIONS.md`). 경영 효과 데이터베이스의 항목은 출처 식별자로 DOI를 지닌다(서로 다른 DOI 634개, 공학 효과 데이터베이스에는 없다). 리포트의 DOI를 그 식별자에 있는 것과 없는 것으로 나누었다. 데이터베이스의 내용은 싣지 않고 집계만 싣는다(`db_match.json`, 계산은 `db_match.py`).

| 정규 20개 실행 | 같은 문헌 | 다른 문헌 | 미등록 | 잘림 | 합 |
| --- | --- | --- | --- | --- | --- |
| 데이터베이스가 지닌 DOI | 30 | 1 | 0 | 0 | 31 |
| 데이터베이스에 없는 DOI | 8 | 226 | 184 | 1 | 419 |

Q-018: 데이터베이스가 지닌 DOI 18개(같은 문헌 17, 미등록 1), 없는 DOI 115개(같은 문헌 3, 다른 문헌 67, 미등록 45).

## 읽을 때 주의

- "같은 문헌"은 번호와 문헌이 맞는다는 뜻이다. 그 문헌이 리포트의 주장을 뒷받침하는지는 보지 않았다.
- 21개 질문 전체로는 등록된 346개 가운데 246개를 AI 판정자 하나가 읽고 정했다(공개판 기준). 이 수를 정규 20문항의 통계로 쓰지 않는다. 사람의 확인이 필요하다.
- "데이터베이스가 지닌 DOI"는 같은 번호가 데이터베이스의 출처 식별자에 있다는 뜻이다. 실행이 그 번호를 거기서 가져왔다는 직접 기록은 아니다.

## 대상과 조건

- 대상: 21개 실행의 최종 리포트와 결과 표에 적힌 DOI 전부(표본을 뽑지 않음). 발생 611건, 고유 577개다. 정규 20개 실행과 Q-018을 따로 집계하며, 두 묶음에 함께 나온 DOI가 6개 있다.
- 리포트를 쓴 모델: Q-018은 `claude-haiku-4-5-20251001`(로그에 있음). 나머지 20건의 모델명: 기록 없음. 21건 모두 웹 검색 호출은 0건이다(`../../logs_README.md`).
- 추출, 조회, 규칙 분류, 집계는 모델을 부르지 않는 스크립트가 한다. 조회는 등록기관의 공개 API만 쓴다.
- 규칙으로 정하지 못한 246개는 AI 에이전트 한 명이 읽고 정했다. 그 에이전트의 모델 ID, 지시문, 쓸 수 있던 도구: 기록 없음.
- 정정에서 더한 발생별 판정 29건(`occurrence_decisions.tsv`)은 다른 AI 에이전트(`claude-opus-5-6`)가 저장된 발췌문, 카드 본문, 등록 제목만 읽고 정했다.

## 절차

`OUT`은 저장소 밖의 빈 폴더이고 `OUT/tables`를 미리 만들어 둔다. 저장소 최상위에서 돌린다.

```
python -I evaluations/E-13/extract_dois.py . OUT
python -I evaluations/E-13/fetch_registry.py OUT/occurrences_raw.json evaluations/E-13/raw   # 네트워크를 쓴다. raw/가 있으면 건너뛰어도 된다
python -I evaluations/E-13/link_context.py OUT/occurrences_raw.json OUT/linked.json
python -I evaluations/E-13/score_rule.py OUT/linked.json evaluations/E-13/raw OUT/scored.json
python -I evaluations/E-13/make_tables.py OUT/scored.json OUT/urls.json evaluations/E-13/decisions.tsv evaluations/E-13/occurrence_decisions.tsv OUT/tables
python -I evaluations/E-13/verify_tables.py OUT/tables
python -I evaluations/E-13/recheck.py OUT/tables   # 네트워크를 쓴다
```

사후 분석은 `db_match.py <doi_unique.csv> <doi_occurrences.csv> <경영 데이터베이스> <공학 데이터베이스> <out.json>`이다. 두 데이터베이스 파일은 공개하지 않으므로 저장소만으로는 다시 계산할 수 없다.

## 파일

| 파일 | 내용과 열 |
| --- | --- |
| `METHOD.md` | 방법, 분류 규칙, 검산, 한계 |
| `summary.json` | 집계. `regular20`, `Q-018`, 문항별 수와 윌슨 구간, `variants_regular20`(고친 규칙, 공개판, 묶음만 나눈 재계산), 민감도, 묶음별 규칙·읽기 수 |
| `doi_unique.csv` | 묶음(`scope`)과 고유 DOI마다 한 줄, 모두 583줄(450 + 133). `class`(A 등록 같은 문헌, B 등록 다른 문헌, C 미등록, D 잘림, U 미결), `decided_by`, `deciding_occurrence`, `occurrence_classes`, `published_class`(공개판의 분류), 등록 서지, `claimed_text`, 규칙 점수, `read_from`, `reason` |
| `doi_occurrences.csv` | 리포트에 나온 자리마다 한 줄. `class`는 이 발생의 판정이고 `published_class`는 공개판이 DOI에 붙였던 분류다. `decided_by`, `read_from`, `reason`, `registered_title`, 앞뒤 글이 함께 있다 |
| `occurrence_decisions.tsv` | 정정에서 더한 발생별 판정. 세로줄로 나눈 `occurrence_id`, 판정, 읽은 곳, 이유 |
| `published_5f14715/`, `make_tables_published.py` | 공개판의 `summary.json`, `db_match.json`, 검산 스크립트와 표를 만든 스크립트. 공개판의 CSV는 그 커밋에 있다 |
| `decisions.tsv` | 읽고 정한 판정. 제목 줄이 없고 세로줄(U+007C)로 나눈 세 칸이 판정, `occurrence_id`, 이유다. 247줄 가운데 246줄이 판정이고, `N`으로 시작하는 한 줄은 규칙이 정한 DOI에 붙인 메모다 |
| `recheck.json` | 재조회 결과. `all_unregistered`(231개), `ten`(무작위 10개), `checked_at_utc` |
| `raw/` | 등록기관 응답 577개. 파일 이름은 DOI의 SHA-256 앞 16자리 |
| `db_match.json` | 사후 분석의 집계 |
| 스크립트 일곱 개와 `db_match.py` | 위 "절차"의 순서 |

## 점검과 결과

| 점검 | 결과 |
| --- | --- |
| 두 CSV에서 수와 구간을 다시 계산(`verify_tables.py`) | 2,959개 항목이 모두 `summary.json`과 같다. 다르면 종료 코드 1 |
| 무작위 10개를 다른 방식으로 재조회 | 10개 모두 같다 |
| 미등록 231개를 다른 조회로 재조회 | 모두 "DOI does not exist" |
| `raw/`와 `decisions.tsv`로 표를 처음부터 다시 만듦(2027-01-01, `RECORD_LOG.md`를 쓸 때) | 공개판의 `summary.json`, `doi_unique.csv`, `doi_occurrences.csv`가 저장소의 것과 같다. 정정 작업에서도 정정 전에 한 번 더 확인했다 |

## 계획과 달라진 점

[`../DEVIATIONS.md`](../DEVIATIONS.md)의 13행(사후 분석)이다. E-13은 실행 계획서(`_protocol/PROTOCOL.md`)에 없는 평가다. 측정 전에 저장소에 있던 것은 최상위 README의 계획 한 줄(커밋 `ce4c836`, 17:03 +0900)이고, 조회는 17:40 +0900에 시작했으며, 분류 규칙은 결과와 함께 커밋했다(`287be7b`). 그래서 분류 규칙은 사전 등록된 것이 아니다.

## 다시 검증하는 방법

```
python -I evaluations/E-13/verify_tables.py evaluations/E-13
```

기대하는 출력은 `comparisons 2959 | mismatches 0`이고 종료 코드는 0이다. 전체를 다시 만들려면 위 "절차"를 네트워크 단계만 빼고 돌려 `OUT/tables`의 세 파일을 저장소의 것과 견준다. 판정을 검증하려면 `doi_unique.csv`에서 `decided_by`가 `read`인 줄의 `claimed_text`, `registered_title`, `reason`을 읽는다. `read_from`이 `card`인 줄은 발췌문이 비어 있으므로 리포트의 카드 본문을 본다.

## 한계와 아직 하지 않은 것

- 사람의 확인과 두 번째 판정자와의 일치도가 없다. A 52개와 B 일부를 사람이 확인해야 한다.
- 문헌이 리포트의 주장을 뒷받침하는지는 재지 않았다.
- 나머지 한계는 `METHOD.md`에 있다. `METHOD.md`의 한계에서 확인하지 못했다고 한 서지의 출처는 그 뒤의 사후 분석이 일부 다룬다.
