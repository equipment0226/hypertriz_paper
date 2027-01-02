# 평가 기록 일지

평가 기록을 저장소에 올릴 때마다 **무슨 평가를 어떻게 했는지**를 커밋 단위로 적는다. 이 저장소만 가진 사람이 평가를 하나씩 교차 검증할 수 있게 하려는 것이다.

- **규칙: 앞으로 평가 기록을 올릴 때마다(push) 이 파일의 맨 아래에 항목을 더한다.** 항목이 없는 평가 기록은 올리지 않는다.
- 항목의 칸은 여섯이다: 평가 번호, 더한 것, 만든 방법, 점검과 결과, 방법이 적힌 곳, 다시 검증하는 방법.
- 저장소에서 확인되는 것만 적는다. 저장소에 남아 있지 않은 것은 `기록 없음`이라고 적고, 그 단계를 실행한 사람이 채운다. 짐작으로 채우지 않는다.
- 시각은 git의 작성 시각(한국 시간, +0900)이다. 커밋한 시각이지 실행한 시각이 아니다.
- "이 일지를 쓸 때 다시 확인함"은 2027-01-01에 커밋 `10b29eb`의 파일로 명령을 다시 돌려 본 결과다(Python 3.15.3, 네트워크를 쓰지 않음, 돌린 모델은 `claude-opus-5-6`). 그 커밋을 만들 때의 점검 기록과 구별해 적는다.
- "작성 도구"는 커밋 메시지의 공동 작성자 줄에 적힌 이름이다. 평가에 쓴 생성 모델이나 심사 모델이 아니다.
- 명령의 `REPO`는 저장소 폴더, `OUT`은 저장소 밖의 빈 폴더다. 명령은 저장소 최상위에서 돌린다.

## 지금까지의 상태

| 평가 | 기록 상태(커밋 `10b29eb` 기준) | 결과 |
| --- | --- | --- |
| E-13 | 측정과 표까지 저장소에 있다 | 있음(`E-13/README.md`). 사람의 확인은 아직 없다 |
| MA-01 ~ MA-06 | 계획, 표본 번호, 묶음의 해시, 지시문, 스크립트를 고정했다. 심사는 진행 중이다 | 아직 없음 |
| AB-01, AB-02, AB-03, AB-07, AB-13 | 여섯 문항의 실행, 심사, 분석이 끝났다(27번 항목). 실행 기록 35건이 `runs/`에 있다(28번 항목). 이 줄만 28번 항목 시점에 고쳤다 | 있음(`AB/_judging/all/analysis/`). AI 심사의 예비 결과이고 사람의 확인은 아직 없다 |
| CT-01 | 9문항의 부분 참고값이 `CT-01/partial/`에 있다(29번 항목). 20문항 측정은 하지 않았다. 이 줄은 29번 항목에서 더했다 | 있음(부분 참고). 운영 서버의 비용이 아니고 통제한 조건의 시간이 아니다 |
| JR-01 | 일치도를 내는 방법만 MA와 AB의 계획서에 있다. 폴더는 아직 없다 | 아직 없음 |
| E-04 | AI 예비 판정 통합 문서가 있다(커밋 `20cf295`) | 예비 결과만 있음. 상태는 `계획` 그대로다 |

---

## 1부. 평가의 바탕이 되는 자료

`evaluations/` 폴더가 생기기 전의 커밋이다. 아래 평가들이 이 자료를 입력으로 쓴다.

### 1. `506bfe9` 2027-01-01 09:50:36 / `726d6d1` 2027-01-01 10:11:14

- **평가 번호**: 없음(MA, E-13, E-04의 입력).
- **더한 것**: `506bfe9`는 21문항의 결과 표(`Q-NNN/Q-NNN_ideas.xlsx`)와 리포트(`Q-NNN/Q-NNN_totalreport.html`), 평가셋(`total evalset.xlsx`)이다. `726d6d1`은 결과 표 21개를 바꾸었다.
- **만든 방법**: 운영 서버에서 21문항을 실행한 결과다(`logs_README.md`). Q-018의 모델은 `claude-haiku-4-5-20251001`, 웹 검색 꺼짐으로 로그에 남아 있다. 나머지 20건의 모델명과 웹 검색 설정: 기록 없음(서버 저장소에서 확인해야 한다고 `logs_README.md`에 적혀 있다). 결과 표를 바꾼 까닭과 만든 명령: 기록 없음.
- **점검과 결과**: 커밋할 때의 점검은 기록 없음. 로그와의 대조는 아래 2번에 있다.
- **방법이 적힌 곳**: `logs_README.md`, 평가셋의 `읽기안내` 시트.
- **다시 검증하는 방법**: `git show --stat 726d6d1`이 `21 files changed`를 낸다. 결과 표와 리포트의 개수는 MA의 추출 스크립트로 다시 센다(9번).

### 2. `f19e6ea` 2027-01-01 13:33:58 (병합 `d57efdd` 13:44:27), `4d26066` 14:04:28

- **평가 번호**: 없음(단계별 규모와 비용, MA의 입력). 작성 도구: Claude Fable 5.2(`f19e6ea`).
- **더한 것**: 문항마다 실행 로그(`Q-NNN/logs/`), 원 논문 PDF와 서지(`original_question_source.md`), 최상위의 `logs_index.csv`, `late_stage_index.csv`, `effect_search_summary.csv`, `evalset_source_check.csv`, `evalset_source_check.md`, `logs_README.md`. `4d26066`은 빠져 있던 Q-011의 PDF다.
- **만든 방법**: 서버 로그에서 받아 문항과 실행을 대응시켰다. 대응 규칙은 `logs_README.md`의 "문항과 실행을 대응시킨 방법"에 있다. 로그를 표로 바꾼 스크립트와 명령: 기록 없음.
- **점검과 결과**: 검토를 통과한 안의 수를 로그와 결과 표에서 맞췄다. 1,823건과 1,822건이고 Q-005만 1건 다르다. 결과 표의 아이디어 ID는 21문항 모두 그 실행의 검토 완료 기록에 있다. Q-011 PDF의 SHA-256은 `4d26066`의 커밋 메시지에 있다.
- **방법이 적힌 곳**: `logs_README.md`, `evalset_source_check.md`.
- **다시 검증하는 방법**: `sha256sum Q-011/original_question_Q011.pdf`를 `git show -s 4d26066`의 값과 견준다. 건수는 `logs_index.csv`의 `ideas_in_repo_sheet`와 `counts_match` 열로 본다.

### 3. `956331a` 2027-01-01 14:15:31 / `07163ee` 14:32:05 / `735df3e` 15:54:11

- **평가 번호**: E-04의 기준 자료.
- **더한 것**: `956331a`는 문항마다 논문 저자의 해결안 대조표(`Q-NNN/Q-NNN-original_ideas.xlsx`, 21개)다. 기존 203개 항목을 논문과 대응시키고 대안 19개를 더했으며, 합쳐져 있던 Q-016의 안 두 쌍을 다시 나누었다. `07163ee`는 확인한 224개 해결안을 평가셋에 맞춰 넣었다. `735df3e`는 출처 표기와 판본 메모를 고쳤다.
- **만든 방법**: 대조한 사람이나 모델, 절차의 명령: 기록 없음.
- **점검과 결과**: `735df3e`의 커밋 메시지에 "평가 문항, 실행 입력, 로그, 생성 결과, 점수는 그대로"라고 적혀 있다. 그 점검의 출력: 기록 없음.
- **방법이 적힌 곳**: 대조표의 `원문 해결안`(판정과 원문 위치), `평가셋 대조`, `문항과 출처` 시트. 평가셋의 `읽기안내` 시트.
- **다시 검증하는 방법**: 대조표의 `원문 위치` 열을 따라 논문 PDF를 연다. `git show --stat 735df3e`에 리포트(`Q-NNN_totalreport.html`), 결과 표(`Q-NNN_ideas.xlsx`), `Q-NNN/logs/`, 평가셋이 없어야 한다.

### 4. `20cf295` 2027-01-01 15:29:34

- **평가 번호**: E-04의 예비 판정.
- **더한 것**: 문항별 대조 문서 21개(`Q-NNN/Q-NNN_ideas_evaluation.xlsx`)와 통합 문서(`HyperTRIZ_21_ideas_evaluation.xlsx`).
- **만든 방법**: 논문 해결안 224개와 도구안 1,822개를 같은 문항 안에서 견주었다(20,855쌍). AI가 묶음 단위로 분류하고 일치, 혼동, 보류 쌍을 개별 근거로 덮어썼다. Q-032의 376쌍만 쌍마다 다시 보았다. 판정한 모델의 ID, 지시문, 스크립트와 명령: 기록 없음.
- **점검과 결과**: 통합 문서의 `읽는 법` 시트가 "AI 예비 평가이며 독립된 사람 평가와 일치도는 재지 않았다"고 밝힌다. 채택 원안 134개 가운데 핵심 일치 21개가 `평가 요약` 시트의 예비 값이다.
- **방법이 적힌 곳**: 통합 문서의 `읽는 법`, `자료 범위`, `차기 평가 제안` 시트.
- **다시 검증하는 방법**: 통합 문서의 `판정 결과`와 `매칭 근거` 시트에서 원안별 근거를 읽고 리포트의 같은 ID와 견준다. 스크립트로 다시 계산하는 방법: 기록 없음. MA 평가는 이 판정을 쓰지 않는다(`MA/INVENTORY.md`).

---

## 2부. `evaluations/`의 기록

### 5. `311271c` 2027-01-01 16:37:50

- **평가 번호**: 계획서(AB-01, AB-02, AB-03, AB-07, AB-13). 작성 도구: Claude Fable 5.2.
- **더한 것**: 실행 계획서(`_protocol/PROTOCOL.md`), 문항 표본(`sample.json`)과 추출 코드(`draw_sample.py`), 조건 A, B, C, D의 작업자 규칙과 단일 호출 작업자 규칙(`worker_rules/`), `evaluations/README.md`.
- **만든 방법**: 표본은 Q-018을 뺀 20문항을 최종 검토 아이디어 수로 아래 10개와 위 10개로 나누고 시드 20270101로 3개씩 뽑았다. 입력은 `Q-NNN/logs/idea_origin_stats.json`이다. 명령(코드의 인자로 읽은 것): `python -I evaluations/_protocol/draw_sample.py REPO [출력 파일]`. 계획서가 정한 생성 모델은 `claude-haiku-4-5-20251001`, 심사 모델은 Claude Sonnet 5.6이다.
- **점검과 결과**: 커밋할 때의 점검은 기록 없음. 이 일지를 쓸 때 다시 확인함: 표본을 다시 뽑은 파일이 `sample.json`과 같다.
- **방법이 적힌 곳**: `_protocol/PROTOCOL.md`, `_protocol/README.md`.
- **다시 검증하는 방법**: `python -I evaluations/_protocol/draw_sample.py . OUT/sample.json`의 결과를 `sample.json`과 견준다(실행 순서 Q-004, Q-001, Q-007, Q-003, Q-006, Q-013). `git diff 311271c HEAD -- evaluations/_protocol/PROTOCOL.md`는 아무것도 내지 않아야 한다.

### 6. `ce4c836` 2027-01-01 17:03:07

- **평가 번호**: 전체 목록(AB, MA, JR-01, E-13, E-04). 작성 도구: Claude Fable 5.2.
- **더한 것**: 최상위 `README.md`(평가와 논문 절의 대응표), `DEVIATIONS.md`(1~3행), `evaluations/README.md` 고침.
- **만든 방법**: 문서 작성. 실행이나 측정은 없다. 3행의 시범 실행(Q-030, `quick`)은 모델이 Haiku 4.5로 확인됐다고 적혀 있다. 그 실행의 번호와 기록 파일: 기록 없음.
- **점검과 결과**: 기록 없음.
- **방법이 적힌 곳**: `README.md` 2절, `DEVIATIONS.md`.
- **다시 검증하는 방법**: `git show ce4c836:README.md`에서 MA, JR-01, E-13의 상태가 모두 `계획`인 것을 본다. 이 평가들이 결과보다 먼저 목록에 올랐다는 근거다.

### 7. `c3784fc` 2027-01-01 17:23:55

- **평가 번호**: 계획서 변경 1(AB 전체), 도구. 작성 도구: Claude Fable 5.2.
- **더한 것**: `_protocol/AMENDMENT-01.md`(앞 단계를 공유하는 설계), `worker_rules/replay-template.md`, `tools/`의 수집 도구(`eval_collect.py`, `eval_collect_all.sh`, `eval_snapshot.sh`), 재생 목록 작성 도구(`make_replay.py`), 공개 전 점검(`eval_privacy_check.py`), `tools/README.md`. `DEVIATIONS.md` 4~5행.
- **만든 방법**: 계획서대로 독립으로 돌린 Q-004의 네 실행에서 문제를 나눈 수(A 2, B 3, C 2, D 1)와 규칙 위반(B는 범위 9개 가운데 4개, D는 4개 가운데 3개)을 보고 설계를 바꾸었다. 그 네 실행의 번호와 조건 준수 점검 파일: 기록 없음(`runs_unshared/`에 둔다고 적혀 있으나 아직 저장소에 없다). 도구의 명령은 `tools/README.md`에 있다.
- **점검과 결과**: 어떤 해법도 심사하기 전에 바꾸었다고 `AMENDMENT-01.md`에 적혀 있다. 도구를 시험한 기록: 기록 없음.
- **방법이 적힌 곳**: `_protocol/AMENDMENT-01.md`, `tools/README.md`.
- **다시 검증하는 방법**: 위 수치는 `runs_unshared/`가 올라온 뒤 `compliance.json`으로 확인한다. 지금은 저장소만으로 확인할 수 없다.

### 8. `35a887d` 2027-01-01 17:33:09

- **평가 번호**: AB-13(입력 방식), AB의 재생 절차. 작성 도구: Claude Fable 5.2.
- **더한 것**: 파일을 한 번 읽고 답하는 단일 호출 작업자 규칙(`worker_rules/baseline-h45r.md`), `make_replay.py`에 재생을 마치면 끝내는 규칙 한 줄. `DEVIATIONS.md` 6~7행.
- **만든 방법**: 단일 호출의 지시문 파일은 평가셋에서 스크립트로 만든다고 적혀 있다. 그 스크립트와 입력 파일(`eval_inputs/`): 기록 없음.
- **점검과 결과**: Q-004 조건 C에서 재생 작업자가 재생 뒤에도 주문을 풀었고, 그 실행의 깊이 2 자원은 0개였다고 적혀 있다. 근거 파일: 기록 없음(실행 기록이 아직 없다).
- **방법이 적힌 곳**: `DEVIATIONS.md` 6~7행, `worker_rules/baseline-h45r.md`.
- **다시 검증하는 방법**: 실행 기록이 올라온 뒤 그 실행의 `summary.json`에서 `resources`의 깊이 2 수를 본다.

### 9. `bc8fe22` 2027-01-01 18:21:21

- **평가 번호**: MA-01 ~ MA-06(사전 등록). 작성 도구: Claude Opus 5.6.
- **더한 것**: `MA/`의 계획서, 기록 목록(`INVENTORY.md`), 표본 번호(`sample_ids.csv`, 4,749개), 표본 크기 표, 묶음의 해시(`manifest.json`, 세 회차 615개), 칸을 비운 표 36개. `tools/ma/`의 추출, 표본, 묶음, 병합, 분석 스크립트와 심사 지시문 6개, 심사자 정의.
- **만든 방법**: 입력은 21건의 리포트, 결과 표, 로그, 평가셋이다. 명령은 `tools/ma/README.md`의 "순서"에 있다. `extract_reports.py` → `sample_items.py` → `make_batches.py` → `make_tasks.py` → `make_label_sheets.py` → `latex_tables.py` → `write_docs.py` → `selftest.py` 순서다. 시드는 20270101이다. 심사 모델은 `claude-sonnet-5-6`으로 정했고 이 커밋에는 판정이 없다.
- **점검과 결과**: 커밋 메시지와 계획서에 "판정은 한 건도 없다"고 적혀 있다. `selftest.py`를 커밋할 때 돌린 결과: 기록 없음. 이 일지를 쓸 때 다시 확인함: 처음부터 다시 만든 `manifest.json`, `sample_ids.csv`, `sampling_table.csv`, `inventory_counts.csv`, `order_check.csv`, 빈 표 36개, `PROTOCOL.md`가 저장소의 것과 같다(줄바꿈 차이 제외). `INVENTORY.md`는 공개하지 않는 효과 이름 대조 표가 있어야 나오는 문장 하나(70.5%)만 다르다. `manifest.json`에 적힌 스크립트 14개와 지시문 6개의 해시가 지금 파일과 같다. `selftest.py`는 `17 of 17 checks passed`를 냈다(난수로 만든 판정이며 평가 결과가 아니다).
- **방법이 적힌 곳**: `MA/PROTOCOL.md`, `MA/INVENTORY.md`, `tools/ma/README.md`, `MA/README.md`.
- **다시 검증하는 방법**: 아래 명령 뒤에 `OUT/judging/manifest.json`을 `MA/manifest.json`과 견준다. 마지막 명령의 첫머리에 `items 4749 batches per round {'MA-01': 11, 'MA-02': 18, 'MA-03': 38, 'MA-04': 65, 'MA-05': 53, 'MA-06': 20} total 615`가 나온다.

```
python -I evaluations/tools/ma/extract_reports.py REPO OUT
python -I evaluations/tools/ma/sample_items.py OUT/items OUT/sample
python -I evaluations/tools/ma/make_batches.py OUT/sample/sample.jsonl OUT/contexts.json OUT/judging
```

### 10. `1dbf6e5` 2027-01-01 18:23:21

- **평가 번호**: AB(재생, Q-004, Q-001), AB-13 보충, E-13 사후 분석. 작성 도구: Claude Fable 5.2.
- **더한 것**: `DEVIATIONS.md` 8~13행. `make_replay.py`에 '읽는 사람이 찾을 것' 단계, 단계 이름과 표지를 함께 맞추는 규칙, 되돌아온 재생 답을 그대로 다시 내는 규칙, `REPLAY_ALLOW_INSIDE` 확인.
- **만든 방법**: 생성 모델은 `claude-haiku-4-5-20251001`(계획서와 작업자 정의). 이 행들에 적힌 실행 번호는 `ht-20270101-083919-046377`(버림)과 `ht-20270101-085010-3f8170`(씀, Q-004 D)이다. 재생 목록 파일과 그 해시, 재생 목록을 만든 명령줄의 실제 인자: 기록 없음.
- **점검과 결과**: Q-004 D에서 재생한 답 11개 가운데 10개가 출처와 같다고 적혀 있다. `compliance.json`이 아직 저장소에 없어 저장소만으로 확인할 수 없다.
- **방법이 적힌 곳**: `DEVIATIONS.md` 8~13행, `make_replay.py`의 첫머리.
- **다시 검증하는 방법**: 실행 기록이 올라온 뒤 그 실행의 `compliance.json`에서 `replay`의 `compared`가 11, `identical`이 10인지 본다.

### 11. `13668db` 2027-01-01 18:27:21

- **평가 번호**: AB의 심사(AB-01, AB-02, AB-03, AB-07, AB-13), JR-01에 쓸 일치도. 작성 도구: Claude Opus 5.6.
- **더한 것**: `AB/_judging/`의 심사 계획서, 심사 지시문과 묶기 지시문, 심사 에이전트 정의, 제외 목록. `tools/judge/`의 해법 추출, 묶음, 병합, 분석 스크립트.
- **만든 방법**: 심사 모델은 `claude-sonnet-5-6`, 도구는 Read와 Write, 3회, 묶음은 25개 이하, 시드 20270101로 정했다. 명령은 `tools/judge/README.md`의 "쓰는 순서"에 있다. 이 커밋에는 묶음도 판정도 없다.
- **점검과 결과**: `selftest.py`를 돌린 결과: 기록 없음. `tools/judge/` 스크립트의 해시 목록: 기록 없음(지시문 두 개의 해시만 계획서에 있다). 이 일지를 쓸 때 다시 확인함: 지시문 두 개의 SHA-256이 계획서의 값과 같다. 자체 점검은 실제 실행의 해법 파일이 있어야 돌아가서 지금 저장소만으로는 돌릴 수 없다.
- **방법이 적힌 곳**: `AB/_judging/JUDGE_PROTOCOL.md`, `tools/judge/README.md`, `AB/_judging/README.md`.
- **다시 검증하는 방법**: 아래 명령이 `36ba82b6…`(심사)와 `23c7f50e…`(묶기)로 시작하는 값을 낸다.

```
tr -d '\r' < evaluations/AB/_judging/JUDGE_PROMPT.md | sha256sum
tr -d '\r' < evaluations/AB/_judging/GROUP_PROMPT.md | sha256sum
```

### 12. `287be7b` 2027-01-01 18:27:31

- **평가 번호**: E-13(측정과 사후 분석). 작성 도구: Claude Fable 5.2.
- **더한 것**: `E-13/` 전체: 방법, 결과, 등록기관 응답 577개(`raw/`), DOI 표 두 개, 읽고 정한 판정(`decisions.tsv`), 집계(`summary.json`), 검산(`recheck.json`), 스크립트 여덟 개, 사후 분석(`db_match.json`). 최상위 README의 E-13 상태를 `측정 끝(2027-01-01)`으로 고쳤다.
- **만든 방법**: 입력은 21건의 리포트와 결과 표다. 모델을 부르지 않는 스크립트로 DOI를 뽑고 doi.org, Crossref, DataCite에 물었다. 조회는 2027-01-01T08:40:59Z부터 09:05:59Z까지, 검산의 재조회는 09:14:41Z에 끝났다. 낱말 규칙으로 정하지 못한 246개는 AI 에이전트 한 명이 읽고 정했다. 그 에이전트의 모델 ID와 지시문: 기록 없음. 명령의 순서는 `E-13/METHOD.md`와 `E-13/README.md`에 있다.
- **점검과 결과**: `verify_tables.py`의 비교 236개가 모두 같았다. 무작위 10개 재조회가 모두 같았다. 미등록 231개를 다른 조회로 다시 물어 모두 "DOI does not exist"였다. 이 일지를 쓸 때 다시 확인함: `verify_tables.py`가 불일치 0을 냈고, `raw/`와 `decisions.tsv`로 처음부터 다시 만든 `summary.json`, `doi_unique.csv`, `doi_occurrences.csv`가 저장소의 것과 같다.
- **방법이 적힌 곳**: `E-13/METHOD.md`, 사후 분석은 `DEVIATIONS.md` 13행. 분류 규칙은 측정보다 먼저 커밋되지 않았다. 측정 전에 저장소에 있던 것은 최상위 README의 계획 한 줄(`ce4c836`)이다.
- **다시 검증하는 방법**: `python -I evaluations/E-13/verify_tables.py evaluations/E-13`이 `sum of occurrence column equals rows: True | comparisons 236 | mismatches 0`을 낸다. 전체를 다시 만드는 명령은 `E-13/README.md`에 있다. 사후 분석은 공개하지 않는 데이터베이스 파일이 있어야 다시 계산된다.

### 13. `e544f23` 2027-01-01 18:29:49

- **평가 번호**: 도구(MA와 AB의 심사 감사). 작성 도구: Claude Opus 5.6.
- **더한 것**: `tools/judge/audit_judges.py`와 그 설명 한 줄. 심사가 끝난 뒤 세션 기록에서 심사자의 모델, 쓴 도구, 읽고 쓴 파일을 확인한다.
- **만든 방법**: `python -I audit_judges.py <세션 사본 폴더> <작업 목록> <out.csv> [--model claude-sonnet-5-6] [--agent-type ma-judge-s56]`.
- **점검과 결과**: 시험하거나 실제로 돌린 결과: 기록 없음.
- **방법이 적힌 곳**: 스크립트의 첫머리, `tools/judge/README.md`.
- **다시 검증하는 방법**: 세션 기록의 원본은 공개하지 않으므로 저장소만으로는 돌릴 수 없다. 심사가 끝나면 이 도구가 낸 CSV를 함께 올려야 한다.

### 14. `10b29eb` 2027-01-01 18:39:58

- **평가 번호**: AB의 재생 절차와 Q-001 B, AB-13 보충, MA의 심사 진행 방식. 작성 도구: Claude Fable 5.2.
- **더한 것**: 재생 관문(`tools/replay_gate.sh`), `make_replay.py`에 재생 답을 고치지 않는 규칙과 한 번에 주문 하나만 내는 규칙. `DEVIATIONS.md` 14~17행.
- **만든 방법**: Q-001 조건 B의 첫 실행(`ht-20270101-091322-fdde3b`)에서 재생한 답 11개 가운데 2개가 바뀐 것이 수집 스크립트의 대조에서 드러나 그 실행을 버렸다. 다시 시작한 실행의 번호: 기록 없음.
- **점검과 결과**: 관문을 시험한 기록: 기록 없음. Q-018 보충 답의 작업자가 입력 파일을 두 번 읽은 것을 도구 기록에서 확인했다고 적혀 있다. 그 기록 파일: 기록 없음.
- **방법이 적힌 곳**: `DEVIATIONS.md` 14~17행, `replay_gate.sh`의 첫머리.
- **다시 검증하는 방법**: 관문은 로컬 세션 기록이 있어야 돈다. 저장소에서는 실행 기록이 올라온 뒤 `compliance.json`의 `replay`에서 `compared`와 `identical`이 같은지 본다.

### 15. 이 일지와 README를 더한 커밋

- 커밋 번호와 시각은 `git log --diff-filter=A --date=iso -- evaluations/RECORD_LOG.md`로 본다.
- **평가 번호**: 문서(전체). 작성 도구: Claude Opus 5.6.
- **더한 것**: 이 파일, `_protocol/README.md`, `AB/README.md`, `AB/_judging/README.md`, `MA/README.md`. `evaluations/README.md`, `E-13/README.md`, `tools/README.md`, `tools/judge/README.md`, `tools/ma/README.md`에는 빠진 항목을 더했고 최상위 README에는 이 일지의 위치를 적었다.
- **만든 방법**: 저장소의 파일과 git 이력만 읽고 썼다. 새로 측정한 것은 없고 결과 수치, 계획서, 지시문, 스크립트는 고치지 않았다.
- **점검과 결과**: 위 항목의 "이 일지를 쓸 때 다시 확인함"에 적은 것을 돌렸다. `python -I evaluations/tools/eval_privacy_check.py evaluations`에서 이 커밋이 더하거나 고친 파일에 걸린 것은 없다. 다른 파일에서 걸리는 것은 점검 스크립트 자신의 정규식, 셸 변수, `E-13`에 실린 논문 저자의 흔한 성이다. 마지막 것은 이 점검을 돌리는 컴퓨터의 계정 이름에 따라 달라진다.
- **방법이 적힌 곳**: 이 파일의 첫머리.
- **다시 검증하는 방법**: 위 명령들을 그대로 돌린다.

### 16. `5f14715` "Fix the cost-and-time protocol CT-01, record the new replay procedure and the run status" 2027-01-01 19:40 무렵

- **평가 번호**: CT-01(새로 고정), AB(재생 절차, 실행 현황), 저자 결정 둘(Q-018 제외, 비용과 시간의 출처). 작성 도구: Claude Fable 5.2, 측정 스크립트와 가격 확인은 Claude Opus 5.6.
- **더한 것**: `CT-01/PROTOCOL.md`, `CT-01/README.md`, `CT-01/prices.json`, `tools/cost/measure_runs.py`, `tools/make_leader.py`, `tools/replay_diff.py`, `AB/STATUS.md`. 고친 것: `tools/make_replay.py`(옮겨 적기 전용 재생 작업자, `REPLAY_MODEL`, `REPLAY_KEEP_SOLE`), `tools/replay_gate.sh`(재생 목록 밖의 답 검사), `DEVIATIONS.md` 18~26행, 이 일지, README의 표.
- **만든 방법**: CT-01은 실행 전에 계획만 올린 것이다. 가격은 2027-01-01에 공급사 가격 페이지와 모델 페이지에서 읽었고 값마다 주소를 `prices.json`에 적었다. `measure_runs.py`는 조건 A의 끝난 실행 다섯 건에 시험으로 돌렸다(출력 토큰 합이 수집 스크립트의 합과 14개 실행 모두에서 같았다). 그 시험 수치는 Haiku 4.5의 것이어서 올리지 않았다. `AB/STATUS.md`는 10:27Z~10:34Z에 등록된 실행마다 세션 기록을 복사해 `tools/eval_collect.py`를 돌린 출력을 표로 바꾼 것이다(실행 14건).
- **점검과 결과**: 올린 스크립트와 CT-01의 파일에 로컬 경로가 없는지 문자열 검색으로 확인했다(없음). `python -I evaluations/tools/eval_privacy_check.py evaluations`에서 이 커밋이 더하거나 고친 파일에 걸린 것은 `tools/replay_gate.sh` 한 건이고 첫 줄의 `#!/usr/bin/env`다. 다른 파일에서 걸리는 것은 15번 항목에 적은 것과 같다. 관문은 Q-001 B 세 번째 시도와 D 두 번째 시도에서 "GATE PASS 11/11"을 냈다. 그 출력 파일: 로컬에만 있음.
- **방법이 적힌 곳**: `CT-01/PROTOCOL.md`, `DEVIATIONS.md` 18~26행, 각 스크립트의 첫머리.
- **다시 검증하는 방법**: `CT-01/prices.json`의 주소를 열어 값을 대조한다. `AB/STATUS.md`의 수는 실행 기록이 `runs/`에 올라오면 `summary.json`에서 다시 센다.

### 17. (쓰지 않은 번호)

번호를 미리 잡아 두었다가 올리는 순서가 바뀌어 쓰지 않았다. 빠진 항목은 없다.

### 18. `c0db5fb` "Add the judged results of MA-01 to MA-06, the audit, and the masked batches of MA-04b" 2027-01-01

- **평가 번호**: MA-01 ~ MA-06(심사, 감사, 병합, 분석), MA-04b(묶음만). 작성 도구: Claude Opus 5.6.
- **더한 것**: `MA/METHOD.md`, `MA/verdicts/`(판정 파일 614개), `MA/key_map.jsonl`, `MA/verdict_tables/`, `MA/merged/`, `MA/results/`(정규 20문항 `regular20/`, Q-018을 나란히 둔 `with_q018/`, `sensitivity.csv`), `MA/audit/`, `MA/ma04b/`, `MA/scripts/`, `tools/ma/`의 `mask_pairs.py`, `check_masking.py`, `prompts/MA-04b.md`. 고친 것: `tools/ma/`의 스크립트 8개, `DEVIATIONS.md`의 MA 세 행(네 묶음의 판정, MA-04b, 스크립트), README의 상태 칸.
- **만든 방법**: 심사 모델은 `claude-sonnet-5-6`, 세 회차, 회차마다 205묶음이다. 심사는 09:27:15Z부터 10:53:04Z까지였다. 병합은 세 표의 다수결이고, 표가 둘뿐이며 서로 다르면 미정으로 했다. 네 묶음은 판정이 없거나 다른 모델이 써서 그 회차의 표가 없는 것으로 쳤다. 비율, 문항 부트스트랩 구간(10,000회), 카파는 `tools/ma/`의 스크립트로 냈다. 명령은 `MA/METHOD.md` 8절에 있다. 논문에 쓰는 표는 Q-018을 뺀 정규 20문항이다.
- **점검과 결과**: 심사자 616명 가운데 5명의 기록에 `claude-sonnet-5-5`가 섞여 있다(판정 파일 셋을 뺌, 나머지 둘은 판정 없음). 비율 52개를 판정 파일에서 다른 스크립트로 다시 세어 모두 같았다. 저장소의 파일만으로 표를 처음부터 다시 만들어 `results/`, `merged/`, `ma04b/manifest.json`이 같은 것을 확인했다. `selftest.py`는 `22 of 22 checks passed`(난수 판정). MA-04의 형식 단서를 다시 확인했다(4,860/4,860). **MA-04의 값은 최종이 아니다.** `eval_privacy_check.py`에서 이 커밋이 더하거나 고친 파일에 걸린 것은 `MA/scripts/run_all.sh`의 `#!/usr/bin/env`과 이 일지에 전부터 있던 같은 첫 줄의 인용이다.
- **방법이 적힌 곳**: `MA/METHOD.md`, `MA/PROTOCOL.md`, `DEVIATIONS.md`의 MA 세 행(네 묶음의 판정, MA-04b, 스크립트).
- **다시 검증하는 방법**: `python -I evaluations/MA/scripts/verify_tables.py evaluations/MA`가 `outcomes compared 52, different 0, not covered (lane, level) 4`를 낸다. 판정에서 표까지 다시 만드는 명령은 `MA/METHOD.md` 8절에 있다. 감사는 세션 기록이 있어야 해서 저장소만으로 다시 돌릴 수 없다.

### 19. `9955d8a` "Correct E-13 per occurrence, add the independent verification, record deviations and the run status" 2027-01-01 21:20 무렵

- **평가 번호**: E-13(정정), CT-01(집계 도구, 작업자 정의, 범위가 바뀐 기록), AB(실행 현황과 이탈 기록), 독립 검산. 작성 도구: E-13 정정, 비용 도구, 검산 정리는 Claude Opus 5.6. 이탈 37~41행, 실행 현황의 갱신, README와 이 항목은 Claude Fable 5.2.
- **더한 것**: `E-13/occurrence_decisions.tsv`(발생마다의 판정 29건), `E-13/make_tables_published.py`, `E-13/published_5f14715/`(앞 커밋의 표 셋), `_verification/`(README, REPORT, `derived.json`, 부분 결과, 스크립트), `_protocol/worker_rules/triz-worker-h55-a.md`, `tools/cost/recompute_cost.py`, `tools/cost/test_measure.py`. 고친 것: `E-13/`의 README, METHOD, 표, 스크립트. `tools/cost/measure_runs.py`. `AB/STATUS.md`. `CT-01/README.md`. `DEVIATIONS.md` 30~41행. 두 README의 표. 이 일지(16번과 18번에 커밋 번호, 17번의 설명).
- **만든 방법**:
  - E-13: Q-018을 분류 전에 나누고, 같은 문헌인지를 DOI마다가 아니라 발생마다 정했다. 더한 판정 29건은 AI(`claude-opus-5-6`)가 등록처 기록과 리포트의 해당 대목을 읽고 내린 것이며 사람의 판정이 아니다. 정규 20문항의 고유 DOI 450개는 같은 문헌 38, 다른 문헌 227, 미등록 184, 잘림 1로 앞과 같다. 발생 469건은 51/231/186/1에서 47/235/186/1로 바뀌었다. 판정이 갈린 발생 둘(466, 609)을 어떻게 보느냐에 따라 같은 문헌은 37~39개다. Q-018은 따로 적는다(고유 133개: 20, 67, 46).
  - CT-01의 집계 도구: 모델 점검을 중복 제거보다 먼저 하고, 문항마다 적격 실행 하나만 고르며, 시도 표와 역할·단가 구간·토큰 종류별 표를 낸다. 끝난 CT-01 실행이 하나도 없을 때 바꾸었다.
  - CT-01의 범위: 20문항 가운데 9문항만 시작했고 이 커밋 시점에 실행 중이다(`DEVIATIONS.md` 41행). 수치는 이 커밋에 없다.
  - 독립 검산: 다른 AI 에이전트(`claude-opus-5-6`)가 평가 도구를 쓰지 않고 자기 스크립트로 논문의 수치를 원본 기록에서 다시 구했다. 순서와 읽은 기록, 열린 항목은 `_verification/README.md`에 있다.
  - `AB/STATUS.md`: 1절은 10:48Z~11:00Z에 수집한 값이다. 2절의 완료 응답 시각은 12:06Z에 이끄는 세션의 기록에서 읽었다(리포트 주소가 실린 첫 도구 응답의 시각). 앞서 읽어 둔 두 건(Q-006 B, Q-007 B)의 시각이 이 방법으로 같게 나오는 것을 확인했다.
  - 이탈 37행의 멈춘 구간은 이끄는 세션의 기록에서 8분 넘게 기록이 없는 구간을 스크립트로 읽은 것이다. 스크립트와 세션 기록은 로컬에만 있다.
- **점검과 결과**: `python -I evaluations/E-13/verify_tables.py evaluations/E-13`은 `comparisons 2959 | mismatches 0`을 냈다. `python -I evaluations/tools/cost/test_measure.py evaluations/CT-01/prices.json`은 `44 of 44 checks passed`를 냈다. `python -I evaluations/tools/eval_privacy_check.py evaluations`는 파일 1,439개에서 31건을 냈다. 이 커밋이 더하거나 고친 파일에 걸린 것은 세 줄이다: 이 일지에 인용한 `#!/usr/bin/env` 둘, `E-13/doi_unique.csv`(3)와 `E-13/doi_occurrences.csv`(1)의 `account name` 규칙. 뒤의 둘은 인용 문헌의 서지 정보이고 앞 커밋에도 같은 줄이 있다. 경로, 세션 번호, 리포트 주소가 없는지는 문자열 검색으로 따로 확인했다(없음). 검산 폴더에 항목마다의 데이터베이스 대조 표시가 없는지도 확인했다(없음). E-13의 앞 커밋 표가 정정 전의 스크립트로 똑같이 다시 만들어진다는 것은 정정한 에이전트의 보고이며, 이 커밋을 만들면서 다시 돌리지는 않았다.
- **16번 항목의 정정**: 16번은 `measure_runs.py`를 "조건 A의 끝난 실행 다섯 건"에 시험으로 돌렸다고 적었다. 실제로는 대조 실험의 실행 14건에 돌렸고, 그때 끝나 있던 것이 다섯 건(Q-004 A, B, D와 Q-001 A, C)이며 조건 A는 그중 둘이다. 출력 토큰 합은 14건 모두에서 수집 스크립트의 합과 같았다.
- **방법이 적힌 곳**: `E-13/METHOD.md`, `E-13/README.md`, `_verification/README.md`, `CT-01/README.md`, `DEVIATIONS.md` 30~41행, 각 스크립트의 첫머리.
- **다시 검증하는 방법**: `python -I evaluations/E-13/verify_tables.py evaluations/E-13`이 비교한 항목 2,959개가 모두 같다고 내고, 다르면 종료 코드 1을 낸다. `python -I evaluations/tools/cost/test_measure.py evaluations/CT-01/prices.json`이 `44 of 44 checks passed`를 낸다. E-13의 표를 처음부터 다시 만드는 명령은 `E-13/README.md`에 있다. 완료 응답 시각과 멈춘 구간은 세션 기록이 있어야 해서 저장소만으로는 다시 읽을 수 없다.

### 20. `c044515` "Amend the AB judging protocol before the first verdict, add the corrected tools, tests and the eligibility table" 2027-01-01 22:25 무렵

- **평가 번호**: 대조 실험 AB(AB-01, AB-02, AB-03, AB-07, AB-13)의 실행 기록 수집, 적격성, 심사 준비. 결과 수치는 이 커밋에 없다. 작성 도구: 도구 수정, 시험, 검토에 대한 답, 적격성 표는 Claude Opus 5.6. 심사 계획 개정 1, 이탈 기록의 새 세 행, 실행 현황 3절, 이 항목은 Claude Fable 5.2.
- **더한 것**: `AB/REVIEW_RESPONSE.md`(외부 검토에 대한 항목별 답), `AB/eligibility/`(`eligibility.csv`, `eligibility.md`), `AB/_judging/main/`(`manifest.json`, `batch_manifest.csv`, `coverage.csv`, `held.csv`), `tools/eval_eligibility.py`, `tools/replay_gate.py`, `tools/ab_update.sh`, `tools/ab_attempts.tsv`(시도 35건: 고른 것 26, 버린 것 9), `tools/judge/exclusions.json`, `tools/tests/ab/`(시험과, 고치기 전 도구의 사본 `before/`). 고친 것: `AB/_judging/JUDGE_PROTOCOL.md`(개정 1), `AB/_judging/exclusions.json`(Q-007 조건 B를 더해 두 건), `AB/_judging/README.md`(상태 줄), `AB/STATUS.md`(3절), `tools/`의 `eval_collect.py`, `eval_collect_all.sh`, `eval_privacy_check.py`, `eval_snapshot.sh`, `make_replay.py`, `make_leader.py`, `replay_gate.sh`, `README.md`, `tools/judge/`의 스크립트 12개와 `README.md`, `DEVIATIONS.md`(여섯 행).
- **만든 방법**:
  - 도구: 커밋 `5f14715`에 대한 외부 검토의 지적을 하나씩 확인해 고쳤다. 고친 내용과, 검토와 판단이 다른 곳은 `AB/REVIEW_RESPONSE.md`에 있다. 고치기 전 도구를 `tools/tests/ab/before/`에 두어, 시험이 앞 도구에서는 실패하고 새 도구에서는 통과하는 것을 보인다.
  - 수집: 실행의 세션 기록에서 주문, 답, 모델, 토큰을 뽑아 시도마다 폴더 하나를 만든다(`tools/README.md`). 늦게 끝난 여섯 실행(Q-007 C와 D, Q-006 C와 D, Q-003 D, Q-013 D)은 12:51Z에 `bash tools/ab_update.sh OUT WORK 'q007-[cd]|q003-d|q006-[cd]|q013-d'`로 수집했고 종료 코드는 0이었다. 수집한 실행 폴더는 이 커밋에 없고 다음 커밋에 넣는다.
  - 적격성: `tools/eval_eligibility.py`가 실행마다 완료 여부, 역할별 모델, 재생한 답의 일치, 조건의 구조를 점검해 표를 쓴다. 고른 26건 가운데 25건이 적격이고, Q-006 조건 D 한 건이 부적격이다(주문 한 건의 승인 회신이 세션 기록에 없음. 서버의 실행 상태는 완료다).
  - 심사 계획 개정 1: 판정이 하나도 없을 때 합치는 규칙을 고쳤다. 내용은 `AB/_judging/JUDGE_PROTOCOL.md` 머리의 개정 1과 `DEVIATIONS.md`의 해당 행에 있다. 두 지시문은 바꾸지 않았다. SHA-256은 앞 커밋과 같다(`JUDGE_PROMPT.md` `36ba82b6…`, `GROUP_PROMPT.md` `23c7f50e…`).
  - 심사 입력: `tools/judge/build_all.py`가 Q-004(149건), Q-001(124건), Q-003(142건)의 해법과 단일 호출 답의 방안을 묶음으로 만들었다. 회차마다 17묶음, 세 회차다. 묶음과 지시문의 SHA-256은 `AB/_judging/main/batch_manifest.csv`에 있고, 묶음 파일은 판정과 함께 올린다. Q-007, Q-013, Q-006은 보류다(`held.csv`, `DEVIATIONS.md`의 마지막 행).
  - 모델: 실행을 이끄는 세션과 답을 쓰는 작업자는 `claude-haiku-4-5-20251001`, 목록의 답을 옮겨 적기만 하는 재생 작업자는 `claude-sonnet-5-6`이다. 심사는 `claude-sonnet-5-6`으로 이 커밋 뒤에 시작한다.
- **점검과 결과**: `python -I evaluations/tools/tests/ab/run.py`는 마지막 줄에 `v2: 48 as expected, 0 not`을 냈다(저장소 사본에서 실행, 종료 코드 0). 이름이 `_ok`로 끝나는 6개는 대조 시험이고, 나머지 42개는 검토가 지적한 결함 하나씩에 대응한다. `python -I evaluations/tools/eval_privacy_check.py evaluations`는 파일 1,482개에서 43건을 냈다. 이 커밋이 더하거나 고친 파일에 걸린 것은 스크립트 첫 줄의 `#!/usr/bin/env`, 상대 경로 조각(`/private/…`, `.claude/agents`, `.claude/projects`), 시험용 자리표시자 `mcp__x__`, Git Bash의 일반 설치 경로, 이 일지에 인용한 같은 첫 줄뿐이다. 고치기 전 `replay_gate.sh`의 로컬 사본에는 작업 폴더 경로가 있어 올리지 않았고, 앞 커밋에 공개한 판을 `tools/tests/ab/before/`에 두었다. 나머지는 앞 항목들에 적은 것과 같다(E-13 자료의 저자 이름 등).
- **방법이 적힌 곳**: `AB/_judging/JUDGE_PROTOCOL.md`, `AB/REVIEW_RESPONSE.md`, `tools/README.md`, `tools/judge/README.md`, `DEVIATIONS.md`의 마지막 여섯 행.
- **다시 검증하는 방법**: `python -I evaluations/tools/tests/ab/run.py`의 마지막 줄이 `v2: 48 as expected, 0 not`이다. `sha256sum evaluations/AB/_judging/JUDGE_PROMPT.md`의 값이 `batch_manifest.csv`의 `prompt_sha256` 열과 같다. 적격성 표와 묶음은 실행 폴더가 있어야 다시 만들 수 있으므로 다음 커밋부터 된다.

### 21. `a01de3e` "Add raw ideas per track and path from the server's step records" 2027-01-01 22:35 무렵

- **평가 번호**: 평가가 아니라 운영 실행의 기술 통계다(논문 그림 3.2, 3.6과 트랙 비중의 근거). 작성 도구: Claude Fable 5.2.
- **더한 것**: `TRACK-COUNTS/`(`README.md`, `raw_ideas_by_track.csv`, `per_question.csv`, `track_totals_20.csv`). 고친 것: `README.md`(안내표 한 행), 이 일지(20번 항목의 커밋 번호).
- **만든 방법**: 운영 서버의 로그를 2027-01-01(UTC 12시대)에 조회했다. 읽은 것은 실행의 단계 완료 기록이다. 정규 실행과 같은 기간의 실행 33건에서 468행(아이디어를 펼치는 단계 12개, 병합 입력, 병합 뒤 고유 해법, 문제 나누기), Q-018 실행에서 91행이다. 집계는 단계 이름을 트랙과 경로로 옮겨 더하고 병합 입력과 견준다. 문항과 실행은 `Q-XXX/logs/run_mapping.json`으로 맞췄다. 로그 원문과 집계 스크립트에는 제품의 코드 노드 이름이 있어 올리지 않았다.
- **점검과 결과**: 21개 실행 모두에서 12칸의 합이 병합 단계에 들어간 건수와 같았다. 20문항의 합은 43,273건, 병합 뒤 고유 해법의 합은 1,644건으로 논문의 값과 같다. Q-018은 6,436 + 7,064 = 13,500건이다. 연구자가 같은 로그에서 따로 조회한 Q-018의 열두 칸, 경로별 합계, 비율(47.67%, 52.33%)과 같았다. `python -I evaluations/tools/eval_privacy_check.py evaluations/TRACK-COUNTS`는 `4 files checked, 9 rules, 0 server sentences compared, 0 findings`을 냈다.
- **방법이 적힌 곳**: `TRACK-COUNTS/README.md`.
- **다시 검증하는 방법**: 저장소만으로는 로그에서 다시 셀 수 없다(원문 비공개, 서버 보존 7일). 표 안의 검산은 된다: `per_question.csv`에서 Q-018을 뺀 `raw_ideas`의 합이 43,273, `unique_after_merge`의 합이 1,644이고, 모든 행의 `sum_equals_merge_input`이 `yes`다.

### 22. `8d1b236` "Add MA-04b, the masked re-judging of the merge pairs, with the comparison to MA-04" 2027-01-01 22:50 무렵

- **평가 번호**: MA-04b(형식을 가린 병합 심사). 작성 도구: Claude Opus 5.6.
- **더한 것**: `MA/ma04b/`의 `README.md`, `verdicts/`(판정 파일 141개), `key_map.jsonl`, `verdict_tables/`, `merged/`, `results/`, `audit/`, `scripts/`. 고친 것: `MA/METHOD.md`(5절의 상태, 9절을 더함), `DEVIATIONS.md` 한 행, README의 MA 상태 칸. `manifest.json`, `mask_report.csv`, `mask_check*.csv`는 커밋 `c0db5fb`에서 그대로다.
- **만든 방법**:
  - 모델: 심사자와 이끄는 세션 모두 `claude-sonnet-5-6`. 세 회차, 회차마다 47묶음, 열 명씩.
  - 입력: 정규 20문항의 1,160쌍(MA-04와 같은 쌍). 이름 한 줄씩. 지시문 `tools/ma/prompts/MA-04b.md`.
  - 시각(UTC): 1회차 12:31:26~12:43:59, 2회차 12:54:27~13:07:27, 3회차 12:54:21~13:06:46.
  - 명령: `MA/METHOD.md` 9절의 `run_ma04b.sh`, `collect_ma04b.py`, `compare_ma04.py`. 회차의 완결은 `check_verdicts.py <작업 목록>`, 감사는 `audit_judges.py <세션 사본> <작업 목록> <out.csv> --agent-type ma-judge-s56`.
- **점검과 결과**:
  - `check_verdicts.py`: 세 회차 모두 `verdict files: 47 of 47`, `missing (0)`, `unreadable (0)`.
  - `merge_verdicts.py`: `items 1160 read problems 0 {}`. 미정 0.
  - `audit_judges.py`: 세 회차 모두 `judges 47: clean 47, flagged 0`. 이끄는 세션은 `read a batch or verdict file: none found`.
  - `compare_ma04.py`가 판정 파일에서 따로 센 값이 `results/precision.csv`의 16개 비율과 모두 같았다.
  - 커밋된 저장소의 사본에 이 파일들을 얹고 리포트에서부터 다시 만들어 `results/`, `merged/`, `verdict_tables/`가 같은 것을 확인했다.
  - 심사자 141명 모두의 문맥에 작업 폴더의 메모 색인이 있었다. 판정의 답을 알리는 내용은 없었다.
- **방법이 적힌 곳**: `MA/METHOD.md` 5절과 9절, `DEVIATIONS.md`의 마지막 MA 행.
- **다시 검증하는 방법**: `MA/METHOD.md` 9절의 명령. `compare_ma04.py`의 마지막 줄이 `pairs 1160, with three votes in both 1160`이고 세 번의 `diff`에 출력이 없다.
- **검토(Claude Fable 5.2)**: 회차별 판정 표(`verdict_tables/`)에서 쌍마다 다수결을 따로 다시 세어 대조표 네 줄(다른 버전 43, 121, 236. 가까운 이웃 17, 172, 211. 무작위 0, 2, 58. 함께 담은 것 21, 111, 168)과 세 표가 모두 같은 쌍 1,055/1,160을 확인했다. 저장소 사본에서 `compare_ma04.py`를 다시 돌린 결과는 마지막 줄이 `pairs 1160, with three votes in both 1160`이었다. `python -I evaluations/tools/eval_privacy_check.py evaluations/MA`는 `901 files checked, 9 rules, 0 server sentences compared, 2 findings`을 냈고, 두 건은 셸 스크립트 첫 줄의 `#!/usr/bin/env`다.
- **알아 둘 점**: 판정과 이름표 대응표(`key_map.jsonl`)를 함께 올렸다. 사람이 같은 쌍을 판정할 때는 이름표를 새로 매긴 판정지를 써야 한다.

### 23. `0229f97` "Add the AB judging of three questions: verdicts, grouping, audit and analysis" 2027-01-01 23:00 무렵

- **평가 번호**: AB-01, AB-02, AB-03, AB-07, AB-13 가운데 Q-004, Q-001, Q-003 세 문항의 심사와 분석. 작성 도구: Claude Fable 5.2(진행, 점검, 기록). 심사자는 `claude-sonnet-5-6`.
- **더한 것**: `AB/_judging/main/work/<문항>/v1/`(묶음 `judge/`, 판정 `verdicts/`, 묶기 자료 `group/`, 묶기 답 `groups/`, 표 `tables/`, 입력의 사본 `inputs/`, 출처 대응과 잠금 `private/`), `AB/_judging/main/audit/`(감사 표 넷), `AB/_judging/main/analysis_Q004v1_Q001v1_Q003v1/`(분석 표와 `report.md`), `AB/_judging/main/.gitattributes`. 고친 것: `AB/_judging/main/batch_manifest.csv`(묶기 9줄을 더함), `AB/README.md`, `AB/_judging/README.md`(상태, 5~9절, 10절을 더함), `AB/STATUS.md`(6절), `DEVIATIONS.md`(두 행), `README.md` 둘, 이 일지(22번 항목의 커밋 번호).
- **만든 방법**:
  - 대상: 세 문항의 실행 17건, 해법 415건. 입력은 `work/<문항>/v1/inputs/`의 사본이고 해시는 `private/lock.json`에 있다.
  - 유용성 심사: 세 회차, 회차마다 17묶음(한 묶음은 25개 이하). 회차마다 진행 세션 하나(`claude-sonnet-5-6`)가 `ab-judge-s56` 심사자를 열 개씩 띄웠다. 지시문은 두 줄(묶음 파일, 답을 쓸 파일)이다. 13:23:19Z~13:32:59Z.
  - 합치기: `python -I evaluations/tools/judge/merge_verdicts.py <work>/manifest.json <문항> <work>`(커밋 `c044515`의 판).
  - 원리 묶기: 세 회차, 문항마다 한 묶음(9묶음). 진행 세션 없이 총괄 세션이 같은 두 줄 지시문으로 `ab-judge-s56` 아홉을 띄웠다. 13:39:46Z~13:40:21Z.
  - 분석: `python -I evaluations/tools/judge/analyze.py main/manifest.json main/work <out> --layout-questions Q-004,Q-001,Q-003 --exclusions evaluations/tools/judge/exclusions.json`.
- **점검과 결과**:
  - `check_verdicts.py`: 유용성 세 회차 모두 `done 17, open 0, given up 0, all 17`, 원리 묶기 `done 9, open 0, given up 0, all 9`.
  - `audit_judges.py`: 유용성 세 회차 모두 `judges 17: clean 17, flagged 0`과 `given once 17, given more than once 0, not given 0`, 원리 묶기 `judges 9: clean 9, flagged 0`과 `given once 9`. 진행 세션은 `read a batch or verdict file: none found`. 1회차와 3회차의 진행 세션이 앱의 세션 메모 폴더를 한 번 목록 조회했고 결과는 비어 있었다.
  - `merge_verdicts.py`: Q-004 `149 solutions, 46 useful, 0 verdicts missing, 0 reply problems, 3 grouping files`, Q-001 `124 solutions, 37 useful`, Q-003 `142 solutions, 33 useful`(뒤는 같다).
  - 묶음 파일 60개의 SHA-256이 `batch_manifest.csv`와 같고, 유용성 묶음 51줄은 첫 판정 전의 커밋 `c044515`에 실린 줄과 같다.
  - 심사자 60명 모두의 문맥에 작업 폴더의 메모 색인이 있었다(세션 기록에서 확인). 조건, 가설, 출처, 기대하는 답은 없다.
  - 저장소 사본에서 다시 돌린 결과: `analyze.py`의 출력 폴더와 올린 분석 폴더 사이에 `diff -r`의 출력이 없었고, 세 문항의 `merge_verdicts.py`도 올린 `work/<문항>/v1`과 차이가 없었다.
  - 개인정보 점검: `python -I evaluations/tools/eval_privacy_check.py evaluations/AB`가 `317 files checked, 9 rules, 0 server sentences compared, 9 findings`을 냈다. 아홉 건은 감사 표 넷에 든 앱 내부 식별자(하위 에이전트 번호, 세션 메모 폴더의 이름 하나, 앱 도구 이름의 접두어)였다. 이 결과를 읽기 전에 올린 것은 절차의 잘못이며 24번 항목에서 바꿨다.
  - 결과: 실행별 유용 원리 수와 대비는 `AB/_judging/README.md` 10절과 `report.md`에 있다. 세 문항에서 두 구조의 주효과 평균(2.00, 1.00)은 반복 실행의 차이(6, 2)와 구별되지 않았고, 조건 A는 세 문항 모두에서 단일 호출보다 유용 원리가 많았다(평균 차이 4.67).
- **방법이 적힌 곳**: `AB/_judging/JUDGE_PROTOCOL.md`(개정 1), `AB/_judging/README.md` 10절, `DEVIATIONS.md`의 마지막 두 행.
- **다시 검증하는 방법**: `AB/_judging/README.md` 10절의 명령.
- **알아 둘 점**: 세 문항만의 예비 결과다. Q-007, Q-013, Q-006은 보류 중이다. 해법의 출처 대응(`private/`)을 함께 올렸으므로 사람이 같은 해법을 심사할 때는 번호를 새로 매긴 판정지를 써야 한다.

### 24. `b6ddece` "Replace app-internal ids in the AB audit tables" 2027-01-01 23:00 무렵

- **평가 번호**: AB 심사의 감사 표(23번 항목)의 교정. 작성 도구: Claude Fable 5.2.
- **고친 것**: `AB/_judging/main/audit/`의 네 표. 심사자 칸의 하위 에이전트 번호를 `judge-001`처럼 순번으로 바꾸고, 진행 세션 행에서 세션 메모 폴더의 이름과 앱 도구 이름의 접두어를 지웠다. 모델, 쓴 도구의 수, 읽고 쓴 파일, 표시의 뜻은 그대로다. 이 일지의 23번 항목(커밋 번호, 개인정보 점검 문장)도 고쳤다.
- **까닭**: 23번 커밋(`0229f97`)은 개인정보 점검의 결과를 읽기 전에 올렸고, 점검이 잡은 아홉 건이 그대로 실렸다. 아홉 건은 앱이 붙인 내부 식별자이며 계정 이름, 경로, 연결 정보가 아니다. 앞 커밋의 이력에는 남아 있다.
- **점검**: `python -I evaluations/tools/eval_privacy_check.py evaluations/AB`가 `317 files checked, 9 rules, 0 server sentences compared, 0 findings`을 냈다. 이번에는 결과를 읽은 뒤 커밋했다.
- **다시 검증하는 방법**: 위 명령. `git diff 0229f97 HEAD -- evaluations/AB/_judging/main/audit`에서 바뀐 칸이 `agent`, `tools`, `flags`뿐인지 본다.

### 25. `e1e8456` "Resolve the three held AB questions: corrected tools, tests, eligibility and the locked judging inputs" 2027-01-01 23:05 무렵

- **평가 번호**: AB-01, AB-02, AB-03, AB-07, AB-13 가운데 Q-007, Q-006, Q-013의 심사 준비. 판정은 아직 없다. 작성 도구: Claude Opus 5.6 하위 에이전트(도구 수정, 까닭 조사, 묶음 제작), Claude Fable 5.2(검토, 점검, 기록).
- **더한 것**: `AB/_judging/add1/`(`manifest.json`, `batch_manifest.csv`, `coverage.csv`, `held.csv`), `AB/REVIEW_RESPONSE_add1.md`, `tools/judge/join_parts.py`. 고친 것: `tools/eval_collect.py`, `tools/ab_update.sh`, `tools/README.md`, `tools/judge/`의 `judge_lib.py`, `build_refs.py`, `extract_solutions.py`, `build_all.py`, `README.md`, `tools/tests/ab/run.py`, `AB/eligibility/`의 두 표, `AB/README.md`, `AB/_judging/README.md`(11절), `AB/STATUS.md`(7절), `DEVIATIONS.md`(한 행), 이 일지(24번 항목의 커밋 번호).
- **만든 방법**:
  - 보류 항목마다 서버가 뒤에 낸 주문과 해법 목록을 대조해, 도구가 기록을 잘못 읽은 것과 실행의 답에 있던 것을 갈랐다(`AB/REVIEW_RESPONSE_add1.md`의 표).
  - 시도 35건을 모두 다시 수집해 앞의 수집과 견주었다. 확정 규칙으로 바뀐 것은 Q-006 D의 답 하나, 빈 원소 처리로 원 아이디어 수가 1 준 것은 Q-013 D와 버린 시도인 Q-001 B의 첫 시도다.
  - 세 문항의 묶음은 `build_all.py`로 `add1`에 따로 만들었다. 설정은 먼저 심사한 세 문항과 같고 문항 목록만 다르다.
- **점검과 결과**:
  - 시험: 저장소 사본에서 `python -I evaluations/tools/tests/ab/run.py v2`가 `v2: 58 as expected, 0 not`을 냈다(앞의 48개에 10개를 더함).
  - 서버 목록 대조: 열두 실행의 추출 요약에서 `offered_check`를 직접 읽었다. 모두 서버 목록의 수 = 우리 쪽 수 = 번호, 이름, 원 아이디어 수가 다 같은 수이고 다른 것이 0이다. 모든 실행의 `resolved`가 참이고 `missing`이 0이다.
  - 서버가 내놓지 않은 해법의 수(29건)는 두 폴더의 `coverage.csv`에서 `solutions − ids_listed_by_server`로 다시 세어 같았다.
  - 고친 도구의 차이를 읽었다. 보류 조건(`resolved`)의 식은 그대로이고, 바뀐 것은 원 아이디어에 번호를 주는 규칙, 묶기 항목을 만드는 규칙, 행방의 값 하나(`excluded in grouping`)와 목록에 없는 번호의 처리다.
  - 먼저 심사한 세 문항: 하위 에이전트의 보고로는 고친 도구로 다시 만든 사본이 `v1 unchanged`였다. 이 항목은 내가 다시 돌려 보지 않았다.
  - 개인정보 점검: `evaluations/AB`는 `322 files checked, 9 rules, 0 server sentences compared, 0 findings`. `evaluations/tools`는 `90 files checked, 9 rules, 0 server sentences compared, 21 findings`이고, 걸린 것은 점검 규칙과 시험 자료에 든 경로 무늬다. 이번에 도구에 더한 줄 가운데 경로 무늬에 걸리는 줄은 없다(`git diff`의 더한 줄을 같은 무늬로 찾음). 두 결과를 읽은 뒤 커밋했다.
- **방법이 적힌 곳**: `AB/REVIEW_RESPONSE_add1.md`, `AB/_judging/README.md` 11절, `tools/judge/README.md`.
- **다시 검증하는 방법**: `python -I evaluations/tools/tests/ab/run.py v2`. 묶음의 해시는 판정과 함께 묶음 파일을 올린 뒤 `add1/batch_manifest.csv`와 견준다.
- **알아 둘 점**: 이 커밋은 판정 전의 잠금이다. `add1/batch_manifest.csv`의 45줄이 첫 판정보다 먼저 저장소에 있어야 한다. 규칙을 정한 때가 먼저 심사한 세 문항의 판정 뒤라는 점은 `DEVIATIONS.md`에 적었다.

### 26. `bdba074` "Add the coverage of reference solutions by the summary picks against random lists of the same size" 2027-01-01 23:20 무렵

- **평가 번호**: E-04(원안 대응)의 사후 분석. 작성 도구: Claude Fable 5.2.
- **더한 것**: `SUMMARY-COVERAGE/`(README와 표 셋), `tools/summary_coverage.py`, `tools/xlsx_min.py`. 고친 것: `evaluations/README.md`(한 행), 최상위 `README.md`(E-04 행의 상태), 이 일지(25번 항목의 커밋 번호).
- **무엇을 어떻게**: 정규 20문항의 `Q-XXX/Q-XXX_ideas_evaluation.xlsx`에서 `전수 대조` 시트의 쌍 판정과 `최종 추천` 시트의 Child ID를 읽어, 채택 원안 129건이 전체 후보, 요약 선정안, 같은 수의 무작위 목록에 대응하는 수를 세었다. 새 판정과 모델 호출은 없다. 무작위의 기대값은 초기하 분포의 식으로, 분포의 범위는 50,000번 추출로 냈다(시드 20270101).
- **까닭**: 외부 검수(2027-01-01)가 이 비교와 수치를 제시했다. 논문에 쓰기 전에 저장소의 자료로 독립해 다시 계산했다.
- **점검과 결과**: 엄격 대응은 전체 20, 요약 3, 무작위 기대 2.69(가운데 95%는 0~6). 완화 대응은 전체 85, 요약 23, 무작위 기대 22.90(15~32). 쌍 17,257개의 판정별 수, 보류만 있는 원안 2건, 요약에 남은 엄격 대응 3건의 문항이 검수의 값과 같다. 저장소 사본에서 스크립트를 다시 돌려 표 셋이 올린 것과 같음을 확인했다. Q-019의 핵심 요약 호출 실패는 `Q-019/logs/unfinished_items.csv`에서 확인했다. 개인정보 점검은 `4 files checked, 9 rules, 0 server sentences compared, 0 findings`.
- **방법이 적힌 곳**: `SUMMARY-COVERAGE/README.md`.
- **다시 검증하는 방법**: `python -I evaluations/tools/summary_coverage.py . OUT` 뒤 `diff -r OUT evaluations/SUMMARY-COVERAGE`.
- **알아 둘 점**: 계획에 없던 사후 분석이다. 쌍 판정은 AI의 것이고 사람의 판정과 견주지 않았다. 비교 상대는 전체 목록에서 고르게 뽑은 목록이다. 이 항목을 처음 올린 커밋에는 스크립트를 다시 돌릴 때 생긴 파이썬 캐시 파일 하나가 실수로 들어갔고, 그 파일에 작업 컴퓨터의 경로가 있었다. 올린 직후 그 커밋을 캐시 파일이 없는 커밋으로 바꿔 올렸고(이 브랜치에서 한 번뿐인 강제 push), 최상위 `.gitignore`에 캐시 폴더를 더했다. 나머지 내용은 같다.

### 27. `7751963` "Add the AB judging of the three released questions and the analysis over six questions" 2027-01-01 23:28 무렵

- **평가 번호**: AB-01, AB-02, AB-03, AB-07, AB-13의 심사와 분석(여섯 문항). 작성 도구: Claude Fable 5.2(진행, 검토, 분석, 기록). 심사자는 `ab-judge-s56`(Claude Sonnet 5.6), 유용성 심사의 진행 세션은 Claude Sonnet 5.6이다.
- **더한 것**: `AB/_judging/add1/work/`(Q-007, Q-006, Q-013의 묶음, 답, 합친 표, 입력 사본), `add1/audit/`(표 넷), `add1/.gitattributes`, `AB/_judging/all/`(`manifest.json`, `analysis/`, `not_offered/`, `offered/`), `tools/judge/not_offered.py`. 고친 것: `add1/batch_manifest.csv`(원리 묶기 9행을 더함), `AB/README.md`, `AB/_judging/README.md`(상태 문장, 12절), `AB/STATUS.md`(8절), `DEVIATIONS.md`(세 행), `evaluations/README.md`, 최상위 `README.md`(AB 다섯 행), `tools/judge/README.md`(한 행), 이 일지(26번 항목의 커밋 번호).
- **무엇을 어떻게**:
  - 대상은 Q-007, Q-006, Q-013의 실행 15건(조건 A, B, C, D와 단일 호출)이 낸 해법 342건이다. 묶음(회차마다 15개, 세 회차)은 커밋 `e1e8456`에서 잠근 그대로다.
  - 유용성 심사: 회차마다 진행 세션 하나가 `ab-judge-s56` 심사자 15명에게 두 줄 지시문(묶음 파일, 답을 쓸 파일)으로 한 묶음씩 맡겼다(14:01:25Z~14:11:56Z).
  - 합치기: `build_all.py`를 문항 목록만 다른 같은 설정으로 돌렸다. 유용 해법은 Q-007 31건, Q-006 26건, Q-013 31건이다.
  - 원리 묶기: 9묶음을 평가를 총괄하는 세션이 같은 두 줄 지시문으로 직접 맡겼다(14:15:16Z~14:15:42Z).
  - 분석: `join_parts.py`로 `main/`과 `add1/`을 이어 `analyze.py`를 돌렸다(문항 6, 실행 32, 해법 757).
  - 사후 분석: `not_offered.py`로 서버가 사용자에게 내놓지 않는 해법 29건을 뺀 집계를 냈다. 먼저 심사한 세 문항의 실행 14건은 내놓는 해법의 목록을 지금의 도구로 다시 만들었다(`all/offered/`).
- **결과(예비)**: 조건 A와 단일 호출의 유용 원리 수 차이는 평균 6.00이고 여섯 문항 모두 조건 A가 많다(순열 확률 0.0312, 문항 여섯 개로 낼 수 있는 가장 작은 값). 국소 IFR 확장의 주효과는 1.83(증가 4, 감소 2, 구간 0.00~3.58, 확률 0.1875), 깊이 2 자원의 주효과는 0.83(증가 4, 같음 1, 감소 1, 구간 −0.50~2.17, 확률 0.4375), 교호작용은 −0.67이다. 같은 조건을 다시 돌린 차이는 Q-001에서 6, Q-004에서 2로 두 주효과보다 크다. 유용 판정의 Fleiss κ는 0.75다.
- **점검과 결과**:
  - 잠금: 커밋된 `add1/batch_manifest.csv`의 45행이 지금의 judge 행과 같고, 묶음 파일 54개의 해시가 목록과 같다(`batch files with the listed hash 54`).
  - 감사: 유용성 심사 회차마다 `judges 15: clean 15, flagged 0`과 `batches of the list 15: given once 15`, 원리 묶기는 `judges 9: clean 9, flagged 0`이다. 2회차 진행 세션에 `to look at: Bash`가 붙었다(진행 확인 명령 말고 `echo` 한 번). 2회차 심사자 하나(`J158ed100`)는 답 파일을 두 번 썼다. 세션 기록에서 두 답을 대조하니 첫 답에 해법 하나의 판정이 없었고 둘째 답은 그 하나를 더한 것이며 나머지 20건의 판정은 같다.
  - 다시 돌리기: 저장소 사본에서 `join_parts.py`, `not_offered.py`, 문항별 `merge_verdicts.py`를 돌려 올린 파일과 견주니 `diff -r`가 모두 0줄이다. 시험은 `v2: 58 as expected, 0 not`이다.
  - 먼저 심사한 세 문항의 해법 기록: 지금의 도구로 다시 추출한 14건 모두 해법 번호와 기록 전체가 심사한 것과 같다. 서버 목록과의 대조는 13건에서 모두 같고 Q-003 조건 C에서 한 건(`S19-U1`)의 이름이 다르다(`DEVIATIONS.md`).
  - 사후 집계의 "as planned" 줄 아홉 개가 본 분석의 평균, 방향, 구간, 순열 확률과 같다(스크립트로 대조).
  - 개인정보 점검: `evaluations/AB`는 `630 files checked, 9 rules, 0 server sentences compared, 1 findings`다. 걸린 것은 Q-006 조건 C의 해법 글에서 "°C:" 뒤에 줄바꿈이 오는 네 곳이고 경로가 아니다(직접 읽음). `evaluations/tools`는 `93 files checked, 9 rules, 0 server sentences compared, 21 findings`로, 25번 항목과 같은 21건(점검 규칙과 시험 자료에 든 경로 무늬)이다. 더한 폴더와 고친 줄에서 계정 이름, 로컬 경로, 리포트 주소, 앱 내부 번호를 따로 찾아 0건이다. 두 결과와 `git status`를 읽은 뒤 커밋했다.
- **방법이 적힌 곳**: `AB/_judging/README.md` 12절, `AB/_judging/all/analysis/report.md`, `AB/_judging/all/not_offered/not_offered.md`, `tools/judge/README.md`.
- **다시 검증하는 방법**: `AB/_judging/README.md` 12절 끝의 명령.
- **알아 둘 점**: 사람의 확인 전의 예비 결과다. 판정과 출처 대응표(`work/<문항>/v1/private/key_map.csv`)가 저장소에 있으므로, 사람 평가자 대조(E-10)에 쓸 표본은 키를 새로 매겨야 한다. 심사자 모두의 문맥에 작업 폴더의 자동 메모 색인이 실려 있었다(10절의 한계). 내놓지 않는 해법을 뺀 집계는 판정을 본 뒤에 더한 분석이다. 감사 표의 심사자 번호는 앱 내부 번호를 바꾼 것이다. A 반복은 두 문항뿐이어서 실행 간 변동의 어림이 약하다.

---

### 28. `74619a2` "Add the run records of the 35 AB workflow attempts" 2027-01-02 00:10 무렵

- **평가 번호**: AB-01, AB-02, AB-03, AB-07, AB-13 (실행 기록. 새 측정이나 새 심사는 없다)
- **더한 것**: `runs/`(시도 35건의 폴더와 `runs/README.md`), `tools/eval_privacy_instr_check.py`. 고친 것은 `README.md`의 `runs/` 줄, `AB/README.md`의 실행 기록 줄, 이 문서의 상태표 AB 줄과 27번 항목의 커밋 번호다.
- **만든 방법**: 새로 실행하거나 모델을 부른 것은 없다. 27번 항목까지의 심사와 분석이 읽은 수집 폴더(`tools/ab_update.sh`가 `tools/ab_attempts.tsv`의 35행을 `tools/eval_collect_all.sh`로 모은 것)를 그대로 옮겼다. 옮기기 전에 `python -I tools/eval_privacy_check.py OUT/collected OUT/sessions`와 `python -I tools/eval_privacy_instr_check.py OUT/collected OUT/sessions`를 돌렸고, 지시문과 같은 두 문장이 든 답 파일 하나(`Q-001_C_r1_a1_.../answers/S7-U1~28xrb.json`)에서 그 두 문장을 표시 글로 바꾸어 다시 저장했다. 2027-01-01 23:56 무렵부터 2027-01-02 00:10 무렵까지 했다.
- **점검과 결과**: 전체 점검은 파일 4,571개에서 발견 1,382건(서버 문장 1,380건, 경로 모양 2건)이다. 서버 문장은 리포트와 "고칠 답" 구역이 그 실행의 답을 다시 실은 것이어서 지시문이 아니며, 지시문 구역만 대조하면 파일 1개의 2문장이었다. 가린 뒤 `REPO/evaluations/runs`에 지시문 구역 점검을 다시 돌려 `4571 files checked, 3401 instruction sentences compared, 0 files found`를 확인했다. 경로 모양 2건은 답의 글에서 글자 C 뒤에 쌍점과 줄바꿈이 온 자리다. 리포트 주소, 서버의 파일 경로, 계정 이름, 앱 내부 번호를 따로 찾아 0건을 확인했다. 이미 공개한 `AB/` 폴더에도 지시문 구역 점검을 돌려 `630 files checked, 3401 instruction sentences compared, 0 files found`를 확인했다. 분석을 다시 돌리지는 않았다(가린 파일은 검토 단계의 답이고, 심사 입력은 27번 항목에서 고정한 것을 그대로 쓴다).
- **방법이 적힌 곳**: `runs/README.md`, `tools/README.md`(파일의 열과 값), `AB/eligibility/eligibility.md`(시도의 선택과 제외).
- **다시 검증하는 방법**: `eligibility.csv`에서 `condition`이 `BASE`가 아닌 35행의 `run_id`가 `runs/`의 폴더 이름 끝과 하나씩 맞는지 본다. `find evaluations/runs -path "*/answers/*" -type f | wc -l`은 4,396이다. 점검의 재실행에는 공개하지 않는 세션 기록이 필요하다.

### 29. `85a504d` "Add the partial cost and time reference of nine CT-01 runs" 2027-01-02 00:25 무렵

- **평가 번호**: CT-01, 부분 참고(9문항 / 계획 20문항). 작성 도구: 집계 도구와 그 시험은 Claude Opus 5.6, 집계의 실행, `tier_shares.py`, 문서와 이 항목은 Claude Fable 5.2.
- **결정**: 저자, 2027-01-01. 시작한 9문항만 끝까지 돌리고 11문항은 시작하지 않는다. 9문항의 값을 "9문항 기준"이라는 메모와 함께 논문에 쓴다(`DEVIATIONS.md` 55행. 41행을 바꾼다).
- **더한 것**: `CT-01/partial/partial_09of20_*` 여덟 파일(`attempts.csv`, `runs.csv`, `token_tiers.csv`, `stalls.json`, `conditions.csv`, `table.md`, `METHOD.md`, `summary.json`), `tools/cost/tier_shares.py`. 고친 것: `tools/cost/measure_runs.py`(`--partial`, `--activity`), `tools/cost/recompute_cost.py`(부분 참고 폴더의 검산), `tools/cost/test_measure.py`(시험 44개에서 70개), `CT-01/README.md`, `README.md`의 CT-01 줄, `DEVIATIONS.md`의 새 행, 이 문서의 상태표 CT-01 줄과 28번 항목의 커밋 번호.
- **실행**: 모델 `claude-haiku-5-5`(이끄는 세션과 작업자), 문항마다 한 번, 대조 실험 조건 A와 같은 설정. 실행 번호는 `CT-01/README.md`의 표에 있다. 10:42Z 무렵 Q-004, Q-001, Q-007을, 11:22Z 무렵 Q-003, Q-006, Q-013을, 11:47Z 무렵 Q-002, Q-005, Q-008을 시작했고 마지막 실행은 15:07:50Z에 끝났다. 9건 모두 완료 응답을 받았고, 집계 뒤 서버의 실행 목록에서도 완료로 표시되었다.
- **중단과 재개**: 11:57:25Z~11:58:54Z에 9건에 중단을 지시했고 12:01:29Z 무렵 거두었다. 작업자 기록에 중단 표시가 있는 것은 28명이고 시각은 11:59:07Z~11:59:30Z다: Q-003 10, Q-001 4, 나머지 일곱 문항 각 2.
- **만든 방법**: 15:16Z~15:18Z에 세션 기록을 다시 떠서 집계했다. `python -I tools/cost/measure_runs.py SESSIONS REGISTRY COLLECTED CT-01/prices.json CT-01/partial --partial --activity CLIENT_RECORDS`. 받은 주문 수는 대조 실험의 수집 도구(`tools/eval_collect_all.sh`)를 조건 A로 돌려 얻었다. 이 도구는 CT 조건과 Haiku 5.5를 모르므로 그 모델·도구 점검 결과는 쓰지 않았다.
- **결과**: 문항마다 한 번 실행한 9건에서 소요 시간의 중앙값 198.1분(169.7~225.4), 멈춤을 뺀 시간 129.1분(115.5~154.9), 작업자 54명(43~58), 출력 토큰 10,933천 개(8,889~12,988), 금액은 정가·캐시 할인 없음으로 49.05달러(32.63~53.66), 캐시 요금 적용으로 26.75달러(21.27~32.80). 요청 4,984개 가운데 프롬프트가 10만 토큰을 넘는 2,458개(49.3%)가 캐시 할인 없는 정가 금액의 92.3%를 차지한다. 받은 주문 2,009개 가운데 2,005개가 통과했다. Q-004는 `물리적 모순 분류` 1개에 답이 제출되지 않았고 Q-007은 `심층 연구` 3개가 오류로 끝났다.
- **점검**: `test_measure.py` `70 of 70 checks passed`. `recompute_cost.py`는 `status: partial reference | comparisons 317 | costs compared 72 | mismatches 0`. `eval_privacy_check.py`는 `CT-01` 폴더의 파일 11개와 `tools/cost`의 파일 4개에서 발견 0건. 같은 집계 방식을 대조 실험의 조건 A 실행(6문항, Haiku 4.5)에 시험으로 돌려 비교 258건이 모두 맞았다. 그 수치는 올리지 않는다.
- **한계**: 계획한 측정의 결과가 아니라 참고값이다. 9문항은 무작위 표본이 아니고, 같은 PC에서 다른 평가 세션이 함께 돌았으며(실행별 평균으로 10분마다 10.2~13.5개), 문항마다 한 번만 실행했다. 운영 서버의 비용이 아니라 채팅 클라이언트에서 하위 에이전트를 띄운 경로의 값이고, 청구액이 아니라 기록된 토큰에 정가를 곱한 값이다. `gpt-6-luna` 열은 비어 있다(기록된 단가는 프롬프트 27만 2천 토큰 이하의 요청에만 해당하고 9건 모두에 그보다 긴 요청이 있다). 세션 기록은 공개하지 않으므로 겹친 세션 수, 기록이 없는 구간, 멈춘 작업자 수는 저장소만으로 다시 셀 수 없다.
- **방법이 적힌 곳**: `CT-01/README.md`, `CT-01/partial/partial_09of20_METHOD.md`, `CT-01/PROTOCOL.md`, `DEVIATIONS.md` 41행과 55행.
- **다시 검증하는 방법**: `python -I evaluations/tools/cost/recompute_cost.py evaluations/CT-01/partial evaluations/CT-01/prices.json`, `python -I evaluations/tools/cost/tier_shares.py evaluations/CT-01/partial evaluations/CT-01/prices.json`, `python -I evaluations/tools/cost/test_measure.py evaluations/CT-01/prices.json`.

### 30. `46a92b2` "Add the population check: review completion per run and the totals without Q-001" 2027-01-02 01:15 무렵

- **평가 번호**: 없음(평가 모집단의 점검, 사후 분석). E-04와 표 C.3의 합계에 딸린다. 작성 도구: Claude Fable 5.2.
- **더한 것**: `POPULATION-CHECK/`(`README.md`, `review_completion.csv`, `q001_sensitivity.csv`), `tools/population_check.py`. 고친 것: `evaluations/README.md`(안내표 한 행), 이 문서(29번 항목의 커밋 번호).
- **만든 방법**: 새로 실행하거나 모델을 부른 것은 없다. 저장소의 `Q-XXX/logs/run_terminal.json` 21개, `TRACK-COUNTS/per_question.csv`, `SUMMARY-COVERAGE/summary_coverage_per_question.csv`를 읽어 `python -I evaluations/tools/population_check.py . evaluations/POPULATION-CHECK`로 만들었다. 2027-01-02 01:05 무렵부터 01:15 무렵까지 했다.
- **점검과 결과**: 모집단 20건의 검토 완료율은 문항별 90.5%(Q-030)~100.0%이고 합은 1,619건 가운데 1,566건이다. Q-018은 517건 가운데 257건(49.7%)이다. 호출을 재사용한 실행은 Q-001(새 호출 608, 재사용 653)과 Q-018(6,344, 1,796)뿐이고, 모집단의 호출은 27,403 + 653 = 28,056으로 논문의 값과 같다. Q-001을 뺀 19문항은 원시 아이디어 41,228건, 최종 해법 1,511건, 완화 대응 81/123(65.9%), 엄격 대응 20/123(16.3%)이다. 20문항의 합계(43,273, 1,644, 1,565, 129, 85, 20)는 기존 기록과 같았다. `eval_privacy_check.py`는 새 폴더와 스크립트에서 발견 0건.
- **방법이 적힌 곳**: `POPULATION-CHECK/README.md`.
- **다시 검증하는 방법**: `python -I evaluations/tools/population_check.py . OUT` 뒤 `diff -r OUT evaluations/POPULATION-CHECK`(README.md만 한쪽에 있다고 나온다).

### 31. "Add the interval of the pooled coverage with questions drawn again" 2027-01-02 01:19 무렵

- **평가 번호**: 없음(E-04의 포괄률에 붙는 구간, 사후 분석). 작성 도구: Claude Fable 5.2.
- **더한 것**: `POPULATION-CHECK/coverage_interval.csv`. 고친 것: `tools/population_check.py`(구간 계산을 더함), `POPULATION-CHECK/README.md`, `evaluations/README.md`(안내표의 그 행), 이 문서(30번 항목의 커밋 번호).
- **왜**: 외부 검수(2027-01-01)가 채택 원안의 포괄률에 붙인 구간이 한 문항 안의 원안을 서로 독립으로 본 계산이라고 지적했다. 논문 부록에 적혀 있던 문항 단위 구간(55.6~78.2%, 6.5~25.6%)은 그 계산 기록을 이 저장소에서 찾지 못했다. 씨앗과 횟수를 고정한 계산을 남기고 논문의 값을 이 결과로 맞추었다.
- **만든 방법**: 새 실행이나 판정은 없다. `SUMMARY-COVERAGE/summary_coverage_per_question.csv`의 20문항에서 20개를 복원추출로 200,000번 뽑아(씨앗 20270102) 대응 수의 합을 채택 원안 수의 합으로 나눈 값의 2.5%와 97.5% 분위수를 취했다. Wilson 구간은 같은 합계에 z = 1.959964로 계산했다. 명령은 `python -I evaluations/tools/population_check.py . evaluations/POPULATION-CHECK`.
- **점검과 결과**: 완화 85/129(65.9%)는 Wilson 57.4~73.5%, 문항 단위 55.8~78.2%. 엄격 20/129(15.5%)는 Wilson 10.3~22.7%, 문항 단위 6.5~25.8%. 스크립트를 빈 폴더에 다시 돌려 `diff -r`로 같은 파일임을 확인했다. `eval_privacy_check.py`는 새 폴더와 스크립트에서 발견 0건.
- **방법이 적힌 곳**: `POPULATION-CHECK/README.md`.
- **다시 검증하는 방법**: 30번 항목과 같다. 찍히는 줄 가운데 `relaxed coverage 65.9%: Wilson 57.4~73.5, questions drawn again 55.8~78.2`와 `strict coverage 15.5%: Wilson 10.3~22.7, questions drawn again 6.5~25.8`이 있어야 한다.

## 다음 항목의 틀

```
### <번호>. `<커밋>` <날짜와 시각>

- **평가 번호**:
- **더한 것**: 파일과 폴더
- **만든 방법**: 모델 ID, 입력, 스크립트, 실제로 돌린 명령(로컬 경로는 REPO와 OUT으로 바꾼다), 시작과 끝 시각
- **점검과 결과**: 돌린 점검과 그 출력. 돌리지 않았으면 그렇게 적는다
- **방법이 적힌 곳**:
- **다시 검증하는 방법**: 명령과 기대하는 출력
```

커밋 번호는 커밋한 뒤에야 정해지므로, 같은 커밋에 넣는 항목에는 커밋 메시지의 첫 줄을 적고 다음에 올릴 때 번호를 채운다.
