# 평가셋 원문 확인

21문항의 출처를 2027-01-01에 하나씩 열어 문제와 해법이 원문에 있는지 확인했다. 원문 PDF는 20건을 각 문항 폴더에 넣었고, Q-011은 출판 플랫폼 오류로 받지 못했다.

| 문항 | 게재지 | 접수일 | 게재일(출판사) | 평가셋 게재일과 일치 | 라이선스 | 원문 PDF | 적어 둔 차이 |
|---|---|---|---|---|---|---|---|
| Q-001 | Powders 2025, 4(4), 27 | 2025-06-20 | 2025-10-01 | 일치 | CC BY 4.0 | 있음 | 1건 |
| Q-002 | Applied Sciences 2026, 16(11), 5270 | 2026-03-23 | 2026-05-25 | 일치 | CC BY 4.0 | 있음 | 3건 |
| Q-003 | Processes 2026, 14(20), 3307 | 2026-09-11 | 2026-10-14 | 일치 | CC BY 4.0 | 있음 | 0건 |
| Q-004 | World Electric Vehicle Journal 2026, 17(11), 567 | 2026-08-25 | 2026-10-29 | 일치 | CC BY 4.0 | 있음 | 1건 |
| Q-005 | Sensors 2025, 25(19), 6177 | 2025-07-21 | 2025-10-05 | 일치 | CC BY 4.0 | 있음 | 0건 |
| Q-006 | Materials 2026, 19(7), 1298 | 2026-02-21 | 2026-03-25 | 일치 | CC BY 4.0 | 있음 | 0건 |
| Q-007 | Journal of Manufacturing and Materials Processing 2026, 10(10), 384 | 2026-08-22 | 2026-09-29 | 일치 | CC BY 4.0 | 있음 | 0건 |
| Q-008 | Electronics 2026, 15(17), 3892 | 2026-07-29 | 2026-08-28 | 일치 | CC BY 4.0 | 있음 | 1건 |
| Q-009 | Agriculture 2026, 16(7), 755 | 2026-03-01 | 2026-03-28 | 일치 | CC BY 4.0 | 있음 | 1건 |
| Q-010 | Sustainability 2026, 18(7), 3422 | 2026-01-15 | 2026-04-01 | 일치 | CC BY 4.0 | 있음 | 1건 |
| Q-011 | Gazi Üniversitesi Fen Bilimleri Dergisi Part C: Tasarım ve Teknoloji 14(2), 602–616 (2026) | 기록 없음 | 2026-06-30 | 일치 | 미확인 | 없음 | 3건 |
| Q-012 | International Journal of Research and Innovation in Social Science 9(12), 1783–1796 | 2025-12-11 | 2026-01-03 | 일치 | CC BY 4.0 | 있음 | 1건 |
| Q-013 | International Journal of Research and Innovation in Social Science 10(11), 5690–5702 | 2026-11-16 | 2026-12-08 | 일치 | CC BY 4.0 | 있음 | 3건 |
| Q-014 | Tehnički glasnik 19(4), 593–602 (2025) | 2025-04-10 | 2025-12-15 | 불일치 | CC BY 4.0 | 있음 | 2건 |
| Q-016 | Materials 2026, 19(24), 5376 | 2026-10-29 | 2026-12-16 | 일치 | CC BY 4.0 | 있음 | 4건 |
| Q-017 | Processes 2025, 13(11), 3733 | 2025-10-18 | 2025-11-19 | 일치 | CC BY 4.0 | 있음 | 3건 |
| Q-018 | Buildings 2026, 16(2), 420 | 2025-12-06 | 2026-01-19 | 일치 | CC BY 4.0 | 있음 | 0건 |
| Q-019 | Applied System Innovation 2026, 9(6), 129 | 2026-03-31 | 2026-06-16 | 일치 | CC BY 4.0 | 있음 | 0건 |
| Q-030 | Journal of the Brazilian Society of Mechanical Sciences and Engineering 48, 752 (2026) | 2026-05-12 | 2026-10-03 | 일치 | CC BY 4.0 | 있음 | 0건 |
| Q-031 | Scientific Reports 16, 15493 (2026) | 기록 없음 | 2026-04-09 | 일치 | CC BY-NC-ND 4.0 | 있음 | 1건 |
| Q-032 | Mechanical Design and Simulation: Insights and Innovations (MDS 2025), Lecture Notes in Mechanical Engineering, 993–1001 (2026) | 기록 없음 | 2026-05-30 | 일치 | CC BY-NC-ND 4.0 | 있음 | 0건 |

## 확인 결과

- 게재일: 출판사 기록으로 21건 모두 2025년 9월 이후에 게재되었다. 평가셋의 게재일과 다른 문항은 Q-014이다.
- 접수일이 2025년 8월보다 앞선 문항은 Q-001, Q-005, Q-014이다. 게재 전에 공개된 원고가 있었는지는 확인하지 않았다.
- 라이선스: CC BY 4.0이 18건, CC BY-NC-ND 4.0이 2건, 확인하지 못한 것이 1건이다.
- 평가셋의 질의나 제약, 해결안 목록이 원문과 다른 점을 적어 둔 문항은 13건이다: Q-001, Q-002, Q-004, Q-008, Q-009, Q-010, Q-011, Q-012, Q-013, Q-014, Q-016, Q-017, Q-031. 내용은 각 폴더의 `original_question_source.md`에 있다.

## 확인 수준

문제와 해법의 대조는 출판사의 본문 페이지나 원문 PDF를 읽어서 했다. 문항마다 쓴 자료는 `evalset_source_check.csv`의 checked_against 열에 있다. 저장한 PDF 파일은 첫 쪽의 제목과 서지가 그 문항의 출처와 같은지 대조했다. 해결안을 한 건씩 원문과 맞춰 본 것은 아니므로, 참조해 목록을 평가에 쓰기 전에 차이를 적어 둔 문항부터 다시 대조해야 한다.
