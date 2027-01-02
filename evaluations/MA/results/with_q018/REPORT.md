# 모듈별 정확도 결과

비율은 심사 세 회의 다수결을 표본 전체로 모은 값이다. Wilson 구간은 항목이 서로 독립이라고 본 95% 구간이고, 부트스트랩 구간은 문항을 다시 뽑은 95% 구간(10,000회)이다. 한 문항 안의 항목은 서로 닮으므로 논문에는 문항 부트스트랩 구간을 앞세운다. 모집단 가중은 문항마다 표본이 나온 전체 항목 수로 가중한 값이다. "낮은 일치"는 그 값이 기대는 기준 가운데 Fleiss의 카파가 0.6보다 낮은 것이 있다는 표시다.

## MA-01 문제 재정의

### 정규 20문항

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| frame | goal kept | 20 | 20 | 100.0 | 83.9 | 100.0 | 20 | 100.0 | 100.0 | 100.0 | 0 |  |
| frame | fixed conditions kept | 20 | 19 | 95.0 | 76.4 | 99.1 | 20 | 85.0 | 100.0 | 95.0 | 0 |  |
| frame | nothing added | 20 | 16 | 80.0 | 58.4 | 91.9 | 20 | 60.0 | 95.0 | 80.0 | 0 |  |
| frame | all harms covered | 20 | 13 | 65.0 | 43.3 | 81.9 | 20 | 45.0 | 85.0 | 65.0 | 0 |  |
| problem | faithful | 63 | 53 | 84.1 | 73.2 | 91.1 | 20 | 69.5 | 95.4 | 84.1 | 0 |  |
| problem | lane = judge | 63 | 54 | 85.7 | 75.0 | 92.3 | 20 | 74.2 | 96.6 | 85.7 | 0 |  |
| problem | lane = judge or both | 63 | 54 | 85.7 | 75.0 | 92.3 | 20 | 74.3 | 96.7 | 85.7 | 0 |  |
| problem_pair | distinct | 89 | 85 | 95.5 | 89.0 | 98.2 | 18 | 90.9 | 100.0 | 95.5 | 0 |  |

### Q-018(본문에서 따라가는 예, 따로 냄)

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| frame | goal kept | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  | 100.0 | 0 |  |
| frame | fixed conditions kept | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  | 100.0 | 0 |  |
| frame | nothing added | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  | 100.0 | 0 |  |
| frame | all harms covered | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  | 100.0 | 0 |  |
| problem | faithful | 12 | 9 | 75.0 | 46.8 | 91.1 | 1 |  |  | 75.0 | 0 |  |
| problem | lane = judge | 12 | 12 | 100.0 | 75.8 | 100.0 | 1 |  |  | 100.0 | 0 |  |
| problem | lane = judge or both | 12 | 12 | 100.0 | 75.8 | 100.0 | 1 |  |  | 100.0 | 0 |  |
| problem_pair | distinct | 66 | 64 | 97.0 | 89.6 | 99.2 | 1 |  |  | 97.0 | 0 |  |

### 나누어 본 값

| 묶음 | 항목 | 판정 | 기준 | 값 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exception | problem | faithful | lane | biz | 5 | 2 | 40.0 | 11.8 | 76.9 | 1 |  |  |  |
| exception | problem | faithful | lane | eng | 7 | 7 | 100.0 | 64.6 | 100.0 | 1 |  |  |  |
| exception | problem | lane = judge | lane | biz | 5 | 5 | 100.0 | 56.6 | 100.0 | 1 |  |  |  |
| exception | problem | lane = judge | lane | eng | 7 | 7 | 100.0 | 64.6 | 100.0 | 1 |  |  |  |
| exception | problem | lane = judge or both | lane | biz | 5 | 5 | 100.0 | 56.6 | 100.0 | 1 |  |  |  |
| exception | problem | lane = judge or both | lane | eng | 7 | 7 | 100.0 | 64.6 | 100.0 | 1 |  |  |  |
| regular | problem | faithful | solved | False | 7 | 6 | 85.7 | 48.7 | 97.4 | 7 | 57.1 | 100.0 |  |
| regular | problem | faithful | solved | True | 56 | 47 | 83.9 | 72.2 | 91.3 | 20 | 68.5 | 96.4 |  |
| regular | problem | faithful | lane | biz | 10 | 10 | 100.0 | 72.2 | 100.0 | 4 | 100.0 | 100.0 |  |
| regular | problem | faithful | lane | eng | 53 | 43 | 81.1 | 68.6 | 89.4 | 20 | 65.5 | 94.5 |  |
| regular | problem | lane = judge | solved | False | 7 | 6 | 85.7 | 48.7 | 97.4 | 7 | 57.1 | 100.0 |  |
| regular | problem | lane = judge | solved | True | 56 | 48 | 85.7 | 74.3 | 92.6 | 20 | 74.5 | 96.3 |  |
| regular | problem | lane = judge | lane | biz | 10 | 1 | 10.0 | 1.8 | 40.4 | 4 | 0.0 | 27.3 |  |
| regular | problem | lane = judge | lane | eng | 53 | 53 | 100.0 | 93.2 | 100.0 | 20 | 100.0 | 100.0 |  |
| regular | problem | lane = judge or both | solved | False | 7 | 6 | 85.7 | 48.7 | 97.4 | 7 | 57.1 | 100.0 |  |
| regular | problem | lane = judge or both | solved | True | 56 | 48 | 85.7 | 74.3 | 92.6 | 20 | 74.5 | 96.3 |  |
| regular | problem | lane = judge or both | lane | biz | 10 | 1 | 10.0 | 1.8 | 40.4 | 4 | 0.0 | 27.3 |  |
| regular | problem | lane = judge or both | lane | eng | 53 | 53 | 100.0 | 93.2 | 100.0 | 20 | 100.0 | 100.0 |  |

### 경로 분류의 대조표

| 묶음 | 시스템 | 심사자 | n | 낮은 일치 |
| --- | --- | --- | --- | --- |
| exception | biz | biz | 5 |  |
| exception | eng | eng | 7 |  |
| regular | biz | biz | 1 |  |
| regular | biz | eng | 9 |  |
| regular | eng | eng | 53 |  |

## MA-02 자원과 범위

### 정규 20문항

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| scope_label | coherent and relevant | 300 | 248 | 82.7 | 78.0 | 86.5 | 20 | 76.3 | 88.9 | 81.2 | 0 |  |
| scope_label | coherent region | 300 | 281 | 93.7 | 90.3 | 95.9 | 20 | 91.0 | 96.4 | 92.9 | 0 |  |
| scope_label | relevant | 300 | 261 | 87.0 | 82.7 | 90.3 | 20 | 81.5 | 92.4 | 86.0 | 0 |  |
| scope_label | level = judge | 298 | 174 | 58.4 | 52.7 | 63.8 | 20 | 51.3 | 64.4 | 61.4 | 2 |  |
| scope_label | level = judge or unclear | 298 | 174 | 58.4 | 52.7 | 63.8 | 20 | 51.4 | 64.4 | 61.4 | 2 |  |

### Q-018(본문에서 따라가는 예, 따로 냄)

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| scope_label | coherent and relevant | 130 | 91 | 70.0 | 61.6 | 77.2 | 1 |  |  | 70.0 | 0 |  |
| scope_label | coherent region | 130 | 116 | 89.2 | 82.7 | 93.5 | 1 |  |  | 89.2 | 0 |  |
| scope_label | relevant | 130 | 101 | 77.7 | 69.8 | 84.0 | 1 |  |  | 77.7 | 0 |  |
| scope_label | level = judge | 130 | 72 | 55.4 | 46.8 | 63.7 | 1 |  |  | 55.4 | 0 |  |
| scope_label | level = judge or unclear | 130 | 72 | 55.4 | 46.8 | 63.7 | 1 |  |  | 55.4 | 0 |  |

### 나누어 본 값

| 묶음 | 항목 | 판정 | 기준 | 값 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exception | scope_label | coherent and relevant | level | SUB | 51 | 38 | 74.5 | 61.1 | 84.5 | 1 |  |  |  |
| exception | scope_label | coherent and relevant | level | SUPER | 40 | 22 | 55.0 | 39.8 | 69.3 | 1 |  |  |  |
| exception | scope_label | coherent and relevant | level | TARGET | 39 | 31 | 79.5 | 64.5 | 89.2 | 1 |  |  |  |
| exception | scope_label | coherent and relevant | lane | biz | 61 | 47 | 77.0 | 65.1 | 85.8 | 1 |  |  |  |
| exception | scope_label | coherent and relevant | lane | eng | 69 | 44 | 63.8 | 52.0 | 74.1 | 1 |  |  |  |
| exception | scope_label | coherent region | level | SUB | 51 | 48 | 94.1 | 84.1 | 98.0 | 1 |  |  |  |
| exception | scope_label | coherent region | level | SUPER | 40 | 31 | 77.5 | 62.5 | 87.7 | 1 |  |  |  |
| exception | scope_label | coherent region | level | TARGET | 39 | 37 | 94.9 | 83.1 | 98.6 | 1 |  |  |  |
| exception | scope_label | coherent region | lane | biz | 61 | 52 | 85.2 | 74.3 | 92.0 | 1 |  |  |  |
| exception | scope_label | coherent region | lane | eng | 69 | 64 | 92.8 | 84.1 | 96.9 | 1 |  |  |  |
| exception | scope_label | relevant | level | SUB | 51 | 40 | 78.4 | 65.4 | 87.5 | 1 |  |  |  |
| exception | scope_label | relevant | level | SUPER | 40 | 28 | 70.0 | 54.6 | 81.9 | 1 |  |  |  |
| exception | scope_label | relevant | level | TARGET | 39 | 33 | 84.6 | 70.3 | 92.8 | 1 |  |  |  |
| exception | scope_label | relevant | lane | biz | 61 | 55 | 90.2 | 80.2 | 95.4 | 1 |  |  |  |
| exception | scope_label | relevant | lane | eng | 69 | 46 | 66.7 | 54.9 | 76.6 | 1 |  |  |  |
| exception | scope_label | level = judge | level | SUB | 51 | 40 | 78.4 | 65.4 | 87.5 | 1 |  |  |  |
| exception | scope_label | level = judge | level | SUPER | 40 | 29 | 72.5 | 57.2 | 83.9 | 1 |  |  |  |
| exception | scope_label | level = judge | level | TARGET | 39 | 3 | 7.7 | 2.7 | 20.3 | 1 |  |  |  |
| exception | scope_label | level = judge | lane | biz | 61 | 39 | 63.9 | 51.4 | 74.8 | 1 |  |  |  |
| exception | scope_label | level = judge | lane | eng | 69 | 33 | 47.8 | 36.5 | 59.4 | 1 |  |  |  |
| exception | scope_label | level = judge or unclear | level | SUB | 51 | 40 | 78.4 | 65.4 | 87.5 | 1 |  |  |  |
| exception | scope_label | level = judge or unclear | level | SUPER | 40 | 29 | 72.5 | 57.2 | 83.9 | 1 |  |  |  |
| exception | scope_label | level = judge or unclear | level | TARGET | 39 | 3 | 7.7 | 2.7 | 20.3 | 1 |  |  |  |
| exception | scope_label | level = judge or unclear | lane | biz | 61 | 39 | 63.9 | 51.4 | 74.8 | 1 |  |  |  |
| exception | scope_label | level = judge or unclear | lane | eng | 69 | 33 | 47.8 | 36.5 | 59.4 | 1 |  |  |  |
| regular | scope_label | coherent and relevant | level | SUB | 131 | 112 | 85.5 | 78.5 | 90.5 | 20 | 77.0 | 92.2 |  |
| regular | scope_label | coherent and relevant | level | SUPER | 56 | 36 | 64.3 | 51.2 | 75.5 | 17 | 46.3 | 80.6 |  |
| regular | scope_label | coherent and relevant | level | TARGET | 113 | 100 | 88.5 | 81.3 | 93.2 | 20 | 81.4 | 94.4 |  |
| regular | scope_label | coherent and relevant | lane | biz | 35 | 24 | 68.6 | 52.0 | 81.4 | 4 | 40.0 | 90.0 |  |
| regular | scope_label | coherent and relevant | lane | eng | 265 | 224 | 84.5 | 79.7 | 88.4 | 20 | 78.4 | 90.3 |  |
| regular | scope_label | coherent region | level | SUB | 131 | 127 | 96.9 | 92.4 | 98.8 | 20 | 93.1 | 100.0 |  |
| regular | scope_label | coherent region | level | SUPER | 56 | 43 | 76.8 | 64.2 | 85.9 | 17 | 63.0 | 88.5 |  |
| regular | scope_label | coherent region | level | TARGET | 113 | 111 | 98.2 | 93.8 | 99.5 | 20 | 95.4 | 100.0 |  |
| regular | scope_label | coherent region | lane | biz | 35 | 30 | 85.7 | 70.6 | 93.7 | 4 | 74.2 | 94.1 |  |
| regular | scope_label | coherent region | lane | eng | 265 | 251 | 94.7 | 91.3 | 96.8 | 20 | 92.0 | 97.3 |  |
| regular | scope_label | relevant | level | SUB | 131 | 114 | 87.0 | 80.2 | 91.7 | 20 | 80.0 | 93.2 |  |
| regular | scope_label | relevant | level | SUPER | 56 | 45 | 80.4 | 68.2 | 88.7 | 17 | 66.7 | 91.7 |  |
| regular | scope_label | relevant | level | TARGET | 113 | 102 | 90.3 | 83.4 | 94.5 | 20 | 83.8 | 95.6 |  |
| regular | scope_label | relevant | lane | biz | 35 | 27 | 77.1 | 61.0 | 87.9 | 4 | 46.7 | 100.0 |  |
| regular | scope_label | relevant | lane | eng | 265 | 234 | 88.3 | 83.9 | 91.6 | 20 | 82.9 | 93.4 |  |
| regular | scope_label | level = judge | level | SUB | 131 | 94 | 71.8 | 63.5 | 78.8 | 20 | 59.4 | 82.1 |  |
| regular | scope_label | level = judge | level | SUPER | 55 | 39 | 70.9 | 57.9 | 81.2 | 17 | 54.7 | 87.2 |  |
| regular | scope_label | level = judge | level | TARGET | 112 | 41 | 36.6 | 28.3 | 45.8 | 20 | 27.5 | 47.2 |  |
| regular | scope_label | level = judge | lane | biz | 35 | 18 | 51.4 | 35.6 | 67.0 | 4 | 36.7 | 60.0 |  |
| regular | scope_label | level = judge | lane | eng | 263 | 156 | 59.3 | 53.3 | 65.1 | 20 | 51.4 | 66.4 |  |
| regular | scope_label | level = judge or unclear | level | SUB | 131 | 94 | 71.8 | 63.5 | 78.8 | 20 | 59.3 | 81.7 |  |
| regular | scope_label | level = judge or unclear | level | SUPER | 55 | 39 | 70.9 | 57.9 | 81.2 | 17 | 54.8 | 87.2 |  |
| regular | scope_label | level = judge or unclear | level | TARGET | 112 | 41 | 36.6 | 28.3 | 45.8 | 20 | 27.5 | 47.1 |  |
| regular | scope_label | level = judge or unclear | lane | biz | 35 | 18 | 51.4 | 35.6 | 67.0 | 4 | 36.7 | 60.0 |  |
| regular | scope_label | level = judge or unclear | lane | eng | 263 | 156 | 59.3 | 53.3 | 65.1 | 20 | 51.6 | 66.4 |  |

## MA-03 추가 국소 문제

### 정규 20문항

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| additional | grounded | 346 | 291 | 84.1 | 79.9 | 87.6 | 20 | 76.9 | 89.5 | 84.1 | 0 |  |
| additional | ideal fits problem | 346 | 288 | 83.2 | 78.9 | 86.8 | 20 | 80.0 | 86.0 | 83.2 | 0 |  |
| additional | both | 346 | 244 | 70.5 | 65.5 | 75.1 | 20 | 62.7 | 76.8 | 70.5 | 0 |  |
| original | grounded | 175 | 156 | 89.1 | 83.7 | 92.9 | 19 | 82.9 | 94.7 | 89.1 | 0 |  |
| original | ideal fits problem | 175 | 154 | 88.0 | 82.4 | 92.0 | 19 | 84.1 | 92.0 | 88.0 | 0 |  |
| original | both | 175 | 136 | 77.7 | 71.0 | 83.2 | 19 | 72.3 | 83.3 | 77.7 | 0 |  |
| additional_vs_original | distinct | 118 | 91 | 77.1 | 68.8 | 83.8 | 16 | 65.3 | 88.4 | 77.1 | 0 |  |
| same_row_control | distinct | 142 | 79 | 55.6 | 47.4 | 63.5 | 15 | 50.4 | 65.2 | 55.6 | 0 |  |

### Q-018(본문에서 따라가는 예, 따로 냄)

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| additional | grounded | 80 | 64 | 80.0 | 70.0 | 87.3 | 1 |  |  | 80.0 | 0 |  |
| additional | ideal fits problem | 80 | 61 | 76.2 | 65.9 | 84.2 | 1 |  |  | 76.2 | 0 |  |
| additional | both | 80 | 49 | 61.3 | 50.3 | 71.2 | 1 |  |  | 61.3 | 0 |  |
| original | grounded | 47 | 42 | 89.4 | 77.4 | 95.4 | 1 |  |  | 89.4 | 0 |  |
| original | ideal fits problem | 47 | 39 | 83.0 | 69.9 | 91.1 | 1 |  |  | 83.0 | 0 |  |
| original | both | 47 | 34 | 72.3 | 58.2 | 83.1 | 1 |  |  | 72.3 | 0 |  |
| additional_vs_original | distinct | 23 | 20 | 87.0 | 67.9 | 95.5 | 1 |  |  | 87.0 | 0 |  |
| same_row_control | distinct | 17 | 8 | 47.1 | 26.2 | 69.0 | 1 |  |  | 47.1 | 0 |  |

### 나누어 본 값

| 묶음 | 항목 | 판정 | 기준 | 값 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exception | additional | grounded | level | SUB | 33 | 24 | 72.7 | 55.8 | 84.9 | 1 |  |  |  |
| exception | additional | grounded | level | SUPER | 21 | 18 | 85.7 | 65.4 | 95.0 | 1 |  |  |  |
| exception | additional | grounded | level | TARGET | 26 | 22 | 84.6 | 66.5 | 93.8 | 1 |  |  |  |
| exception | additional | grounded | lane | biz | 37 | 32 | 86.5 | 72.0 | 94.1 | 1 |  |  |  |
| exception | additional | grounded | lane | eng | 43 | 32 | 74.4 | 59.8 | 85.1 | 1 |  |  |  |
| exception | additional | ideal fits problem | level | SUB | 33 | 28 | 84.8 | 69.1 | 93.3 | 1 |  |  |  |
| exception | additional | ideal fits problem | level | SUPER | 21 | 14 | 66.7 | 45.4 | 82.8 | 1 |  |  |  |
| exception | additional | ideal fits problem | level | TARGET | 26 | 19 | 73.1 | 53.9 | 86.3 | 1 |  |  |  |
| exception | additional | ideal fits problem | lane | biz | 37 | 27 | 73.0 | 57.0 | 84.6 | 1 |  |  |  |
| exception | additional | ideal fits problem | lane | eng | 43 | 34 | 79.1 | 64.8 | 88.6 | 1 |  |  |  |
| exception | additional | both | level | SUB | 33 | 22 | 66.7 | 49.6 | 80.2 | 1 |  |  |  |
| exception | additional | both | level | SUPER | 21 | 12 | 57.1 | 36.5 | 75.5 | 1 |  |  |  |
| exception | additional | both | level | TARGET | 26 | 15 | 57.7 | 38.9 | 74.5 | 1 |  |  |  |
| exception | additional | both | lane | biz | 37 | 24 | 64.9 | 48.8 | 78.2 | 1 |  |  |  |
| exception | additional | both | lane | eng | 43 | 25 | 58.1 | 43.3 | 71.6 | 1 |  |  |  |
| exception | original | grounded | level | SUB | 25 | 22 | 88.0 | 70.0 | 95.8 | 1 |  |  |  |
| exception | original | grounded | level | SUPER | 9 | 8 | 88.9 | 56.5 | 98.0 | 1 |  |  |  |
| exception | original | grounded | level | TARGET | 13 | 12 | 92.3 | 66.7 | 98.6 | 1 |  |  |  |
| exception | original | grounded | lane | biz | 22 | 20 | 90.9 | 72.2 | 97.5 | 1 |  |  |  |
| exception | original | grounded | lane | eng | 25 | 22 | 88.0 | 70.0 | 95.8 | 1 |  |  |  |
| exception | original | ideal fits problem | level | SUB | 25 | 22 | 88.0 | 70.0 | 95.8 | 1 |  |  |  |
| exception | original | ideal fits problem | level | SUPER | 9 | 7 | 77.8 | 45.3 | 93.7 | 1 |  |  |  |
| exception | original | ideal fits problem | level | TARGET | 13 | 10 | 76.9 | 49.7 | 91.8 | 1 |  |  |  |
| exception | original | ideal fits problem | lane | biz | 22 | 18 | 81.8 | 61.5 | 92.7 | 1 |  |  |  |
| exception | original | ideal fits problem | lane | eng | 25 | 21 | 84.0 | 65.3 | 93.6 | 1 |  |  |  |
| exception | original | both | level | SUB | 25 | 19 | 76.0 | 56.6 | 88.5 | 1 |  |  |  |
| exception | original | both | level | SUPER | 9 | 6 | 66.7 | 35.4 | 87.9 | 1 |  |  |  |
| exception | original | both | level | TARGET | 13 | 9 | 69.2 | 42.4 | 87.3 | 1 |  |  |  |
| exception | original | both | lane | biz | 22 | 16 | 72.7 | 51.8 | 86.8 | 1 |  |  |  |
| exception | original | both | lane | eng | 25 | 18 | 72.0 | 52.4 | 85.7 | 1 |  |  |  |
| exception | additional_vs_original | distinct | lane | biz | 11 | 10 | 90.9 | 62.3 | 98.4 | 1 |  |  |  |
| exception | additional_vs_original | distinct | lane | eng | 12 | 10 | 83.3 | 55.2 | 95.3 | 1 |  |  |  |
| exception | same_row_control | distinct | lane | biz | 8 | 5 | 62.5 | 30.6 | 86.3 | 1 |  |  |  |
| exception | same_row_control | distinct | lane | eng | 9 | 3 | 33.3 | 12.1 | 64.6 | 1 |  |  |  |
| regular | additional | grounded | level | SUB | 139 | 113 | 81.3 | 74.0 | 86.9 | 18 | 72.0 | 88.6 |  |
| regular | additional | grounded | level | SUPER | 71 | 61 | 85.9 | 76.0 | 92.2 | 17 | 75.4 | 93.7 |  |
| regular | additional | grounded | level | TARGET | 136 | 117 | 86.0 | 79.2 | 90.9 | 20 | 77.5 | 91.6 |  |
| regular | additional | grounded | lane | biz | 59 | 44 | 74.6 | 62.2 | 83.9 | 4 | 68.0 | 86.7 |  |
| regular | additional | grounded | lane | eng | 287 | 247 | 86.1 | 81.6 | 89.6 | 20 | 78.5 | 90.7 |  |
| regular | additional | ideal fits problem | level | SUB | 139 | 110 | 79.1 | 71.6 | 85.1 | 18 | 69.2 | 86.0 |  |
| regular | additional | ideal fits problem | level | SUPER | 71 | 60 | 84.5 | 74.3 | 91.1 | 17 | 75.4 | 90.8 |  |
| regular | additional | ideal fits problem | level | TARGET | 136 | 118 | 86.8 | 80.0 | 91.5 | 20 | 83.0 | 91.2 |  |
| regular | additional | ideal fits problem | lane | biz | 59 | 51 | 86.4 | 75.5 | 93.0 | 4 | 78.6 | 92.0 |  |
| regular | additional | ideal fits problem | lane | eng | 287 | 237 | 82.6 | 77.8 | 86.5 | 20 | 77.8 | 86.0 |  |
| regular | additional | both | level | SUB | 139 | 89 | 64.0 | 55.8 | 71.5 | 18 | 52.4 | 72.7 |  |
| regular | additional | both | level | SUPER | 71 | 52 | 73.2 | 61.9 | 82.1 | 17 | 57.1 | 84.3 |  |
| regular | additional | both | level | TARGET | 136 | 103 | 75.7 | 67.9 | 82.2 | 20 | 68.4 | 81.9 |  |
| regular | additional | both | lane | biz | 59 | 38 | 64.4 | 51.7 | 75.4 | 4 | 61.4 | 73.3 |  |
| regular | additional | both | lane | eng | 287 | 206 | 71.8 | 66.3 | 76.7 | 20 | 62.5 | 77.9 |  |
| regular | original | grounded | level | SUB | 75 | 70 | 93.3 | 85.3 | 97.1 | 17 | 88.1 | 98.3 |  |
| regular | original | grounded | level | SUPER | 30 | 28 | 93.3 | 78.7 | 98.2 | 13 | 82.1 | 100.0 |  |
| regular | original | grounded | level | TARGET | 70 | 58 | 82.9 | 72.4 | 89.9 | 18 | 71.7 | 93.4 |  |
| regular | original | grounded | lane | biz | 30 | 28 | 93.3 | 78.7 | 98.2 | 4 | 90.0 | 100.0 |  |
| regular | original | grounded | lane | eng | 145 | 128 | 88.3 | 82.0 | 92.5 | 19 | 78.8 | 95.0 |  |
| regular | original | ideal fits problem | level | SUB | 75 | 66 | 88.0 | 78.7 | 93.6 | 17 | 80.0 | 94.1 |  |
| regular | original | ideal fits problem | level | SUPER | 30 | 28 | 93.3 | 78.7 | 98.2 | 13 | 82.1 | 100.0 |  |
| regular | original | ideal fits problem | level | TARGET | 70 | 60 | 85.7 | 75.7 | 92.1 | 18 | 76.8 | 95.6 |  |
| regular | original | ideal fits problem | lane | biz | 30 | 23 | 76.7 | 59.1 | 88.2 | 4 | 50.0 | 89.6 |  |
| regular | original | ideal fits problem | lane | eng | 145 | 131 | 90.3 | 84.4 | 94.2 | 19 | 87.3 | 94.6 |  |
| regular | original | both | level | SUB | 75 | 62 | 82.7 | 72.6 | 89.6 | 17 | 74.7 | 90.4 |  |
| regular | original | both | level | SUPER | 30 | 26 | 86.7 | 70.3 | 94.7 | 13 | 71.4 | 97.1 |  |
| regular | original | both | level | TARGET | 70 | 48 | 68.6 | 57.0 | 78.2 | 18 | 58.7 | 79.6 |  |
| regular | original | both | lane | biz | 30 | 22 | 73.3 | 55.6 | 85.8 | 4 | 50.0 | 83.3 |  |
| regular | original | both | lane | eng | 145 | 114 | 78.6 | 71.3 | 84.5 | 19 | 71.1 | 85.5 |  |
| regular | additional_vs_original | distinct | lane | biz | 24 | 20 | 83.3 | 64.1 | 93.3 | 3 | 73.3 | 100.0 |  |
| regular | additional_vs_original | distinct | lane | eng | 94 | 71 | 75.5 | 66.0 | 83.1 | 16 | 61.1 | 89.4 |  |
| regular | same_row_control | distinct | lane | biz | 30 | 19 | 63.3 | 45.5 | 78.1 | 4 | 47.4 | 76.2 |  |
| regular | same_row_control | distinct | lane | eng | 112 | 60 | 53.6 | 44.4 | 62.5 | 13 | 48.8 | 64.9 |  |

### 두 묶음의 차이(정규 20문항)

| 비교 | 차이(퍼센트포인트) | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | n(앞) | n(뒤) | 문항 수 | 문항별 차이의 평균 | 하한 | 상한 | 두 묶음에 다 있는 문항 | 앞에만 있는 문항 | 뒤에만 있는 문항 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MA-03 additional vs original pairs minus same-row control | 21.5 | 8.6 | 33.2 | 118 | 142 | 18 | 8.0 | -6.8 | 22.5 | 13 | Q-001 Q-012 Q-030 | Q-008 Q-032 |  |
| MA-03 grounded: additional minus original | -5.0 | -12.0 | 0.6 | 346 | 175 | 20 | -12.8 | -25.2 | 0.1 | 19 | Q-008 |  |  |

## MA-04 병합

**형식을 가리지 않은 심사의 값이며 최종이 아니다.** 두 글의 줄바꿈만으로 시스템의 병합 여부를 가려낼 수 있었다(METHOD.md 5절).

### 정규 20문항

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| also_covers | same solution | 300 | 36 | 12.0 | 8.8 | 16.2 | 16 | 7.5 | 16.7 | 11.8 | 0 |  |
| also_covers | same or overlapping | 300 | 161 | 53.7 | 48.0 | 59.2 | 16 | 47.1 | 60.1 | 52.9 | 0 |  |
| also_covers | different | 300 | 139 | 46.3 | 40.8 | 52.0 | 16 | 40.1 | 52.4 | 47.1 | 0 |  |
| also_covers | different or overlapping | 300 | 264 | 88.0 | 83.8 | 91.2 | 16 | 83.3 | 92.4 | 88.2 | 0 |  |
| nearest_neighbour | same solution | 400 | 38 | 9.5 | 7.0 | 12.8 | 20 | 6.4 | 12.8 | 11.4 | 0 |  |
| nearest_neighbour | same or overlapping | 400 | 233 | 58.2 | 53.4 | 63.0 | 20 | 51.2 | 65.6 | 63.0 | 0 |  |
| nearest_neighbour | different | 400 | 167 | 41.8 | 37.0 | 46.6 | 20 | 34.4 | 48.8 | 37.0 | 0 |  |
| nearest_neighbour | different or overlapping | 400 | 362 | 90.5 | 87.2 | 93.0 | 20 | 87.3 | 93.7 | 88.6 | 0 |  |
| other_version | same solution | 400 | 41 | 10.2 | 7.6 | 13.6 | 20 | 7.2 | 13.5 | 10.2 | 0 |  |
| other_version | same or overlapping | 400 | 217 | 54.2 | 49.4 | 59.1 | 20 | 47.8 | 60.8 | 53.0 | 0 |  |
| other_version | different | 400 | 183 | 45.8 | 40.9 | 50.6 | 20 | 39.2 | 52.2 | 47.0 | 0 |  |
| other_version | different or overlapping | 400 | 359 | 89.8 | 86.4 | 92.4 | 20 | 86.5 | 92.8 | 89.8 | 0 |  |
| random_control | same solution | 60 | 0 | 0.0 | 0.0 | 6.0 | 20 | 0.0 | 0.0 | 0.0 | 0 |  |
| random_control | same or overlapping | 60 | 5 | 8.3 | 3.6 | 18.1 | 20 | 1.7 | 16.7 | 8.3 | 0 |  |
| random_control | different | 60 | 55 | 91.7 | 81.9 | 96.4 | 20 | 83.3 | 98.3 | 91.7 | 0 |  |
| random_control | different or overlapping | 60 | 60 | 100.0 | 94.0 | 100.0 | 20 | 100.0 | 100.0 | 100.0 | 0 |  |

### Q-018(본문에서 따라가는 예, 따로 냄)

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| also_covers | same solution | 100 | 6 | 6.0 | 2.8 | 12.5 | 1 |  |  | 6.0 | 0 |  |
| also_covers | same or overlapping | 100 | 43 | 43.0 | 33.7 | 52.8 | 1 |  |  | 43.0 | 0 |  |
| also_covers | different | 100 | 57 | 57.0 | 47.2 | 66.3 | 1 |  |  | 57.0 | 0 |  |
| also_covers | different or overlapping | 100 | 94 | 94.0 | 87.5 | 97.2 | 1 |  |  | 94.0 | 0 |  |
| nearest_neighbour | same solution | 150 | 7 | 4.7 | 2.3 | 9.3 | 1 |  |  | 4.7 | 0 |  |
| nearest_neighbour | same or overlapping | 150 | 80 | 53.3 | 45.4 | 61.1 | 1 |  |  | 53.3 | 0 |  |
| nearest_neighbour | different | 150 | 70 | 46.7 | 38.9 | 54.6 | 1 |  |  | 46.7 | 0 |  |
| nearest_neighbour | different or overlapping | 150 | 143 | 95.3 | 90.7 | 97.7 | 1 |  |  | 95.3 | 0 |  |
| other_version | same solution | 150 | 7 | 4.7 | 2.3 | 9.3 | 1 |  |  | 4.7 | 0 |  |
| other_version | same or overlapping | 150 | 76 | 50.7 | 42.7 | 58.6 | 1 |  |  | 50.7 | 0 |  |
| other_version | different | 150 | 74 | 49.3 | 41.4 | 57.3 | 1 |  |  | 49.3 | 0 |  |
| other_version | different or overlapping | 150 | 143 | 95.3 | 90.7 | 97.7 | 1 |  |  | 95.3 | 0 |  |
| random_control | same solution | 60 | 0 | 0.0 | 0.0 | 6.0 | 1 |  |  | 0.0 | 0 |  |
| random_control | same or overlapping | 60 | 3 | 5.0 | 1.7 | 13.7 | 1 |  |  | 5.0 | 0 |  |
| random_control | different | 60 | 57 | 95.0 | 86.3 | 98.3 | 1 |  |  | 95.0 | 0 |  |
| random_control | different or overlapping | 60 | 60 | 100.0 | 94.0 | 100.0 | 1 |  |  | 100.0 | 0 |  |

### 나누어 본 값

| 묶음 | 항목 | 판정 | 기준 | 값 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exception | also_covers | same solution | lane | biz | 52 | 3 | 5.8 | 2.0 | 15.6 | 1 |  |  |  |
| exception | also_covers | same solution | lane | eng | 48 | 3 | 6.2 | 2.1 | 16.8 | 1 |  |  |  |
| exception | also_covers | same solution | group_size | 1-2 | 1 | 0 | 0.0 | 0.0 | 79.3 | 1 |  |  |  |
| exception | also_covers | same solution | group_size | 11+ | 84 | 5 | 6.0 | 2.6 | 13.2 | 1 |  |  |  |
| exception | also_covers | same solution | group_size | 3-5 | 4 | 1 | 25.0 | 4.6 | 69.9 | 1 |  |  |  |
| exception | also_covers | same solution | group_size | 6-10 | 11 | 0 | 0.0 | 0.0 | 25.9 | 1 |  |  |  |
| exception | also_covers | same or overlapping | lane | biz | 52 | 12 | 23.1 | 13.7 | 36.1 | 1 |  |  |  |
| exception | also_covers | same or overlapping | lane | eng | 48 | 31 | 64.6 | 50.4 | 76.6 | 1 |  |  |  |
| exception | also_covers | same or overlapping | group_size | 1-2 | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  |  |
| exception | also_covers | same or overlapping | group_size | 11+ | 84 | 38 | 45.2 | 35.0 | 55.9 | 1 |  |  |  |
| exception | also_covers | same or overlapping | group_size | 3-5 | 4 | 2 | 50.0 | 15.0 | 85.0 | 1 |  |  |  |
| exception | also_covers | same or overlapping | group_size | 6-10 | 11 | 2 | 18.2 | 5.1 | 47.7 | 1 |  |  |  |
| exception | also_covers | different | lane | biz | 52 | 40 | 76.9 | 63.9 | 86.3 | 1 |  |  |  |
| exception | also_covers | different | lane | eng | 48 | 17 | 35.4 | 23.4 | 49.6 | 1 |  |  |  |
| exception | also_covers | different | group_size | 1-2 | 1 | 0 | 0.0 | 0.0 | 79.3 | 1 |  |  |  |
| exception | also_covers | different | group_size | 11+ | 84 | 46 | 54.8 | 44.1 | 65.0 | 1 |  |  |  |
| exception | also_covers | different | group_size | 3-5 | 4 | 2 | 50.0 | 15.0 | 85.0 | 1 |  |  |  |
| exception | also_covers | different | group_size | 6-10 | 11 | 9 | 81.8 | 52.3 | 94.9 | 1 |  |  |  |
| exception | also_covers | different or overlapping | lane | biz | 52 | 49 | 94.2 | 84.4 | 98.0 | 1 |  |  |  |
| exception | also_covers | different or overlapping | lane | eng | 48 | 45 | 93.8 | 83.2 | 97.9 | 1 |  |  |  |
| exception | also_covers | different or overlapping | group_size | 1-2 | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  |  |
| exception | also_covers | different or overlapping | group_size | 11+ | 84 | 79 | 94.0 | 86.8 | 97.4 | 1 |  |  |  |
| exception | also_covers | different or overlapping | group_size | 3-5 | 4 | 3 | 75.0 | 30.1 | 95.4 | 1 |  |  |  |
| exception | also_covers | different or overlapping | group_size | 6-10 | 11 | 11 | 100.0 | 74.1 | 100.0 | 1 |  |  |  |
| exception | nearest_neighbour | same solution | lane | biz | 58 | 2 | 3.4 | 1.0 | 11.7 | 1 |  |  |  |
| exception | nearest_neighbour | same solution | lane | eng | 92 | 5 | 5.4 | 2.3 | 12.1 | 1 |  |  |  |
| exception | nearest_neighbour | same or overlapping | lane | biz | 58 | 34 | 58.6 | 45.8 | 70.4 | 1 |  |  |  |
| exception | nearest_neighbour | same or overlapping | lane | eng | 92 | 46 | 50.0 | 40.0 | 60.0 | 1 |  |  |  |
| exception | nearest_neighbour | different | lane | biz | 58 | 24 | 41.4 | 29.6 | 54.2 | 1 |  |  |  |
| exception | nearest_neighbour | different | lane | eng | 92 | 46 | 50.0 | 40.0 | 60.0 | 1 |  |  |  |
| exception | nearest_neighbour | different or overlapping | lane | biz | 58 | 56 | 96.6 | 88.3 | 99.0 | 1 |  |  |  |
| exception | nearest_neighbour | different or overlapping | lane | eng | 92 | 87 | 94.6 | 87.9 | 97.7 | 1 |  |  |  |
| exception | other_version | same solution | lane | biz | 80 | 6 | 7.5 | 3.5 | 15.4 | 1 |  |  |  |
| exception | other_version | same solution | lane | eng | 70 | 1 | 1.4 | 0.3 | 7.7 | 1 |  |  |  |
| exception | other_version | same solution | group_size | 1-2 | 19 | 1 | 5.3 | 0.9 | 24.6 | 1 |  |  |  |
| exception | other_version | same solution | group_size | 11+ | 33 | 3 | 9.1 | 3.1 | 23.6 | 1 |  |  |  |
| exception | other_version | same solution | group_size | 3-5 | 65 | 3 | 4.6 | 1.6 | 12.7 | 1 |  |  |  |
| exception | other_version | same solution | group_size | 6-10 | 33 | 0 | 0.0 | 0.0 | 10.4 | 1 |  |  |  |
| exception | other_version | same or overlapping | lane | biz | 80 | 37 | 46.2 | 35.7 | 57.1 | 1 |  |  |  |
| exception | other_version | same or overlapping | lane | eng | 70 | 39 | 55.7 | 44.1 | 66.8 | 1 |  |  |  |
| exception | other_version | same or overlapping | group_size | 1-2 | 19 | 10 | 52.6 | 31.7 | 72.7 | 1 |  |  |  |
| exception | other_version | same or overlapping | group_size | 11+ | 33 | 24 | 72.7 | 55.8 | 84.9 | 1 |  |  |  |
| exception | other_version | same or overlapping | group_size | 3-5 | 65 | 27 | 41.5 | 30.4 | 53.7 | 1 |  |  |  |
| exception | other_version | same or overlapping | group_size | 6-10 | 33 | 15 | 45.5 | 29.8 | 62.0 | 1 |  |  |  |
| exception | other_version | different | lane | biz | 80 | 43 | 53.8 | 42.9 | 64.3 | 1 |  |  |  |
| exception | other_version | different | lane | eng | 70 | 31 | 44.3 | 33.2 | 55.9 | 1 |  |  |  |
| exception | other_version | different | group_size | 1-2 | 19 | 9 | 47.4 | 27.3 | 68.3 | 1 |  |  |  |
| exception | other_version | different | group_size | 11+ | 33 | 9 | 27.3 | 15.1 | 44.2 | 1 |  |  |  |
| exception | other_version | different | group_size | 3-5 | 65 | 38 | 58.5 | 46.3 | 69.6 | 1 |  |  |  |
| exception | other_version | different | group_size | 6-10 | 33 | 18 | 54.5 | 38.0 | 70.2 | 1 |  |  |  |
| exception | other_version | different or overlapping | lane | biz | 80 | 74 | 92.5 | 84.6 | 96.5 | 1 |  |  |  |
| exception | other_version | different or overlapping | lane | eng | 70 | 69 | 98.6 | 92.3 | 99.7 | 1 |  |  |  |
| exception | other_version | different or overlapping | group_size | 1-2 | 19 | 18 | 94.7 | 75.4 | 99.1 | 1 |  |  |  |
| exception | other_version | different or overlapping | group_size | 11+ | 33 | 30 | 90.9 | 76.4 | 96.9 | 1 |  |  |  |
| exception | other_version | different or overlapping | group_size | 3-5 | 65 | 62 | 95.4 | 87.3 | 98.4 | 1 |  |  |  |
| exception | other_version | different or overlapping | group_size | 6-10 | 33 | 33 | 100.0 | 89.6 | 100.0 | 1 |  |  |  |
| exception | random_control | same solution | lane | biz | 23 | 0 | 0.0 | 0.0 | 14.3 | 1 |  |  |  |
| exception | random_control | same solution | lane | eng | 37 | 0 | 0.0 | -0.0 | 9.4 | 1 |  |  |  |
| exception | random_control | same or overlapping | lane | biz | 23 | 0 | 0.0 | 0.0 | 14.3 | 1 |  |  |  |
| exception | random_control | same or overlapping | lane | eng | 37 | 3 | 8.1 | 2.8 | 21.3 | 1 |  |  |  |
| exception | random_control | different | lane | biz | 23 | 23 | 100.0 | 85.7 | 100.0 | 1 |  |  |  |
| exception | random_control | different | lane | eng | 37 | 34 | 91.9 | 78.7 | 97.2 | 1 |  |  |  |
| exception | random_control | different or overlapping | lane | biz | 23 | 23 | 100.0 | 85.7 | 100.0 | 1 |  |  |  |
| exception | random_control | different or overlapping | lane | eng | 37 | 37 | 100.0 | 90.6 | 100.0 | 1 |  |  |  |
| regular | also_covers | same solution | lane | biz | 37 | 8 | 21.6 | 11.4 | 37.2 | 4 | 9.1 | 40.0 |  |
| regular | also_covers | same solution | lane | eng | 263 | 28 | 10.6 | 7.5 | 15.0 | 16 | 5.4 | 15.9 |  |
| regular | also_covers | same solution | group_size | 1-2 | 2 | 0 | 0.0 | 0.0 | 65.8 | 2 | 0.0 | 0.0 |  |
| regular | also_covers | same solution | group_size | 11+ | 241 | 29 | 12.0 | 8.5 | 16.7 | 15 | 7.2 | 17.4 |  |
| regular | also_covers | same solution | group_size | 3-5 | 5 | 1 | 20.0 | 3.6 | 62.4 | 3 | 0.0 | 50.0 |  |
| regular | also_covers | same solution | group_size | 6-10 | 52 | 6 | 11.5 | 5.4 | 23.0 | 13 | 2.2 | 21.6 |  |
| regular | also_covers | same or overlapping | lane | biz | 37 | 22 | 59.5 | 43.5 | 73.7 | 4 | 50.0 | 75.0 |  |
| regular | also_covers | same or overlapping | lane | eng | 263 | 139 | 52.9 | 46.8 | 58.8 | 16 | 45.2 | 60.3 |  |
| regular | also_covers | same or overlapping | group_size | 1-2 | 2 | 1 | 50.0 | 9.5 | 90.5 | 2 | 0.0 | 100.0 |  |
| regular | also_covers | same or overlapping | group_size | 11+ | 241 | 128 | 53.1 | 46.8 | 59.3 | 15 | 46.5 | 59.8 |  |
| regular | also_covers | same or overlapping | group_size | 3-5 | 5 | 3 | 60.0 | 23.1 | 88.2 | 3 | 0.0 | 100.0 |  |
| regular | also_covers | same or overlapping | group_size | 6-10 | 52 | 29 | 55.8 | 42.3 | 68.4 | 13 | 43.1 | 75.0 |  |
| regular | also_covers | different | lane | biz | 37 | 15 | 40.5 | 26.3 | 56.5 | 4 | 25.0 | 50.0 |  |
| regular | also_covers | different | lane | eng | 263 | 124 | 47.1 | 41.2 | 53.2 | 16 | 39.6 | 54.8 |  |
| regular | also_covers | different | group_size | 1-2 | 2 | 1 | 50.0 | 9.5 | 90.5 | 2 | 0.0 | 100.0 |  |
| regular | also_covers | different | group_size | 11+ | 241 | 113 | 46.9 | 40.7 | 53.2 | 15 | 39.8 | 53.4 |  |
| regular | also_covers | different | group_size | 3-5 | 5 | 2 | 40.0 | 11.8 | 76.9 | 3 | 0.0 | 100.0 |  |
| regular | also_covers | different | group_size | 6-10 | 52 | 23 | 44.2 | 31.6 | 57.7 | 13 | 25.0 | 56.9 |  |
| regular | also_covers | different or overlapping | lane | biz | 37 | 29 | 78.4 | 62.8 | 88.6 | 4 | 60.0 | 90.9 |  |
| regular | also_covers | different or overlapping | lane | eng | 263 | 235 | 89.4 | 85.0 | 92.5 | 16 | 84.1 | 94.5 |  |
| regular | also_covers | different or overlapping | group_size | 1-2 | 2 | 2 | 100.0 | 34.2 | 100.0 | 2 | 100.0 | 100.0 |  |
| regular | also_covers | different or overlapping | group_size | 11+ | 241 | 212 | 88.0 | 83.3 | 91.5 | 15 | 82.7 | 92.9 |  |
| regular | also_covers | different or overlapping | group_size | 3-5 | 5 | 4 | 80.0 | 37.6 | 96.4 | 3 | 50.0 | 100.0 |  |
| regular | also_covers | different or overlapping | group_size | 6-10 | 52 | 46 | 88.5 | 77.0 | 94.6 | 13 | 78.4 | 97.8 |  |
| regular | nearest_neighbour | same solution | lane | biz | 50 | 9 | 18.0 | 9.8 | 30.8 | 4 | 8.0 | 28.1 |  |
| regular | nearest_neighbour | same solution | lane | eng | 350 | 29 | 8.3 | 5.8 | 11.6 | 20 | 5.4 | 11.4 |  |
| regular | nearest_neighbour | same solution | similarity | 0.3-0.5 | 1 | 0 | 0.0 | 0.0 | 79.3 | 1 |  |  |  |
| regular | nearest_neighbour | same solution | similarity | <0.3 | 399 | 38 | 9.5 | 7.0 | 12.8 | 20 | 6.4 | 12.8 |  |
| regular | nearest_neighbour | same or overlapping | lane | biz | 50 | 38 | 76.0 | 62.6 | 85.7 | 4 | 54.3 | 93.0 |  |
| regular | nearest_neighbour | same or overlapping | lane | eng | 350 | 195 | 55.7 | 50.5 | 60.8 | 20 | 48.8 | 62.9 |  |
| regular | nearest_neighbour | same or overlapping | similarity | 0.3-0.5 | 1 | 0 | 0.0 | 0.0 | 79.3 | 1 |  |  |  |
| regular | nearest_neighbour | same or overlapping | similarity | <0.3 | 399 | 233 | 58.4 | 53.5 | 63.1 | 20 | 51.4 | 65.8 |  |
| regular | nearest_neighbour | different | lane | biz | 50 | 12 | 24.0 | 14.3 | 37.4 | 4 | 7.0 | 45.7 |  |
| regular | nearest_neighbour | different | lane | eng | 350 | 155 | 44.3 | 39.2 | 49.5 | 20 | 37.3 | 51.4 |  |
| regular | nearest_neighbour | different | similarity | 0.3-0.5 | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  |  |
| regular | nearest_neighbour | different | similarity | <0.3 | 399 | 166 | 41.6 | 36.9 | 46.5 | 20 | 34.3 | 48.9 |  |
| regular | nearest_neighbour | different or overlapping | lane | biz | 50 | 41 | 82.0 | 69.2 | 90.2 | 4 | 71.9 | 92.0 |  |
| regular | nearest_neighbour | different or overlapping | lane | eng | 350 | 321 | 91.7 | 88.4 | 94.2 | 20 | 88.7 | 94.7 |  |
| regular | nearest_neighbour | different or overlapping | similarity | 0.3-0.5 | 1 | 1 | 100.0 | 20.7 | 100.0 | 1 |  |  |  |
| regular | nearest_neighbour | different or overlapping | similarity | <0.3 | 399 | 361 | 90.5 | 87.2 | 93.0 | 20 | 87.2 | 93.6 |  |
| regular | other_version | same solution | lane | biz | 54 | 7 | 13.0 | 6.4 | 24.4 | 4 | 7.1 | 19.2 |  |
| regular | other_version | same solution | lane | eng | 346 | 34 | 9.8 | 7.1 | 13.4 | 20 | 6.7 | 13.3 |  |
| regular | other_version | same solution | group_size | 1-2 | 44 | 6 | 13.6 | 6.4 | 26.7 | 17 | 4.0 | 25.0 |  |
| regular | other_version | same solution | group_size | 11+ | 113 | 7 | 6.2 | 3.0 | 12.2 | 19 | 1.1 | 10.9 |  |
| regular | other_version | same solution | group_size | 3-5 | 163 | 15 | 9.2 | 5.7 | 14.6 | 20 | 4.0 | 15.0 |  |
| regular | other_version | same solution | group_size | 6-10 | 80 | 13 | 16.2 | 9.7 | 25.8 | 17 | 10.1 | 21.5 |  |
| regular | other_version | same or overlapping | lane | biz | 54 | 37 | 68.5 | 55.3 | 79.3 | 4 | 55.0 | 79.7 |  |
| regular | other_version | same or overlapping | lane | eng | 346 | 180 | 52.0 | 46.8 | 57.2 | 20 | 45.3 | 58.8 |  |
| regular | other_version | same or overlapping | group_size | 1-2 | 44 | 27 | 61.4 | 46.6 | 74.3 | 17 | 47.2 | 75.0 |  |
| regular | other_version | same or overlapping | group_size | 11+ | 113 | 45 | 39.8 | 31.3 | 49.0 | 19 | 29.3 | 52.5 |  |
| regular | other_version | same or overlapping | group_size | 3-5 | 163 | 101 | 62.0 | 54.3 | 69.1 | 20 | 53.1 | 70.5 |  |
| regular | other_version | same or overlapping | group_size | 6-10 | 80 | 44 | 55.0 | 44.1 | 65.4 | 17 | 44.7 | 65.8 |  |
| regular | other_version | different | lane | biz | 54 | 17 | 31.5 | 20.7 | 44.7 | 4 | 20.3 | 45.0 |  |
| regular | other_version | different | lane | eng | 346 | 166 | 48.0 | 42.8 | 53.2 | 20 | 41.3 | 54.6 |  |
| regular | other_version | different | group_size | 1-2 | 44 | 17 | 38.6 | 25.7 | 53.4 | 17 | 25.0 | 52.9 |  |
| regular | other_version | different | group_size | 11+ | 113 | 68 | 60.2 | 51.0 | 68.7 | 19 | 47.6 | 70.6 |  |
| regular | other_version | different | group_size | 3-5 | 163 | 62 | 38.0 | 30.9 | 45.7 | 20 | 29.5 | 46.9 |  |
| regular | other_version | different | group_size | 6-10 | 80 | 36 | 45.0 | 34.6 | 55.9 | 17 | 34.2 | 55.1 |  |
| regular | other_version | different or overlapping | lane | biz | 54 | 47 | 87.0 | 75.6 | 93.6 | 4 | 80.8 | 92.9 |  |
| regular | other_version | different or overlapping | lane | eng | 346 | 312 | 90.2 | 86.6 | 92.9 | 20 | 86.6 | 93.3 |  |
| regular | other_version | different or overlapping | group_size | 1-2 | 44 | 38 | 86.4 | 73.3 | 93.6 | 17 | 74.5 | 95.7 |  |
| regular | other_version | different or overlapping | group_size | 11+ | 113 | 106 | 93.8 | 87.8 | 97.0 | 19 | 89.0 | 99.0 |  |
| regular | other_version | different or overlapping | group_size | 3-5 | 163 | 148 | 90.8 | 85.4 | 94.3 | 20 | 84.7 | 96.0 |  |
| regular | other_version | different or overlapping | group_size | 6-10 | 80 | 67 | 83.8 | 74.2 | 90.3 | 17 | 78.6 | 89.9 |  |
| regular | random_control | same solution | lane | biz | 8 | 0 | 0.0 | 0.0 | 32.4 | 4 | 0.0 | 0.0 |  |
| regular | random_control | same solution | lane | eng | 52 | 0 | 0.0 | 0.0 | 6.9 | 20 | 0.0 | 0.0 |  |
| regular | random_control | same or overlapping | lane | biz | 8 | 0 | 0.0 | 0.0 | 32.4 | 4 | 0.0 | 0.0 |  |
| regular | random_control | same or overlapping | lane | eng | 52 | 5 | 9.6 | 4.2 | 20.6 | 20 | 1.9 | 19.2 |  |
| regular | random_control | different | lane | biz | 8 | 8 | 100.0 | 67.6 | 100.0 | 4 | 100.0 | 100.0 |  |
| regular | random_control | different | lane | eng | 52 | 47 | 90.4 | 79.4 | 95.8 | 20 | 80.8 | 98.1 |  |
| regular | random_control | different or overlapping | lane | biz | 8 | 8 | 100.0 | 67.6 | 100.0 | 4 | 100.0 | 100.0 |  |
| regular | random_control | different or overlapping | lane | eng | 52 | 52 | 100.0 | 93.1 | 100.0 | 20 | 100.0 | 100.0 |  |

### 두 묶음의 차이(정규 20문항)

| 비교 | 차이(퍼센트포인트) | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | n(앞) | n(뒤) | 문항 수 | 문항별 차이의 평균 | 하한 | 상한 | 두 묶음에 다 있는 문항 | 앞에만 있는 문항 | 뒤에만 있는 문항 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MA-04 same solution: other version minus nearest neighbour | 0.7 | -3.7 | 5.2 | 400 | 400 | 20 | 0.8 | -3.9 | 5.3 | 20 |  |  |  |
| MA-04 same solution: nearest neighbour minus random pair | 9.5 | 6.4 | 12.8 | 400 | 60 | 20 | 9.5 | 6.3 | 12.8 | 20 |  |  |  |

## MA-05 다른 분야 사례와 효과

### 정규 20문항

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| case | relevant and transfer sound | 391 | 246 | 62.9 | 58.0 | 67.6 | 20 | 52.9 | 72.1 | 73.4 | 9 |  |
| case | relevant | 394 | 363 | 92.1 | 89.0 | 94.4 | 20 | 88.9 | 95.2 | 92.9 | 6 |  |
| case | transfer sound | 391 | 247 | 63.2 | 58.3 | 67.8 | 20 | 53.6 | 72.1 | 73.5 | 9 |  |
| case | really another field | 395 | 288 | 72.9 | 68.3 | 77.1 | 20 | 65.9 | 80.1 | 71.4 | 5 |  |
| case | all three | 392 | 173 | 44.1 | 39.3 | 49.1 | 20 | 34.4 | 53.7 | 50.0 | 8 |  |
| effect | relevant and used consistently | 400 | 199 | 49.8 | 44.9 | 54.6 | 20 | 43.0 | 57.0 | 48.7 | 0 |  |
| effect | a general effect, not a design step | 400 | 339 | 84.8 | 80.9 | 87.9 | 20 | 78.2 | 90.5 | 83.6 | 0 |  |
| effect | relevant | 400 | 267 | 66.8 | 62.0 | 71.2 | 20 | 61.5 | 72.2 | 64.6 | 0 |  |
| effect | used consistently | 399 | 218 | 54.6 | 49.7 | 59.5 | 20 | 47.5 | 62.0 | 54.0 | 1 |  |
| effect | principle stated correctly | 400 | 363 | 90.8 | 87.5 | 93.2 | 20 | 87.0 | 94.5 | 91.2 | 0 |  |
| effect | all three | 400 | 186 | 46.5 | 41.7 | 51.4 | 20 | 39.2 | 54.2 | 45.3 | 0 |  |

### Q-018(본문에서 따라가는 예, 따로 냄)

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| case | relevant and transfer sound | 150 | 113 | 75.3 | 67.9 | 81.5 | 1 |  |  | 75.3 | 0 |  |
| case | relevant | 150 | 143 | 95.3 | 90.7 | 97.7 | 1 |  |  | 95.3 | 0 |  |
| case | transfer sound | 150 | 113 | 75.3 | 67.9 | 81.5 | 1 |  |  | 75.3 | 0 |  |
| case | really another field | 150 | 88 | 58.7 | 50.7 | 66.2 | 1 |  |  | 58.7 | 0 |  |
| case | all three | 150 | 64 | 42.7 | 35.0 | 50.7 | 1 |  |  | 42.7 | 0 |  |
| effect | relevant and used consistently | 149 | 71 | 47.7 | 39.8 | 55.6 | 1 |  |  | 47.7 | 1 |  |
| effect | a general effect, not a design step | 149 | 104 | 69.8 | 62.0 | 76.6 | 1 |  |  | 69.8 | 1 |  |
| effect | relevant | 149 | 96 | 64.4 | 56.5 | 71.7 | 1 |  |  | 64.4 | 1 |  |
| effect | used consistently | 149 | 83 | 55.7 | 47.7 | 63.4 | 1 |  |  | 55.7 | 1 |  |
| effect | principle stated correctly | 150 | 129 | 86.0 | 79.5 | 90.7 | 1 |  |  | 86.0 | 0 |  |
| effect | all three | 149 | 67 | 45.0 | 37.2 | 53.0 | 1 |  |  | 45.0 | 1 |  |

### 나누어 본 값

| 묶음 | 항목 | 판정 | 기준 | 값 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exception | case | relevant and transfer sound | lane | biz | 76 | 68 | 89.5 | 80.6 | 94.6 | 1 |  |  |  |
| exception | case | relevant and transfer sound | lane | eng | 74 | 45 | 60.8 | 49.4 | 71.1 | 1 |  |  |  |
| exception | case | relevant | lane | biz | 76 | 74 | 97.4 | 90.9 | 99.3 | 1 |  |  |  |
| exception | case | relevant | lane | eng | 74 | 69 | 93.2 | 85.1 | 97.1 | 1 |  |  |  |
| exception | case | transfer sound | lane | biz | 76 | 68 | 89.5 | 80.6 | 94.6 | 1 |  |  |  |
| exception | case | transfer sound | lane | eng | 74 | 45 | 60.8 | 49.4 | 71.1 | 1 |  |  |  |
| exception | case | really another field | lane | biz | 76 | 39 | 51.3 | 40.3 | 62.2 | 1 |  |  |  |
| exception | case | really another field | lane | eng | 74 | 49 | 66.2 | 54.9 | 76.0 | 1 |  |  |  |
| exception | case | all three | lane | biz | 76 | 34 | 44.7 | 34.1 | 55.9 | 1 |  |  |  |
| exception | case | all three | lane | eng | 74 | 30 | 40.5 | 30.1 | 51.9 | 1 |  |  |  |
| exception | effect | relevant and used consistently | lane | biz | 69 | 32 | 46.4 | 35.1 | 58.0 | 1 |  |  |  |
| exception | effect | relevant and used consistently | lane | eng | 80 | 39 | 48.8 | 38.1 | 59.5 | 1 |  |  |  |
| exception | effect | a general effect, not a design step | lane | biz | 70 | 47 | 67.1 | 55.5 | 77.0 | 1 |  |  |  |
| exception | effect | a general effect, not a design step | lane | eng | 79 | 57 | 72.2 | 61.4 | 80.8 | 1 |  |  |  |
| exception | effect | relevant | lane | biz | 69 | 35 | 50.7 | 39.2 | 62.2 | 1 |  |  |  |
| exception | effect | relevant | lane | eng | 80 | 61 | 76.2 | 65.9 | 84.2 | 1 |  |  |  |
| exception | effect | used consistently | lane | biz | 69 | 40 | 58.0 | 46.2 | 68.9 | 1 |  |  |  |
| exception | effect | used consistently | lane | eng | 80 | 43 | 53.8 | 42.9 | 64.3 | 1 |  |  |  |
| exception | effect | principle stated correctly | lane | biz | 70 | 63 | 90.0 | 80.8 | 95.1 | 1 |  |  |  |
| exception | effect | principle stated correctly | lane | eng | 80 | 66 | 82.5 | 72.7 | 89.3 | 1 |  |  |  |
| exception | effect | all three | lane | biz | 69 | 30 | 43.5 | 32.4 | 55.2 | 1 |  |  |  |
| exception | effect | all three | lane | eng | 80 | 37 | 46.2 | 35.7 | 57.1 | 1 |  |  |  |
| regular | case | relevant and transfer sound | lane | biz | 47 | 40 | 85.1 | 72.3 | 92.6 | 4 | 71.4 | 96.2 |  |
| regular | case | relevant and transfer sound | lane | eng | 344 | 206 | 59.9 | 54.6 | 64.9 | 20 | 49.0 | 70.0 |  |
| regular | case | relevant | lane | biz | 47 | 47 | 100.0 | 92.4 | 100.0 | 4 | 100.0 | 100.0 |  |
| regular | case | relevant | lane | eng | 347 | 316 | 91.1 | 87.6 | 93.6 | 20 | 87.7 | 94.5 |  |
| regular | case | transfer sound | lane | biz | 47 | 40 | 85.1 | 72.3 | 92.6 | 4 | 71.4 | 96.2 |  |
| regular | case | transfer sound | lane | eng | 344 | 207 | 60.2 | 54.9 | 65.2 | 20 | 50.0 | 69.9 |  |
| regular | case | really another field | lane | biz | 47 | 40 | 85.1 | 72.3 | 92.6 | 4 | 75.0 | 96.4 |  |
| regular | case | really another field | lane | eng | 348 | 248 | 71.3 | 66.3 | 75.8 | 20 | 64.0 | 78.7 |  |
| regular | case | all three | lane | biz | 47 | 34 | 72.3 | 58.2 | 83.1 | 4 | 57.9 | 83.9 |  |
| regular | case | all three | lane | eng | 345 | 139 | 40.3 | 35.2 | 45.5 | 20 | 30.2 | 50.4 |  |
| regular | effect | relevant and used consistently | lane | biz | 41 | 22 | 53.7 | 38.7 | 67.9 | 4 | 44.8 | 63.0 |  |
| regular | effect | relevant and used consistently | lane | eng | 359 | 177 | 49.3 | 44.2 | 54.5 | 20 | 41.8 | 57.1 |  |
| regular | effect | a general effect, not a design step | lane | biz | 41 | 18 | 43.9 | 29.9 | 59.0 | 4 | 40.0 | 48.0 |  |
| regular | effect | a general effect, not a design step | lane | eng | 359 | 321 | 89.4 | 85.8 | 92.2 | 20 | 85.1 | 93.3 |  |
| regular | effect | relevant | lane | biz | 41 | 27 | 65.9 | 50.5 | 78.4 | 4 | 57.9 | 76.2 |  |
| regular | effect | relevant | lane | eng | 359 | 240 | 66.9 | 61.8 | 71.5 | 20 | 60.6 | 73.2 |  |
| regular | effect | used consistently | lane | biz | 41 | 25 | 61.0 | 45.7 | 74.3 | 4 | 52.3 | 70.6 |  |
| regular | effect | used consistently | lane | eng | 358 | 193 | 53.9 | 48.7 | 59.0 | 20 | 46.4 | 61.9 |  |
| regular | effect | principle stated correctly | lane | biz | 41 | 34 | 82.9 | 68.7 | 91.5 | 4 | 69.0 | 95.1 |  |
| regular | effect | principle stated correctly | lane | eng | 359 | 329 | 91.6 | 88.3 | 94.1 | 20 | 87.8 | 95.2 |  |
| regular | effect | all three | lane | biz | 41 | 20 | 48.8 | 34.3 | 63.5 | 4 | 32.0 | 61.0 |  |
| regular | effect | all three | lane | eng | 359 | 166 | 46.2 | 41.1 | 51.4 | 20 | 38.5 | 54.7 |  |

## MA-06 상위 해법 선별

### 정규 20문항

| 항목 | 판정 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 모집단 가중 % | 대상 아님·판정 없음 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| key_pick | useful (G1 C1 M2) | 60 | 4 | 6.7 | 2.6 | 15.9 | 20 | 0.0 | 15.5 | 6.7 | 0 |  |
| key_pick | goal | 60 | 58 | 96.7 | 88.6 | 99.1 | 20 | 91.7 | 100.0 | 96.7 | 0 |  |
| key_pick | conditions | 60 | 54 | 90.0 | 79.9 | 95.3 | 20 | 81.7 | 96.8 | 90.0 | 0 |  |
| key_pick | mechanism sound | 60 | 4 | 6.7 | 2.6 | 15.9 | 20 | 0.0 | 15.0 | 6.7 | 0 |  |
| not_picked | useful (G1 C1 M2) | 340 | 18 | 5.3 | 3.4 | 8.2 | 20 | 2.1 | 8.9 | 10.5 | 0 |  |
| not_picked | goal | 340 | 308 | 90.6 | 87.0 | 93.3 | 20 | 84.5 | 95.6 | 86.0 | 0 |  |
| not_picked | conditions | 340 | 297 | 87.4 | 83.4 | 90.5 | 20 | 78.8 | 93.8 | 91.0 | 0 |  |
| not_picked | mechanism sound | 340 | 21 | 6.2 | 4.1 | 9.3 | 20 | 2.9 | 9.7 | 11.1 | 0 |  |

### 나누어 본 값

| 묶음 | 항목 | 판정 | 기준 | 값 | n | 그렇다 | 비율 % | Wilson 하한 | Wilson 상한 | 문항 수 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| regular | key_pick | useful (G1 C1 M2) | lane | biz | 3 | 0 | 0.0 | 0.0 | 56.1 | 2 | 0.0 | 0.0 |  |
| regular | key_pick | useful (G1 C1 M2) | lane | eng | 57 | 4 | 7.0 | 2.8 | 16.7 | 20 | 0.0 | 15.8 |  |
| regular | key_pick | goal | lane | biz | 3 | 3 | 100.0 | 43.9 | 100.0 | 2 | 100.0 | 100.0 |  |
| regular | key_pick | goal | lane | eng | 57 | 55 | 96.5 | 88.1 | 99.0 | 20 | 91.4 | 100.0 |  |
| regular | key_pick | conditions | lane | biz | 3 | 3 | 100.0 | 43.9 | 100.0 | 2 | 100.0 | 100.0 |  |
| regular | key_pick | conditions | lane | eng | 57 | 51 | 89.5 | 78.9 | 95.1 | 20 | 80.4 | 96.6 |  |
| regular | key_pick | mechanism sound | lane | biz | 3 | 0 | 0.0 | 0.0 | 56.1 | 2 | 0.0 | 0.0 |  |
| regular | key_pick | mechanism sound | lane | eng | 57 | 4 | 7.0 | 2.8 | 16.7 | 20 | 0.0 | 15.8 |  |
| regular | not_picked | useful (G1 C1 M2) | lane | biz | 46 | 4 | 8.7 | 3.4 | 20.3 | 4 | 0.0 | 26.7 |  |
| regular | not_picked | useful (G1 C1 M2) | lane | eng | 294 | 14 | 4.8 | 2.9 | 7.8 | 20 | 1.8 | 8.2 |  |
| regular | not_picked | goal | lane | biz | 46 | 34 | 73.9 | 59.7 | 84.4 | 4 | 47.8 | 100.0 |  |
| regular | not_picked | goal | lane | eng | 294 | 274 | 93.2 | 89.7 | 95.6 | 20 | 89.3 | 96.8 |  |
| regular | not_picked | conditions | lane | biz | 46 | 43 | 93.5 | 82.5 | 97.8 | 4 | 80.9 | 100.0 |  |
| regular | not_picked | conditions | lane | eng | 294 | 254 | 86.4 | 82.0 | 89.8 | 20 | 76.8 | 93.8 |  |
| regular | not_picked | mechanism sound | lane | biz | 46 | 5 | 10.9 | 4.7 | 23.0 | 4 | 0.0 | 27.1 |  |
| regular | not_picked | mechanism sound | lane | eng | 294 | 16 | 5.4 | 3.4 | 8.7 | 20 | 2.3 | 8.9 |  |

### 순서와 유용성

| 지표 | 값 | 단위 | n | Wilson 하한 | Wilson 상한 | 문항 부트스트랩 하한 | 문항 부트스트랩 상한 | 문항 수 | 낮은 일치 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| useful share, all final solutions (weighted) | 10.4 | % | 400 |  |  | 3.4 | 15.3 | 20 |  |
| precision at 1 (first key pick) | 5.0 | % | 20 | 0.9 | 23.6 | 0.0 | 15.0 | 20 |  |
| precision at k (all key picks) | 6.7 | % | 60 | 2.6 | 15.9 | 0.0 | 15.0 | 20 |  |
| same number picked at random | 5.1 | % | 60 |  |  | 1.9 | 9.0 | 20 |  |
| not picked (weighted) | 10.5 | % | 340 |  |  | 3.6 | 15.5 | 20 |  |
| picked minus not picked | -3.8 | % | 400 |  |  | -11.9 | 4.6 | 20 |  |
| front page (key, patent, high value; weighted) | 3.5 | % | 104 |  |  | 0.7 | 6.3 | 20 |  |
| front page minus the rest | -7.7 | % | 400 |  |  | -13.3 | -0.7 | 20 |  |
| AUC of display order inside a problem | 0.654 | pairs | 122 |  |  | 0.536 | 0.954 | 20 |  |
| AUC without the key picks | 0.664 | pairs | 90 |  |  | 0.546 | 0.976 | 20 |  |
| AUC of inferred review tier | 0.783 | pairs | 52 |  |  | 0.397 | 0.83 | 20 |  |
| AUC of display order inside a problem, pair weight N(N-1)/[n(n-1)] | 0.654 | pairs | 122 |  |  | 0.535 | 0.956 | 20 |  |
| AUC without the key picks, pair weight N(N-1)/[n(n-1)] | 0.664 | pairs | 90 |  |  | 0.545 | 0.972 | 20 |  |
| AUC of inferred review tier, pair weight N(N-1)/[n(n-1)] | 0.783 | pairs | 52 |  |  | 0.392 | 0.83 | 20 |  |
| mean Spearman, early place and graded verdict (weighted) | 0.087 | questions | 20 |  |  | -0.011 | 0.188 | 20 |  |

채택하지 않은 해법은 표본만 판정했다. 모두를 아우르는 값은 표본 하나가 대신하는 해법 수로 가중했다. 검토 점수는 저장된 기록에 없다. 순서는 리포트에 놓인 자리이고, 등급은 그 자리에서 추정한 것이다.

| question | judged | useful_pct_weighted | precision_at_1_pct | key_picks | precision_at_k_pct | not_picked_judged | not_picked_pct | front_page_judged | front_page_pct_weighted | not_front_page_pct_weighted | auc_display_order | auc_without_key_picks | auc_inferred_tier | spearman |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Q-001 | 20 | 1.9 | 0.0 | 3 | 33.3 | 17 | 0.0 | 5 | 11.1 | 0.0 | 1.0 |  |  | 0.154 |
| Q-002 | 20 | 12.1 | 0.0 | 3 | 33.3 | 17 | 11.8 | 3 | 33.3 | 11.8 | 0.984 | 1.0 | 0.5 | 0.555 |
| Q-003 | 20 | 5.3 | 0.0 | 3 | 0.0 | 17 | 5.9 | 4 | 0.0 | 6.2 | 0.609 | 0.714 | 0.429 | -0.265 |
| Q-004 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 3 | 0.0 | 0.0 |  |  |  | 0.036 |
| Q-005 | 20 | 18.4 | 100.0 | 3 | 66.7 | 17 | 17.6 | 5 | 8.0 | 20.0 | 1.0 | 1.0 | 0.833 | -0.034 |
| Q-006 | 20 | 5.4 | 0.0 | 3 | 0.0 | 17 | 5.9 | 6 | 0.0 | 7.1 | 0.447 | 0.5 | 0.688 | 0.128 |
| Q-007 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 11 | 0.0 | 0.0 |  |  |  | 0.412 |
| Q-008 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 9 | 0.0 | 0.0 |  |  |  | 0.282 |
| Q-009 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 5 | 0.0 | 0.0 |  |  |  | -0.289 |
| Q-010 | 20 | 5.7 | 0.0 | 3 | 0.0 | 17 | 5.9 | 5 | 0.0 | 6.7 | 0.719 | 0.75 |  | 0.329 |
| Q-011 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 5 | 0.0 | 0.0 |  |  |  | -0.078 |
| Q-012 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 8 | 0.0 | 0.0 |  |  |  | 0.177 |
| Q-013 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 4 | 0.0 | 0.0 |  |  |  | 0.364 |
| Q-014 | 20 | 10.4 | 0.0 | 3 | 0.0 | 17 | 11.8 | 6 | 18.8 | 7.1 | 0.307 | 0.333 | 0.667 | 0.144 |
| Q-016 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 5 | 0.0 | 0.0 |  |  |  | -0.194 |
| Q-017 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 3 | 0.0 | 0.0 |  |  |  | 0.075 |
| Q-019 | 23 | 21.5 | 0.0 | 5 | 0.0 | 18 | 22.2 | 5 | 0.0 | 22.2 | 0.465 | 0.5 | 0.333 | -0.159 |
| Q-030 | 19 | 0.0 | 0.0 | 3 | 0.0 | 16 | 0.0 | 6 | 0.0 | 0.0 |  |  |  | 0.087 |
| Q-031 | 18 | 23.4 | 0.0 | 1 | 0.0 | 17 | 23.5 | 1 | 0.0 | 23.5 | 0.543 | 0.55 | 0.833 | -0.104 |
| Q-032 | 20 | 0.0 | 0.0 | 3 | 0.0 | 17 | 0.0 | 5 | 0.0 | 0.0 |  |  |  | 0.124 |

## 심사의 일치도

| module | group | type | criterion | items | items_with_3_votes | unanimous_share | pairwise_agreement | fleiss_kappa | low_agreement | items_without_result | two_votes_differ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MA-01 | exception | frame | coverage | 1 | 1 | 1.0 | 1.0 | undefined (one value only) |  | 0 | 0 |
| MA-01 | exception | frame | fixed_kept | 1 | 1 | 1.0 | 1.0 | undefined (one value only) |  | 0 | 0 |
| MA-01 | exception | frame | goal_kept | 1 | 1 | 1.0 | 1.0 | undefined (one value only) |  | 0 | 0 |
| MA-01 | exception | frame | no_added | 1 | 1 | 1.0 | 1.0 | undefined (one value only) |  | 0 | 0 |
| MA-01 | exception | problem | faithful | 12 | 12 | 1.0 | 1.0 | 1.0 |  | 0 | 0 |
| MA-01 | exception | problem | lane | 12 | 12 | 1.0 | 1.0 | 1.0 |  | 0 | 0 |
| MA-01 | exception | problem_pair | distinct | 66 | 66 | 0.9848 | 0.9899 | 0.7948 |  | 0 | 0 |
| MA-01 | regular | frame | coverage | 20 | 20 | 0.95 | 0.9667 | 0.93 |  | 0 | 0 |
| MA-01 | regular | frame | fixed_kept | 20 | 20 | 1.0 | 1.0 | 1.0 |  | 0 | 0 |
| MA-01 | regular | frame | goal_kept | 20 | 20 | 1.0 | 1.0 | undefined (one value only) |  | 0 | 0 |
| MA-01 | regular | frame | no_added | 20 | 20 | 0.95 | 0.9667 | 0.9018 |  | 0 | 0 |
| MA-01 | regular | problem | faithful | 63 | 63 | 0.9206 | 0.9471 | 0.7963 |  | 0 | 0 |
| MA-01 | regular | problem | lane | 63 | 63 | 1.0 | 1.0 | 1.0 |  | 0 | 0 |
| MA-01 | regular | problem_pair | distinct | 89 | 89 | 0.9775 | 0.985 | 0.8255 |  | 0 | 0 |
| MA-02 | exception | scope | level | 130 | 130 | 0.8615 | 0.9077 | 0.8282 |  | 0 | 0 |
| MA-02 | exception | scope | region | 130 | 130 | 0.9462 | 0.9641 | 0.817 |  | 0 | 0 |
| MA-02 | exception | scope | relevant | 130 | 130 | 0.9692 | 0.9795 | 0.9408 |  | 0 | 0 |
| MA-02 | regular | scope | level | 300 | 300 | 0.9167 | 0.9422 | 0.9058 |  | 2 | 0 |
| MA-02 | regular | scope | region | 300 | 300 | 0.95 | 0.9667 | 0.7321 |  | 0 | 0 |
| MA-02 | regular | scope | relevant | 300 | 300 | 0.9667 | 0.9778 | 0.9032 |  | 0 | 0 |
| MA-03 | exception | local_trace | grounded | 127 | 127 | 0.9213 | 0.9475 | 0.8048 |  | 0 | 0 |
| MA-03 | exception | local_trace | ideal_ok | 127 | 127 | 0.9134 | 0.9423 | 0.826 |  | 0 | 0 |
| MA-03 | exception | trace_pair | distinct | 40 | 40 | 0.95 | 0.9667 | 0.9179 |  | 0 | 0 |
| MA-03 | regular | local_trace | grounded | 521 | 521 | 0.9251 | 0.9501 | 0.7975 |  | 0 | 0 |
| MA-03 | regular | local_trace | ideal_ok | 521 | 521 | 0.9463 | 0.9642 | 0.8607 |  | 0 | 0 |
| MA-03 | regular | trace_pair | distinct | 260 | 260 | 0.9654 | 0.9769 | 0.9489 |  | 0 | 0 |
| MA-04 | exception | solution_pair | same | 460 | 460 | 0.8978 | 0.9319 | 0.8709 |  | 0 | 0 |
| MA-04 | regular | solution_pair | same | 1160 | 1160 | 0.8655 | 0.9103 | 0.8462 |  | 0 | 0 |
| MA-05 | exception | case | cross_field | 150 | 135 | 0.9407 | 0.9605 | 0.9168 |  | 0 | 0 |
| MA-05 | exception | case | relevant | 150 | 135 | 0.9778 | 0.9852 | 0.8558 |  | 0 | 0 |
| MA-05 | exception | case | transfer_ok | 150 | 135 | 0.9259 | 0.9506 | 0.8644 |  | 0 | 0 |
| MA-05 | exception | effect | consistent | 150 | 140 | 0.8571 | 0.9048 | 0.805 |  | 1 | 1 |
| MA-05 | exception | effect | is_effect | 150 | 140 | 0.9214 | 0.9476 | 0.8794 |  | 1 | 1 |
| MA-05 | exception | effect | principle_ok | 150 | 140 | 0.9357 | 0.9571 | 0.82 |  | 0 | 0 |
| MA-05 | exception | effect | relevant | 150 | 140 | 0.9714 | 0.981 | 0.9585 |  | 1 | 1 |
| MA-05 | regular | case | cross_field | 400 | 359 | 0.9471 | 0.9647 | 0.9129 |  | 5 | 2 |
| MA-05 | regular | case | relevant | 400 | 359 | 0.9694 | 0.9796 | 0.8595 |  | 6 | 3 |
| MA-05 | regular | case | transfer_ok | 400 | 359 | 0.883 | 0.922 | 0.833 |  | 9 | 6 |
| MA-05 | regular | effect | consistent | 400 | 389 | 0.8458 | 0.8972 | 0.7929 |  | 1 | 1 |
| MA-05 | regular | effect | is_effect | 400 | 389 | 0.9614 | 0.9743 | 0.9024 |  | 0 | 0 |
| MA-05 | regular | effect | principle_ok | 400 | 389 | 0.9794 | 0.9863 | 0.9163 |  | 0 | 0 |
| MA-05 | regular | effect | relevant | 400 | 389 | 0.91 | 0.94 | 0.8659 |  | 0 | 0 |
| MA-06 | regular | solution | C | 400 | 400 | 0.9775 | 0.985 | 0.9322 |  | 0 | 0 |
| MA-06 | regular | solution | G | 400 | 400 | 0.94 | 0.96 | 0.7473 |  | 0 | 0 |
| MA-06 | regular | solution | M | 400 | 400 | 0.875 | 0.9167 | 0.8381 |  | 0 | 0 |

한 값이 대부분인 기준에서는 일치율이 높아도 카파가 낮게 나온다. 둘을 함께 읽는다.
