# 대조 실험 실행 현황 (중간 집계)

집계 시각: 2027-01-01 10:27Z~10:34Z. 세션 기록에서 `tools/eval_collect.py`로 뽑은 값이며 심사 전의 개수다. "실행 중"인 행은 그 시각까지 받은 주문만 센 것이다.
읽는 법: 받은 주문/전체는 서버가 받은 답과 낸 주문의 수, 자원은 깊이 0/1/2의 자원 수, 국소 문제는 원래 쌍+추가, 원 아이디어는 발상 단계가 낸 아이디어 수, 묶은 뒤 해법은 병합 뒤의 수다. 점검 칸은 조건 준수(깊이 2 없음, 추가 국소 문제 없음), 작업자의 도구 사용, 입력 원문 일치, 재생한 답의 동일성이다.
Q-004 D의 국소 문제 점검과 재생 대조에서 걸린 항목, Q-001 B와 D의 모델 목록에 함께 나타나는 `claude-sonnet-5-6`, 멈췄다가 이어 간 실행은 `DEVIATIONS.md`에 적혀 있다.
이 표에 없는 실행: Q-004 C와 Q-001 D는 집계 뒤에 완료 응답을 받았다고 이끄는 세션이 보고했다(다음 집계에서 확인한다). Q-007, Q-003, Q-006, Q-013의 B와 C 여덟 건은 10:20Z에 시작해 재생을 마쳤고 관문 단계에 있다(`DEVIATIONS.md` 26행). 이 네 문항의 A 반복과 D는 시작 전이다.

| 문항 | 조건 | 상태 | 받은 주문/전체 | 되돌림 | 실패 | 작업자(회차) | 자원 0/1/2 | 범위 | 국소 문제 | 원 아이디어 | 묶은 뒤 해법 | 출력 토큰 | 점검 | 모델 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Q-004 | A | 끝남 | 162/166 | 25 | 4 | 49 (5) | 11/22/19 | 9 | 6+5 | 164 | 32 | 1,619,263 | depth-2: not applicable; local: not applicable; tools: pass; input: pass | claude-haiku-4-5-20251001 |
| Q-004 | A 반복 | 실행 중 | 147/153 | 19 | 2 | 41 (5) | 11/27/34 | 19 | 6+5 | 150 | 21 | 1,512,607 | depth-2: not applicable; local: not applicable; tools: pass; input: pass; replay: 1/1 identical | claude-haiku-4-5-20251001 |
| Q-004 | B | 끝남 | 131/133 | 20 | 2 | 60 (7) | 11/22/19 | 9 | 6+0 | 114 | 30 | 1,514,660 | depth-2: not applicable; local: pass; tools: pass; input: pass; replay: 10/10 identical | claude-haiku-4-5-20251001 |
| Q-004 | C | 실행 중 | 170/174 | 30 | 3 | 64 (8) | 10/25/0 | 9 | 6+6 | 161 | 28 | 1,790,530 | depth-2: pass; local: not applicable; tools: pass; input: pass; replay: 1/1 identical | claude-haiku-4-5-20251001 |
| Q-004 | D | 끝남 | 120/122 | 20 | 2 | 45 (6) | 10/25/0 | 9 | 6+1 | 114 | 19 | 1,408,853 | depth-2: pass; local: violation; tools: pass; input: pass; replay: 10/11 identical | claude-haiku-4-5-20251001 |
| Q-001 | A | 끝남 | 198/199 | 18 | 1 | 55 (6) | 14/28/41 | 14 | 6+6 | 197 | 92 | 1,836,523 | depth-2: not applicable; local: not applicable; tools: pass; input: pass | claude-haiku-4-5-20251001 |
| Q-001 | A 반복 | 실행 중 | 120/138 | 28 | 1 | 41 (5) | 12/21/38 | 8 | 5+6 | 164 | 39 | 1,353,998 | depth-2: not applicable; local: not applicable; tools: pass; input: pass; replay: 2/2 identical | claude-haiku-4-5-20251001 |
| Q-001 | C | 끝남 | 118/120 | 11 | 2 | 41 (5) | 17/33/0 | 12 | 6+3 | 107 | 18 | 1,160,310 | depth-2: pass; local: not applicable; tools: pass; input: pass; replay: 2/2 identical | claude-haiku-4-5-20251001 |
| Q-001 | D | 실행 중 | 99/109 | 13 | 1 | 35 (6) | 17/33/0 | 12 | 6+0 | 84 | 14 | 1,209,260 | depth-2: pass; local: pass; tools: pass; input: pass; replay: 11/11 identical | claude-haiku-4-5-20251001,claude-sonnet-5-6 |
| Q-001 | B | 실행 중 | 97/105 | 13 | 3 | 41 (5) | 14/28/41 | 14 | 6+0 | 115 | 24 | 1,092,035 | depth-2: not applicable; local: pass; tools: pass; input: pass; replay: 11/11 identical | claude-haiku-4-5-20251001,claude-sonnet-5-6 |
| Q-007 | A | 실행 중 | 122/124 | 10 | 0 | 29 (4) | 10/29/24 | 12 | 5+6 | 176 | 22 | 774,300 | depth-2: not applicable; local: not applicable; tools: pass; input: pass | claude-haiku-4-5-20251001 |
| Q-003 | A | 실행 중 | 140/156 | 32 | 6 | 39 (4) | 24/43/35 | 20 | 9+3 | 232 | 51 | 879,673 | depth-2: not applicable; local: not applicable; tools: pass; input: pass | claude-haiku-4-5-20251001 |
| Q-006 | A | 실행 중 | 73/76 | 5 | 0 | 32 (4) | 12/13/15 | 7 | 4+4 | 105 | 23 | 599,025 | depth-2: not applicable; local: not applicable; tools: pass; input: pass | claude-haiku-4-5-20251001 |
| Q-013 | A | 실행 중 | 116/141 | 16 | 1 | 39 (4) | 15/44/67 | 19 | 6+5 | 182 | 20 | 970,323 | depth-2: not applicable; local: not applicable; tools: pass; input: pass | claude-haiku-4-5-20251001 |
