# 평가 실행 기록 수집 도구

대조 실험([`../AB/README.md`](../AB/README.md))의 세션 기록에서 공개할 실행 기록을 뽑고, 조건을 지켰는지 점검하고, 재생 목록을 만든다. 논문의 연구 질문 2(확장의 값)와 4(비용과 쓰임)에 쓰는 수치의 바탕이다. 절 번호는 본문 확정 뒤 기재.

**지금 상태: 도구만 있다. 이 도구로 뽑은 실행 기록(`../runs/`)은 아직 저장소에 없다.**

Python 3 표준 라이브러리만 쓴다. 세션 기록의 원본(JSONL)에는 서버 지침과 로컬 경로가 들어 있으므로 저장소에 올리지 않는다. 올리는 것은 수집기가 만든 폴더뿐이다.

## 쓰는 순서

```
bash tools/eval_snapshot.sh <이름> <세션 ID>          # 원본을 로컬로 복사 (EVAL_SESSIONS로 위치 지정)
python -I tools/eval_collect.py <세션 폴더> <출력 폴더> --question Q-004 --condition A [--repeat 2] [--status-file f] [--report-file f] [--input-file f] [--replay-file f]
bash tools/eval_collect_all.sh <목록 파일> <출력 루트>  # 줄마다 "세션 폴더|문항|조건|회차|재생 파일"(뒤의 둘은 생략 가능)
python -I tools/eval_privacy_check.py <출력 루트> <세션 루트>  # 올리기 전 점검. 걸리면 종료 코드 1
```

`eval_collect_all.sh`는 세션 폴더에 `status.txt`, `report.md`가 있으면 함께 넘긴다. 출력 폴더 이름은 `<문항>_<조건>[_r2]`다. 다시 돌리면 `answers/`를 지우고 새로 만든다. 끝나지 않은 실행도 그때까지의 기록으로 처리한다. 시각은 모두 UTC다.

## run.json

| 항목 | 뜻 |
| --- | --- |
| `question`, `condition`, `repeat`, `run_id` | 문항, 조건, 회차, 서버 실행 번호 |
| `depth_profile`, `question_text`, `constraints_text` | 시작할 때 넣은 깊이, 질의, 제약(빈 값이면 넣지 않음) |
| `started_at`, `ended_at` | 실행 시작 호출의 시각, 기록에 남은 마지막 시각 |
| `looks_complete` | 추정값. 핵심 요약, 특허 방향, 예상 질문과 답이 모두 받아들여졌고 열린 주문이 없으면 true. 확정은 `status.txt`로 한다 |
| `models` | 기대한 모델, 모델 ID별 응답 수(같은 응답의 여러 줄은 한 번만 셈), 기대한 모델만 썼는지 |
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
- `outcome`: `accepted`, `returned`(고치라고 되돌아옴), `failed`(서버가 포기), `not_used`(이미 답한 주문), `not_recognised`(괄호가 어긋나 서버가 이 답을 읽지 못함), `accepted_unconfirmed`(서버가 센 수와 달라 확정하지 못함), `unknown_order`, `no_result`(응답 전에 기록이 끝남), `error`.
- `answers/<주문 번호>.json`은 마지막으로 받아들여진 답이다. `repair`가 `inside`인 답은 서버의 복원과 안쪽 구조가 다를 수 있다. 끝내 읽지 못하면 원문을 `_unparsed_text`에 둔다.

## summary.json (받아들여진 답에서만 셈)

| 항목 | 세는 법 |
| --- | --- |
| `problems` | 문제 재정의의 `problems` 수, 분류별 수, `resource_analyses`는 자원 분석 답의 수 |
| `resources` | `resource_catalog`의 `depth`별 수(0, 1, 2, 그 밖) |
| `scopes` | `problem_sets[].scopes[]`의 수, 원래 문제 세트에 든 수, `scope_level`별 수, 깊이 2 자원을 인용한 수, 목록에 없는 자원 인용 수, 고른 범위 수 |
| `expansion` | 분석한 범위, 국소 문제(원래 쌍은 `is_original_ifr`가 true), 더한 쌍, `trade_offs`, `paradoxs`, 자원 대응, 더한 자원 |
| `function_analysis`, `contradiction_classification` | 구성요소, 기능, 트리밍 후보, 기술적·물리적 모순 분류 답 수, 분리 선택 수 |
| `raw_ideas` | 발상 단계마다 `ideas`, `applications`, `solutions`의 원소 수 |
| `merging` | 1차 묶음(`groups`, 그 안의 `variants`가 항목 하나), 다룬 원 아이디어, 2차 검토의 `families`. 고유 해법은 `families` 수, 버전은 대표와 `options`의 합. 검토 답이 없으면 null |
| `solutions_selected_for_research` | 연구할 해법으로 고른 수 |
| `later_stages` | 다른 분야 사례, 과학효과, 심층 연구, 검토 판정, 핵심 해법, 실현 가치가 높은 아이디어, 특허 방향의 수 |
| `all_stages` | 모든 단계의 답 수와 맨 바깥 목록 항목의 길이 합 |

## compliance.json

- `depth_2_off`: 깊이 2 자원 수, 깊이를 알 수 없는 자원 수, 깊이 2 자원을 인용한 범위 수. C와 D에서 모두 0이어야 `pass`.
- `one_local_problem_per_scope`: 국소 문제가 둘 이상인 범위와 그 수, 더한 쌍에 쓰인 주문 수(`orders_spent_on_added_pairs`). B와 D에서 어긴 범위가 0이어야 `pass`.
- `helper_tools`: 허용한 다섯 도구 밖의 호출(도구별, 작업자별).
- `input`: 시작할 때 넣은 질의와 제약이 평가 입력 파일의 `question`, `fixed`와 글자까지 같은지. 파일을 주지 않으면 세션 루트 옆의 `<문항>_input.json`을 찾는다.
- `replay`: `--replay-file`을 줬을 때만 있다. 단계와 이름(주문 번호의 `~` 앞)이 같은 주문의 마지막으로 받아들여진 답이 재생 파일의 답과 객체로서 같은지(키 순서는 무시) 주문별로 적는다. 같은 이름의 주문이 여럿이면 모두 같아야 true다.
- `verdict`: `pass`, `violation`, `no data yet`, `no input file`, `not applicable`(조건에 해당하지 않음. 수는 참고용).

## 싣지 않는 것

서버 지침과 고치라는 안내의 글, 파일 경로와 로컬 주소, 계정 이름, 전자우편, 세션 ID, 연결 식별자. 서버 응답에서는 주문 번호, 단계 이름, 결과만 쓴다. 단, `--status-file`과 `--report-file`로 준 글은 위의 값만 지우고 나머지는 그대로 싣는다.

## 재생 목록과 관문

같은 문항의 실행들이 앞 단계의 답을 공유하게 하는 도구다. 설계는 [`../_protocol/AMENDMENT-01.md`](../_protocol/AMENDMENT-01.md)에 있다.

```
python -I tools/make_replay.py <stage1|analysis> <출처 실행의 수집 폴더> <작업자 이름> <a|b|c|d> <작업자 정의 폴더> <재생 목록 json> [<조건 A의 수집 폴더>]
bash tools/replay_gate.sh <재생 작업자 이름> <문항> <조건> <회차 또는 -> <재생 목록 json>
```

- `make_replay.py`: `stage1`은 문제 재정의까지, `analysis`는 문제 확장 분석까지의 답을 재생 목록으로 만든다. `analysis`에서는 원래의 문제와 IFR 쌍이 아닌 국소 문제를 지운다. 서버가 받아들인 답만 쓴다. 안쪽 괄호를 고쳐 읽은 답은 `REPLAY_ALLOW_INSIDE`에 주문 번호를 적어야만 쓴다. 끝에 지운 국소 문제의 수와 목록의 SHA-256 앞 16자리를 낸다.
- 재생 목록의 항목: `question`, `source_condition`, `source_run`, `kind`, `removed_added_local_problems`, `stop_after`, `entries`(`stage`, `label`, `answer`).
- `replay_gate.sh`: 재생 작업자가 끝난 바로 뒤에 돌린다. 재생한 답이 모두 같으면 `GATE PASS n/n`, 아니면 `GATE FAIL`과 다른 항목의 이름을 낸다. 로컬 세션 기록이 있어야 하며 환경 변수 `EVAL_SCRATCH`, `EVAL_ROOT`, `EVAL_PROJECT_DIR`을 쓴다.

## 평가별 도구

| 폴더 | 쓰는 평가 |
| --- | --- |
| [`ma/`](ma/README.md) | MA-01 ~ MA-06 |
| [`judge/`](judge/README.md) | 대조 실험의 심사와 분석. `audit_judges.py`는 MA의 심사자 감사에도 쓴다 |

## 점검과 결과

- 공개 전 점검은 `eval_privacy_check.py`다. 걸린 것이 있으면 종료 코드 1이다. 지금 저장소에서는 점검 스크립트 자신의 정규식, 셸 스크립트의 폴더 변수, E-13 자료에 있는 논문 저자의 성이 걸린다. 계정 이름 규칙은 점검하는 컴퓨터의 계정 이름을 쓰므로 컴퓨터마다 결과가 다를 수 있다.
- 수집기와 관문을 시험한 기록: 기록 없음.

## 계획과 달라진 점

[`../DEVIATIONS.md`](../DEVIATIONS.md)의 1행(저장 위치), 5행과 7~9행(재생 규칙), 10행(고쳐 읽은 답), 14~15행(재생 관문)이다.

## 다시 검증하는 방법

세션 기록의 원본은 공개하지 않으므로 수집 단계는 저장소만으로 다시 돌릴 수 없다. 실행 기록이 올라오면 `orders.csv`와 `answers/`에서 `summary.json`의 수를 다시 세고, `replay.json`의 답을 `answers/`의 같은 단계와 표지의 답과 견주어 `compliance.json`의 `replay`를 확인한다.

## 한계와 아직 하지 않은 것

- 실행 기록이 없어 이 도구의 출력을 저장소에서 확인할 수 없다.
- `eval_collect.py`의 첫머리가 가리키는 `EVAL_COLLECT_README.md`는 이 파일이다.
