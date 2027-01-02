# 평가 실행 기록 수집 도구

Python 3 표준 라이브러리만 쓴다. 세션 기록의 원본(JSONL)에는 서버 지침과 로컬 경로가 들어 있으므로 저장소에 올리지 않는다. 올리는 것은 수집기가 만든 폴더뿐이다.

## 쓰는 순서

```
bash tools/eval_snapshot.sh <이름> <세션 ID>          # 원본을 로컬로 복사 (EVAL_SESSIONS로 위치 지정)
python -I tools/eval_collect.py <세션 폴더> <출력 폴더> --question Q-004 --condition A [--repeat 2] [--attempt 1] [--status-file f] [--report-file f] [--input-file f] [--replay-file f] [--replay-agent 이름] [--by-run]
bash tools/eval_collect_all.sh <목록 파일> <출력 루트> [<입력 폴더>]
python -I tools/eval_eligibility.py table ...         # 실행별 적격표
python -I tools/eval_privacy_check.py <출력 루트> <세션 루트>  # 올리기 전 점검
bash tools/ab_update.sh <작업 폴더> <재생 목록의 기준 폴더> ['q003|q013']  # 위 과정과 심사 자료 만들기를 차례로
```

- 목록 파일의 줄은 `세션 폴더|문항|조건|회차|재생 파일|시도|재생 작업자`다. `ab_attempts.tsv`에서 `eval_eligibility.py list`로 만든다. 관문이 쓰는 `registry.txt`는 열이 달라서 그대로 넣지 않는다.
- 일괄 수집과 `--by-run`의 출력 폴더는 `<문항>_<조건>_r<회차>_a<시도>_<실행 번호>`다. 한 폴더에는 실행 하나만 담는다. 다시 돌리면 폴더 전체를 새로 만들고, 다른 실행이 든 폴더에는 쓰지 않는다.
- 일괄 수집의 종료 코드: 0 정상, 3 목록 파일 없음, 4 목록이 빔, 5 기록·입력·재생 파일이 없는 줄이 있음, 1과 2는 그 밖의 오류. 공개 점검은 걸리면 1, 점검할 파일이나 견줄 기록이 없으면 2다.
- 끝나지 않은 실행도 그때까지의 기록으로 처리하고 `completion`에 까닭을 적는다. 시각은 모두 UTC다.
- 재생 관문은 `replay_gate.sh <작업자> <문항> <조건> <회차 또는 -> <재생 목록> <실행 번호>`다. 통과 0, 불합격 1, 그 밖의 오류 2와 3이다.
- 회귀 시험: `python -I tests/ab/run.py`. 고치기 전 도구가 걸리는지는 `python -I tests/ab/run.py before`로 본다.

## run.json

| 항목 | 뜻 |
| --- | --- |
| `question`, `condition`, `repeat`, `run_id` | 문항, 조건, 회차, 서버 실행 번호 |
| `depth_profile`, `question_text`, `constraints_text` | 시작할 때 넣은 깊이, 질의, 제약(빈 값이면 넣지 않음) |
| `started_at`, `ended_at` | 실행 시작 호출의 시각, 기록에 남은 마지막 시각 |
| `completion`, `looks_complete` | 서버의 완료 응답이 있고, 낸 주문이 모두 받아들여졌거나 실패로 확정됐고, 응답 없는 제출이 없고, 실행 번호가 하나일 때만 true. 아니면 `why_not`에 까닭을 적는다 |
| `attempt`, `folder`, `other_runs` | 시도 번호, 폴더 이름, 같은 세션에서 나온 다른 실행(집계에 넣지 않음) |
| `memory_index` | 작업자에게 자동으로 붙은 기억 목록의 유무와 글자 수의 최소·최대. 내용은 적지 않는다 |
| `models` | 기대한 모델, 모델 ID별 응답 수(같은 응답의 여러 줄은 한 번만 셈), 기대한 모델만 썼는지. 역할별 판정은 `compliance.json`의 `models`다 |
| `lead`, `helpers[]` | 이끄는 세션과 작업자별 모델, 출력 토큰, 도구 호출 수. 작업자는 이름, 종류, 띄운 회차, 끝났는지, 받아들여진 답과 되돌아온 답의 수도 적는다 |
| `helper_count`, `spawn_rounds[]` | 작업자 수, 회차마다 띄운 시각과 수 |
| `tools_total`, `output_tokens_total` | 전체 합 |
| `orders` | 주문 단위: 나간 수, 한 번이라도 답한 수, 받아들여진 수, 되돌아온 적이 있는 수, 실패, 열린 수 |
| `submissions` | 제출 단위: 호출 수, 답 수, 결과별 수, 읽은 방식별 수(`by_parse`) |
| `anomalies` | 그대로 읽지 못한 답, 서버와 센 수가 다른 제출, 두 번 이상 되돌아온 주문, 실패한 주문, 단계 이름이 없는 주문, 답 없이 끝난 작업자, 깨진 기록 줄 |
| `notes`, `redactions` | 수집 중 메모, 지운 값의 종류별 수 |

## orders.csv, answers_history.csv, answers/

- `orders.csv`는 주문마다 한 줄이다: `order_id`, `stage`, `helper`, `submitted_at`, `outcome`, `answer_chars`, `times_returned`, `issued_at`. 받아들여진 답이 있으면 그 답을, 없으면 마지막 제출을 적는다. 답이 없으면 `not_answered`다.
- `answers_history.csv`는 제출한 답마다 한 줄이다. `parse`는 읽은 방식이다: `strict`(그대로 읽힘), `raw_decode`(뒤에 붙은 글자를 무시), `repaired`(빠지거나 남는 괄호를 바로잡음), `failed`(읽지 못함). `repair`는 `repaired`일 때 어긋난 자리다: `outside`는 답 바깥이라 답은 쓴 그대로이고, `inside`는 답 안쪽의 괄호를 맞췄다는 뜻이다.
- `outcome`: `accepted`, `returned`(고치라고 되돌아옴), `failed`(서버가 포기), `not_used`(이미 답한 주문), `not_recognised`(괄호가 어긋나 서버가 이 답을 읽지 못함), `accepted_unconfirmed`(서버가 센 수와 달라 확정하지 못함. 답은 `unconfirmed/`에 따로 두고 어떤 집계와 대조에도 쓰지 않음), `unknown_order`, `no_result`(응답 전에 기록이 끝남), `error`.
- `confirmed_by`는 받아들여졌다고 본 근거다: `reply`(제출의 회신), `orders still wanted`와 `taken later`(서버가 아직 원하는 주문과 뒤에 받은 답으로 좁힘), `later reply`(뒤의 회신이 이미 답이 있다고 함), `later order`. 마지막 것은 제출의 회신만으로 확정하지 못했거나 회신이 기록에 없는 발상 답에 쓴다. 서버가 그 제출보다 뒤에 낸 묶기 주문에 그 답의 아이디어가 하나도 빠짐없이 글 전체로 실려 있고, 같은 글을 낸 다른 주문이 없을 때만 확정한다.
- `answers/<주문 번호>.json`은 마지막으로 받아들여진 답이다. `repair`가 `inside`인 답은 서버의 복원과 안쪽 구조가 다를 수 있다. 끝내 읽지 못하면 원문을 `_unparsed_text`에 둔다.

## summary.json (받아들여진 답에서만 셈)

| 항목 | 세는 법 |
| --- | --- |
| `problems` | 문제 재정의의 `problems` 수, 분류별 수, `resource_analyses`는 자원 분석 답의 수 |
| `resources` | `resource_catalog`의 `depth`별 수(0, 1, 2, 그 밖) |
| `scopes` | `problem_sets[].scopes[]`의 수, 원래 문제 세트에 든 수, `scope_level`별 수, 깊이 2 자원을 인용한 수, 목록에 없는 자원 인용 수, 고른 범위 수 |
| `expansion` | 분석한 범위, 국소 문제(원래 쌍은 `is_original_ifr`가 true), 더한 쌍, `trade_offs`, `paradoxs`, 자원 대응, 더한 자원 |
| `function_analysis`, `contradiction_classification` | 구성요소, 기능, 트리밍 후보, 기술적·물리적 모순 분류 답 수, 분리 선택 수 |
| `raw_ideas` | 발상 단계마다 `ideas`, `applications`, `solutions`의 원소 수. 글이 빈 원소는 서버가 번호를 매기지 않고 세지 않으므로 `elements_without_text`에 따로 적는다 |
| `merging` | 1차 묶음(`groups`, 그 안의 `variants`가 항목 하나), 다룬 원 아이디어, 검토 단계 수와 단계별 `families` 수. 묶은 뒤의 개수는 세 이름으로 나눈다. `families_final_level`은 마지막 검토 단계의 묶음 수, `ids_offered_for_selection`은 연구할 해법을 고를 때 서버가 내놓은 해법 번호의 수, `closing_line_unique_solutions`는 완료 응답의 마지막 줄에 적힌 수다. 서버는 이미 쓰인 항목만 든 묶음을 버리고 묶이지 않은 항목을 더하므로 셋이 다를 수 있다 |
| `solutions_selected_for_research` | 연구할 해법으로 고른 수 |
| `later_stages` | 다른 분야 사례, 과학효과, 심층 연구, 검토 판정, 핵심 해법, 실현 가치가 높은 아이디어, 특허 방향의 수 |
| `all_stages` | 모든 단계의 답 수와 맨 바깥 목록 항목의 길이 합 |

## compliance.json

- `completion`: 위의 완료 조건.
- `settings`: 깊이 standard, 분야 생략, `subagents`와 `restart`가 계획과 같은지.
- `models`: 이끄는 세션과 생성 작업자는 `claude-haiku-4-5-20251001`이어야 한다. `claude-sonnet-5-6`은 등록된 재생 작업자가 재생 목록의 답만 글자 그대로 내고 정해진 두 도구만 썼을 때만 허용한다.
- `helper_tools`: 허용한 다섯 도구 밖의 호출(도구별, 작업자별). 서버 도구와 MCP 전용 블록도 센다.
- `input`: 시작할 때 넣은 질의와 제약이 평가 입력 파일의 `question`, `fixed`와 글자까지 같은지.
- `depth_2_off`: C와 D에서 자원 목록이 비지 않고, 모든 깊이가 정수 0이나 1이고, 부모와 범위가 가리키는 자원이 목록에 있고, 필요한 분석이 모두 있어야 `pass`.
- `one_local_problem_per_scope`: B와 D에서 고른 범위마다 답이 있고 원래 쌍이 정확히 하나이고, 더한 쌍, 겹친 번호, 더한 쌍에서 나온 주문이 없어야 `pass`.
- `replay`: 재생 목록과 단계와 이름이 같은 주문의 확정된 답이 목록의 답과 객체로서 같은지(키 순서는 무시), 재생한 단계에 목록 밖의 주문이 있는지.
- `verdict`: `pass`, `violation`, `no data yet`, `no input file`, `not applicable`(조건에 해당하지 않음. 수는 참고용).

## 싣지 않는 것

서버 지침과 고치라는 안내의 글, 파일 경로와 로컬 주소, 계정 이름, 전자우편, 세션 ID, 연결 식별자. 서버 응답에서는 주문 번호, 단계 이름, 결과만 쓴다. 단, `--status-file`과 `--report-file`로 준 글은 위의 값만 지우고 나머지는 그대로 싣는다.
