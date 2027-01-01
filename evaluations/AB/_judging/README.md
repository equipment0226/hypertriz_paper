# 대조 실험의 심사 방법

**지금 상태: 지시문, 심사 모델, 회차 수, 시드는 커밋 `13668db`에서 고정한 그대로다. 합치는 규칙은 첫 판정 전에 한 번 개정했다(`JUDGE_PROTOCOL.md`의 개정 1). 아래 글이 개정 1과 다르면 `JUDGE_PROTOCOL.md`를 따른다. Q-004, Q-001, Q-003의 묶음을 만들었고(`main/`, 회차마다 17묶음), 나머지 세 문항은 보류 중이다(`main/held.csv`). 판정도 결과도 아직 없다.**

## 1. 무엇을 재는가

대조 실험([`../README.md`](../README.md))의 해법이 유용한지, 유용한 해법이 서로 다른 원리 몇 개인지를 판정한다. 논문의 연구 질문 2(확장의 값)에 쓴다. 심사자의 신뢰도(JR-01)는 논문 4.4절이고, 회차 사이의 일치, 순서를 바꿨을 때의 유지, 답 길이와의 상관을 이 심사의 답에서 계산한다.

## 2. 대상과 표본

문항마다 다섯 실행의 병합을 마친 고유 해법 전부와 같은 문항의 단일 호출 답에 있는 방안 전부다. 표본을 뽑지 않는다. 다섯 실행이 모두 끝난 문항만 묶음을 만든다.

## 3. 조건

- 심사 모델: `claude-sonnet-5-6`. 도구는 Read와 Write뿐이고 웹 검색은 쓰지 않는다.
- 입력: 묶음 파일 하나. 지시문, 문제, 고정 제약, 해법(이름, 작동 원리, 구현)이 모두 들어 있다. 조건과 실행의 표시는 지운다.
- 3회 심사. 회차마다 순서가 다르고, 묶음은 25개 이하, 묶음마다 새 대화다. 시드는 20270101이다.

## 4. 절차

| 단계 | 스크립트(`../../tools/judge/`) |
| --- | --- |
| 단일 호출 답의 점검 | `verify_baseline.py <단일 호출 세션 폴더> <입력 폴더> <기준선 폴더>` |
| 해법 추출, 묶음, 작업 목록 | `build_all.py settings.json` |
| 심사 | 이끄는 세션이 `ab-judge-s56`을 열 개씩 띄운다 |
| 빠진 답 찾기 | `check_verdicts.py <작업 목록>` |
| 다수결, 원리 묶기 자료 | `merge_verdicts.py`(`build_all.py`가 부른다) |
| 원리 묶기(3회) | 같은 심사 에이전트 |
| 분석 | `analyze.py`(`build_all.py`가 부른다) |
| 심사자 감사 | `audit_judges.py <세션 사본 폴더> <작업 목록> <out.csv> --agent-type ab-judge-s56` |

## 5. 산출물

지금 있는 파일이다.

| 파일 | 내용 |
| --- | --- |
| `JUDGE_PROTOCOL.md` | 심사 계획서. 대상, 합치는 규칙, 빼는 규칙, 1차와 2차 비교 |
| `JUDGE_PROMPT.md` | 해법 심사 지시문(G, C, M) |
| `GROUP_PROMPT.md` | 같은 작동 원리끼리 묶는 지시문 |
| `ab-judge-s56.md` | 심사 에이전트의 정의 |
| `exclusions.json` | 제외 목록. `rule`, `entries`(`question`, `condition`, `local_problem_id`, `accepted_checks`, `reason`). 지금은 Q-004 D의 S3-IFR1 한 건 |

심사가 끝나면 나오는 표와 열이다.

| 파일 | 열 |
| --- | --- |
| `batch_manifest.csv` | `kind`, `question`, `round`, `batch`, `items`, `seed`, `prompt_sha256`, `batch_sha256`, `file_unchanged` |
| `tables/verdicts.csv` | 해법마다 한 줄. `question`, `key`, `run`, `solution_id`, `origin`, `origin_ideation`, `rows`, `raw_idea_count`, `selected_for_research`, `chars_shown`, `cut`, `leak_words`, 회차별 판정(`G_r1`, `useful_r1` 등), 다수결(`G`, `C`, `M`, `useful`, `useful_by_criterion`), 일치 여부(`agree_*`), `rounds_read`, `unresolved` |
| `tables/per_run.csv` | `question`, `run`, `solutions`, `G1`, `C1`, `M0`, `M1`, `M2`, `useful_solutions`, `useful_by_criterion`, `unresolved`, `all_rounds_agree_on_useful` |
| `tables/missing.csv`, `tables/reply_problems.csv` | `round`, `batch`, `key` / `batch`, `file`, `key`, `problem` |
| `analysis/*.csv` | `runs`(실행별 결과), `contrasts`(대비), `differences_by_question`, `principles`, `origin`, `overlap`, `grouping`, `exclusions`, `judge_agreement`, `judge_order`, `judge_position`, `judge_length`. 글로 읽는 결과는 `report.md` |

## 6. 점검과 결과

| 점검 | 결과 |
| --- | --- |
| 지시문 두 개의 SHA-256이 계획서의 값과 같은가 | 같다(2027-01-01, `RECORD_LOG.md`를 쓸 때 확인) |
| 모의 판정으로 전체를 돌리는 `selftest.py` | 돌린 기록 없음 |
| 심사자가 맡은 묶음만 읽었는가(`audit_judges.py`) | 심사가 끝난 뒤 한다 |
| 회차 사이의 일치도(Fleiss κ, 0.6 아래면 표에 표시) | 심사가 끝난 뒤 낸다 |

## 7. 계획과 달라진 점

심사 방법에서 달라진 점은 아직 없다. 심사 대상에 영향을 주는 것은 [`../../DEVIATIONS.md`](../../DEVIATIONS.md)의 8~9행(Q-004 D), 10행과 14행(Q-001 B), 12행과 16행(Q-018 보충 답)이다.

## 8. 다시 검증하는 방법

```
tr -d '\r' < evaluations/AB/_judging/JUDGE_PROMPT.md | sha256sum   # 36ba82b60adaf336d09360db88871346e37cd45f5652616498ce17966658d345
tr -d '\r' < evaluations/AB/_judging/GROUP_PROMPT.md | sha256sum   # 23c7f50ee3e223b54a5f07514d0f62d89d44160366f1398ab36dc1e66a635074
git log --date=iso --format="%h %ad" -- evaluations/AB/_judging/JUDGE_PROTOCOL.md   # 13668db 한 줄
```

판정이 올라온 뒤에는 묶음 파일의 해시를 `batch_manifest.csv`와 견주고, 심사 답에서 `merge_verdicts.py`와 `analyze.py`를 다시 돌려 표를 견준다.

## 9. 한계와 아직 하지 않은 것

- 심사, 원리 묶기, 분석, 사람 평가자 대조를 모두 아직 하지 않았다. JR-01에 필요한 사람 심사 표본도 없다.
- `tools/judge/` 스크립트의 해시 목록은 기록 없음. 분석 스크립트가 심사 뒤에 바뀌었는지는 git 이력으로 본다.
- 심사자가 다른 파일을 읽지 못하게 막는 장치는 없다. 끝난 뒤 감사로 확인한다.
- 나머지 한계는 `JUDGE_PROTOCOL.md` 7절에 있다.
