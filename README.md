# AI 주도형 TRIZ를 활용한 의사결정 대안의 탐색과 선별

**HyperTRIZ · 논문 검수본 Rev 0.7**　[서비스](https://trizstudio.online) · [문항별 검산표](paper/questions.csv) · [논문 표와 데이터 연결표](paper/evidence.csv) · [재현 절차](paper/README.md)

문항 하나를 확인할 때는 아래 표의 문항을 연다. 전체 수치부터 보려면 [논문 표 순서](paper/evidence.csv)로 이동한다. 모든 자료는 main 기준이다. 개별 실험 폴더의 과거 절 번호·일정은 당시 계획을 기록한 것으로, 현재 원고와의 대응은 이 페이지를 따른다.

## 먼저 확인할 세 숫자

| 단계 | 정규 20문항 | 검산 근거 |
|---|---:|---|
| 발상 | 원시안 43,273건 | [경로별 원시안](evaluations/RAILWAY-STAGES/results/tracks.csv) |
| 병합 | 최종 고유해 1,644건 | [자원·IFR 출처](paper/funnel/source_counts.csv) |
| 보고 | 1,565건 수록, 60건 추천 | [보고서·작업자](paper/funnel/reports_workers.csv) · [대표 번호](paper/inputs/parents.csv) |

원문에서 채택한 129건 중 핵심 일치 20건과 부분 일치 65건을 확인했다. 미판정 대표 79건은 신규안으로 환산하지 않는다. Q-018은 별도 사례다. 원안 전수 집계, 모듈별 표본 심사, 6문항 대조 실험은 분모가 다르다.

## 논문에서 원자료까지

| 절 | 확인할 내용 | 검산표 및 원자료 |
|---|---|---|
| 3장, 부록 A | 에이전트 구성과 실제 실행의 입출력 | [운영 단계 자료 21건](evaluations/RAILWAY-STAGES/) · [분기](evaluations/RAILWAY-STAGES/results/branches.csv) |
| 4장 | 어떤 문항을 어느 조건에서 평가했는가 | [고정 계획](evaluations/_protocol/PROTOCOL.md) · [변경](evaluations/_protocol/AMENDMENT-01.md) · [예외](evaluations/DEVIATIONS.md) · [기록 일지](evaluations/RECORD_LOG.md) |
| 5.1 · MA-01 | 문제 해석과 공학·경영 분기 | [20문항](paper/funnel/domains.csv) · [혼동행렬](paper/funnel/matrices.csv) |
| 5.2 · MA-02 | 범위와 신규 자원, TC·PC | [입력 대비 자원 판독](paper/inputs/resource_review.csv) · [모순 추적](paper/funnel/tcpc_summary.csv) |
| 5.3 · MA-03 | 추가 IFR이 병합 후 어디에 남았는가 | [깊이별 연결](paper/funnel/depth_path.csv) · [원시안 재집계](paper/funnel/source_counts.csv) |
| 5.4 | 여섯 경로의 비중과 Shannon 엔트로피 | [경로별 분할](paper/funnel/track_attribution.csv) · [원시안](evaluations/TRACK-COUNTS/) |
| 5.5 · MA-04, 04b | 병합, 판본, 발견 곡선 | [가림 재심](evaluations/MA/ma04b/results/) · [곡선](paper/curves/accumulation.csv) |
| 5.6 · MA-05, E-13 | 다른 분야 사례, 효과, 인용문맥 | [기준별 판정](paper/funnel/rates.csv) · [DOI 출현 문맥](evaluations/E-13/occurrence_decisions.tsv) |
| 5.7 · MA-06 | 추천 정밀도와 표시 순서 | [추천 검산](paper/funnel/ranking.csv) · [문항별 원표](evaluations/MA/results/regular20/ranking_per_question.csv) |
| 5.8 · AB-01/02/03/07/13 | 반복, 자원, 국소 문제, 교호작용, 단일 호출 | [실행별 표](paper/funnel/runs.csv) · [단계별 차이](paper/funnel/contrasts.csv) · [계획 지표](evaluations/AB/_judging/all/analysis/contrasts.csv) · [제외](evaluations/AB/_judging/all/analysis/exclusions.csv) |
| 5.9 | 사람이 제안·채택한 해법과의 대응 | [원안](paper/inputs/human.csv) · [18,026쌍](evaluations/RAILWAY-STAGES/pairs.csv) · [열람량](paper/curves/budget.csv) |
| 5.9 · 부록 L | 고유해 적합성, 설명의 공백, 개입 유형 | [JA-01 절차](evaluations/JA-01/) · [1,644건 연결](evaluations/JA-01/links.csv) · [사후 120건의 근거](evaluations/JA-01/ratings.csv) · [집계](evaluations/JA-01/summary.csv) |
| 6장 | 기업 적용과 패널 평가 | 현장 3사례와 패널은 미실시. [CT-01](evaluations/CT-01/partial/partial_09of20_table.md)은 별도 모델 9/20문항의 참고값 |
| 부록 I·K | 실행 연결과 심사 지표 | [회차별 원판정](evaluations/MA/verdict_tables/) · [표집](evaluations/MA/sampling_table.csv) · [재현 방법](paper/) |

## 문항별 검수

[평가셋 원본](total%20evalset.xlsx) · [문헌 대응 통합표](HyperTRIZ_21_ideas_evaluation.xlsx) · [로그 색인](logs_index.csv) · [로그 해설](logs_README.md) · [원문 점검](evalset_source_check.md) · [평가 전체 목록](evaluations/README.md)

각 Q 폴더에는 원문과 출처, 사람이 제안한 원안(-original_ideas.xlsx), 모델 산출물(_ideas.xlsx), 대응 판정(_ideas_evaluation.xlsx), 보고서와 logs가 있다. 병합 직후의 분모는 08·09 단계에서 복원한다. 정규 집계에서 제외한 Q-018은 마지막 행에 두었다.

| 문항 | 원시안 | 고유해 | 보고 | 추천 | 채택 원안 대응 | 실행 자료 |
|---|---:|---:|---:|---:|---:|---|
| [Q-001](Q-001/) | 2045 | 54 | 54 | 3 | 4/6 | [로그](Q-001/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-001.tar.xz) |
| [Q-002](Q-002/) | 3024 | 185 | 178 | 3 | 8/9 | [로그](Q-002/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-002.tar.xz) |
| [Q-003](Q-003/) | 1875 | 32 | 31 | 3 | 3/8 | [로그](Q-003/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-003.tar.xz) |
| [Q-004](Q-004/) | 3457 | 128 | 120 | 3 | 2/5 | [로그](Q-004/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-004.tar.xz) |
| [Q-005](Q-005/) | 3858 | 202 | 191 | 3 | 4/4 | [로그](Q-005/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-005.tar.xz) |
| [Q-006](Q-006/) | 1493 | 43 | 39 | 3 | 1/2 | [로그](Q-006/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-006.tar.xz) |
| [Q-007](Q-007/) | 1084 | 24 | 21 | 3 | 4/5 | [로그](Q-007/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-007.tar.xz) |
| [Q-008](Q-008/) | 579 | 22 | 20 | 3 | 3/3 | [로그](Q-008/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-008.tar.xz) |
| [Q-009](Q-009/) | 1606 | 61 | 56 | 3 | 3/4 | [로그](Q-009/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-009.tar.xz) |
| [Q-010](Q-010/) | 1624 | 78 | 78 | 3 | 8/13 | [로그](Q-010/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-010.tar.xz) |
| [Q-011](Q-011/) | 1127 | 31 | 29 | 3 | 5/7 | [로그](Q-011/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-011.tar.xz) |
| [Q-012](Q-012/) | 1129 | 20 | 20 | 3 | 3/3 | [로그](Q-012/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-012.tar.xz) |
| [Q-013](Q-013/) | 4625 | 88 | 84 | 3 | 4/5 | [로그](Q-013/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-013.tar.xz) |
| [Q-014](Q-014/) | 1280 | 26 | 25 | 3 | 5/7 | [로그](Q-014/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-014.tar.xz) |
| [Q-016](Q-016/) | 905 | 24 | 24 | 3 | 8/8 | [로그](Q-016/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-016.tar.xz) |
| [Q-017](Q-017/) | 2498 | 121 | 116 | 3 | 2/2 | [로그](Q-017/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-017.tar.xz) |
| [Q-019](Q-019/) | 5465 | 173 | 163 | 5 | 2/2 | [로그](Q-019/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-019.tar.xz) |
| [Q-030](Q-030/) | 429 | 21 | 19 | 3 | 3/9 | [로그](Q-030/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-030.tar.xz) |
| [Q-031](Q-031/) | 3774 | 259 | 250 | 1 | 8/19 | [로그](Q-031/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-031.tar.xz) |
| [Q-032](Q-032/) | 1396 | 52 | 47 | 3 | 5/8 | [로그](Q-032/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-032.tar.xz) |
| [Q-018](Q-018/) | 13500 | 524 | 257 | 5 | 별도 사례 | [로그](Q-018/logs/) · [단계 압축본](evaluations/RAILWAY-STAGES/Q-018.tar.xz) |

## 판본

- [기존 평가와 대조 실험](https://github.com/equipment0226/hypertriz_paper/tree/d0201c5360088430f474c7d74f6fb1cbfe580f98) · [운영 단계 자료](https://github.com/equipment0226/hypertriz_paper/tree/f0c3956556fccba188901fb2d9d20e80418afb86) · [기존 설명](https://github.com/equipment0226/hypertriz_paper/blob/f0c3956556fccba188901fb2d9d20e80418afb86/README.md)
- 새 분석은 paper 아래에 모았다. 보존된 평가 입력과 응답, 재시도·제외 기록 및 원본 판정은 위 판본의 내용을 유지한다. 기존 파일 이름의 R5, R5_1은 집계 스크립트 판본을 나타낸다.
