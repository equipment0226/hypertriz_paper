# 심사와 분석 도구

대조 실험의 해법을 출처를 가리고 심사해 실행별 유용 원리 수를 세고, 계획서 8절의 분석을 낸다. Python 3 표준 라이브러리만 쓴다. 심사 모델을 부르는 코드는 없다. 심사 세션이 `judge/`와 `group/`의 자료를 읽고, 그 답을 글자 그대로 `verdicts/`와 `groups/`에 저장한다.

## 쓰는 순서

```
python -I verify_baseline.py <단일 호출 세션 폴더> <입력 폴더> <기준선 폴더>
python -I build_all.py settings.json [--only Q-004]   # 실행이 끝날 때마다, 심사 답이 모일 때마다 다시 돌린다
python -I check_verdicts.py <작업 목록>               # 답이 빠졌거나 무효인 묶음
python -I audit_judges.py <심사 세션 사본> <작업 목록> <출력.csv>
python -I selftest.py <시험 폴더> A=<solutions.jsonl> [B=... D=...] [--prompts <지시문 폴더>]
```

`build_all.py`는 적격표(`eligibility.csv`)에서 선택되고 적격인 실행만 쓴다. 설정 파일의 `sources`가 문항마다 섞을 출처를 정하고, `optional`에 든 A 반복은 없어도 문항을 보류하지 않는다. 나머지 출처가 하나라도 없으면 그 문항은 `held.csv`에 까닭과 함께 남고 묶음을 만들지 않는다. 일부 출처만 섞은 자료는 만들지 않는다.

묶음이 기대는 모든 파일(질의와 제약, 원 아이디어, 해법, 실행 기록, 보여 주는 글, 키 대응, 지시문, 묶음)은 `work/<문항>/v<n>/`에 사본으로 두고 해시를 `private/lock.json`에 적는다. 입력이 바뀌면 `v<n+1>`을 새로 만들고 앞 버전은 그대로 둔다. 잠근 파일이 바뀌면 종료 코드 3이다. 합친 답이 나중에 바뀌면 분석이 멈춘다.

답은 묶음 번호와 키와 값이 모두 맞아야 한 벌로 인정한다. 처음 답이 유효하면 그것을 쓰고, 무효일 때만 재시도를 쓴다. 쓴 파일은 `private/accepted.csv`에 적는다. 원리 묶기는 세 회차가 모두 유효해야 그 문항을 분석에 넣는다.

늦게 풀린 문항은 먼저 심사에 들어간 폴더를 건드리지 않고 따로 만든다. 설정 파일을 하나 더 두고(`settings_add1.json`, `out`과 `questions`만 다름) `build_all.py`를 그 파일로 돌린다. 한 문항은 한 폴더에만 둔다. 심사가 끝나면 `python -I join_parts.py <출력 폴더> <폴더> <폴더> --exclusions exclusions.json`으로 모든 문항을 한 번에 분석한다.

원 아이디어마다 행방 하나를 `solutions.jsonl.coverage.csv`에 적는다: `merged`(묶인 해법에 들어감), `not grouped`(1차 묶음 밖에서 해법이 됨), `excluded in grouping`(묶기 답이 제외했고 뒤의 검토 목록에도 없음), `several`, `missing`. 마지막 둘이 하나라도 있으면 그 문항을 보류한다. `solutions.jsonl.offered.csv`는 해법마다 서버가 연구 후보로 내놓았는지를 적는다. 모든 아이디어가 묶기에서 미배정이거나 내용 부족으로 제외된 해법은 서버가 내놓지 않는다.

`manifest.json`은 `build_all.py`가 쓴다. 문항마다 `input`, `sources`, `solutions`, `runs`, `tokens`, `verification`(단일 호출 검증표)의 경로를 담는다. 단일 호출은 검증표에서 통과했고 해법 파일의 해시가 표와 같을 때만 쓴다.

`batch_manifest.csv`는 묶음마다 한 줄이다: `kind`(judge 또는 group), `question`, `round`, `batch`, `items`(해법 수), `seed`, `prompt_sha256`(지시문), `batch_sha256`(묶음 파일), `file_unchanged`(지금 파일의 해시가 같은지).

## 파일

| 파일 | 하는 일 |
| --- | --- |
| `build_refs.py` | 세션 기록에서 병합 검토가 본 항목(E 번호)이 어느 1차 묶음인지 읽어 번호만 적는다. 원 아이디어 번호(U 번호)의 규칙도 실행마다 다시 확인한다. 서버 지침의 글은 옮기지 않는다. 검토 주문이 둘 이상인 실행에는 꼭 필요하다 |
| `extract_solutions.py` | 병합 검토를 마친 고유 해법마다 한 줄. 검토가 없거나 번호를 풀 수 없으면 1차 묶음을 쓰고 `merge_stage`에 `first_stage_group`이라고 적는다 |
| `extract_baseline.py` | 단일 호출의 답을 번호 매긴 방안으로 나눈다. 못 나눈 답은 `answers.csv`의 `problems`에 적고 원문을 따로 둔다 |
| `verify_baseline.py` | 단일 호출의 답마다 모델, 읽은 파일, 입력 글의 해시, 쓴 도구를 확인하고 문항마다 한 파일로 둔다 |
| `stage_tokens.py` | 실행의 출력 토큰을 단계별로 나눈다 |
| `build_all.py` | 위 과정을 한 번에 돌린다 |
| `check_verdicts.py` | 작업 목록에서 답이 없거나 형식이 틀린 묶음을 찾는다. 판정 내용은 보여 주지 않는다 |
| `audit_judges.py` | 심사가 끝난 뒤 세션 기록에서 심사자마다 모델, 쓴 도구, 읽고 쓴 파일이 맡긴 묶음과 답 파일뿐인지, 이끄는 세션이 묶음이나 답을 열었는지 확인한다 |
| `latex_tables.py` | 비교마다 CSV와 LaTeX 배열. 값이 없는 배치도 만든다 |
| `make_batches.py` | 한 문항의 해법을 모두 섞어 출처 표시를 지우고 25개 이하의 묶음을 회차마다 다른 순서로 만든다 |
| `judge_lib.py` | 함께 쓰는 규칙: 실행 적격, 예외, 병합 대응, 답 검증, 해시 잠금 |
| `exclusions.json` | 실행 번호에 묶은 예외와 허용 범위 |
| `join_parts.py` | 폴더를 나누어 심사한 문항을 모아 한 번에 분석한다 |
| `not_offered.py` | 사후 민감도 분석. 서버가 사용자에게 내놓지 않는 해법을 빼고 실행별 유용 원리 수와 대비를 다시 센다. 판정과 원리 묶기는 본 분석의 것을 쓴다 |
| `merge_verdicts.py` | 세 회차를 합쳐 다수결을 내고 출처를 붙인다. 읽지 못한 판정이 있으면 `missing.csv`에 적고 종료 코드 2로 끝난다. 다 읽히면 유용 해법의 원리 묶기 자료를 만든다 |
| `analyze.py`, `stats.py` | 계획서 8절의 분석. CSV 표와 `report.md`. 계획한 집계, 더한 쌍에서만 나온 해법을 뺀 집계, 예외가 있는 문항을 뺀 집계를 나란히 낸다. 보조 통계도 적격 실행만 쓰고 쓴 실행을 적는다 |
| `../../AB/_judging/` | 심사 계획서, 심사와 묶기 지시문, 심사 에이전트 정의, 제외 목록 |
| `selftest.py` | 모의 판정으로 전체를 돌려, 심어 둔 답을 표가 그대로 돌려주는지 확인한다. 실제 심사 결과가 아니다 |

## 해법 기록의 항목

| 항목 | 뜻 |
| --- | --- |
| `solution_id` | 서버가 붙인 해법 번호. 대표 아이디어의 국소 문제 줄 + `-U` + 순번 |
| `title`, `principle`, `mechanism` | 대표 항목의 이름, 병합 검토가 적은 원리, 1차 묶음의 인과 경로. 묶이지 않고 남은 아이디어는 `mechanism`이 비고, 검토가 언급하지 않은 해법은 `principle`이 빈다 |
| `implementation` | 대표 항목의 첫 원 아이디어의 글 |
| `tracks`, `rows` | 병합된 원 아이디어의 발상 트랙별 수, 국소 문제 줄과 종류(`original`, `added`) |
| `origin` | 원래 쌍에서만, 더한 쌍에서만, 둘 다. `origin_ideation`은 범위마다 한 번 도는 "알려진 해법 모으기"를 뺀 값 |
| `raw_idea_count`, `raw_refs`, `versions` | 병합된 원 아이디어 수와 번호, 같은 원리 안에 남겨 둔 버전들 |
| `selected_for_research`, `later` | 후단 연구 대상인지, 후단에서 더해진 글. 심사 자료에는 넣지 않는다 |

## 공개할 때

`work/<문항>/private/`에는 해법의 출처가 들어 있다. 심사가 끝나기 전에는 심사 세션이 읽을 수 있는 곳에 두지 않고, 끝난 뒤에 함께 공개한다. 세션 기록의 원본은 올리지 않는다.
