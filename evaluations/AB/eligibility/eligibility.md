# Eligibility of the A/B runs

One row per attempt. Runs are named by the server run id. Every number comes from eligibility.csv, written by eval_eligibility.py from the collected runs.

## Selected runs

| question | A | A_r2 | B | C | D | BASE |
| --- | --- | --- | --- | --- | --- | --- |
| Q-004 | eligible | eligible | eligible | eligible | eligible | eligible |
| Q-001 | eligible | eligible | eligible | eligible | eligible | eligible |
| Q-007 | eligible | not started | eligible | eligible | eligible | eligible |
| Q-003 | eligible | not started | eligible | eligible | eligible | eligible |
| Q-006 | eligible | not started | eligible | eligible | not eligible | eligible |
| Q-013 | eligible | not started | eligible | eligible | eligible | eligible |

## Every attempt

| question | run | attempt | run id | selected | eligible | reasons | flags |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Q-004 | A | 1 | ht-20270101-073945-566e27 | selected | yes |  |  |
| Q-004 | A_r2 | 1 | ht-20270101-082547-ad120a | selected | yes |  | the list lacks the reader-needs stage, so this run answered it anew; memory index differs between helpers |
| Q-004 | B | 1 | ht-20270101-073946-d86cbc | discarded | no | discarded: started before the shared design (amendment 1); helpers added local problems; completion (no completion response from the server; 42 orders not settled); replay (no replay list: the run does not share the first stages); one_local_problem_per_scope (S1: 1 added pairs (S1-IFR1); S12: 1 added pairs (S12-IFR1); S13: 1 added pairs (S13-IFR1); S8: 1 added pairs (S8-IFR1); S1-IFR1-TC1~181r5 rests on an added pair; S1-IFR1-TC1~2lt3w rests on an added pair and 23 more) |  |
| Q-004 | B | 2 | ht-20270101-082545-9e14b2 | selected | yes |  | the list lacks the reader-needs stage, so this run answered it anew; the replay worker sub-1 went on to solve 1 orders outside the list (model claude-haiku-4-5-20251001) |
| Q-004 | C | 1 | ht-20270101-073941-4b3d10 | discarded | no | discarded: started before the shared design (amendment 1); completion (no completion response from the server; 28 orders not settled); replay (no replay list: the run does not share the first stages) |  |
| Q-004 | C | 2 | ht-20270101-082544-7927ca | selected | yes |  | the list lacks the reader-needs stage, so this run answered it anew; the replay worker sub-1 went on to solve 2 orders outside the list (model claude-haiku-4-5-20251001) |
| Q-004 | D | 1 | ht-20270101-073941-47b2eb | discarded | no | discarded: started before the shared design (amendment 1); helpers added local problems; completion (no completion response from the server; 1 orders not settled); replay (no replay list: the run does not share the first stages); one_local_problem_per_scope (S2: 1 added pairs (S2-IFR1); S3: 1 added pairs (S3-IFR1); S4: 1 added pairs (S4-IFR1); S2-IFR1-PC1-SEP-BYPASS~1py82 rests on an added pair; S2-IFR1-PC1-SEP-CONDITION~yn7y5 rests on an added pair; S2-IFR1-PC1-SEP-TIME~1t9yb rests on an added pair and 25 more) |  |
| Q-004 | D | 2 | ht-20270101-083919-046377 | discarded | no | discarded: replay worker stopped at the reader-needs order, which the list of that time lacked; completion (no completion response from the server; 2 orders not settled); replay (읽는 사람이 찾을 것 Q1: no accepted answer for this stage and label; 자원과 범위 분석 S-P1: no accepted answer for this stage and label; 자원과 범위 분석 S-P2: no accepted answer for this stage and label; 분석할 범위 고르기 scopes3: no accepted answer for this stage and label; 문제 확장 분석 S1: no accepted answer for this stage and label; 문제 확장 분석 S2: no accepted answer for this stage and label and 4 more); depth_2_off (S-P1: no accepted answer); one_local_problem_per_scope (S1: no accepted answer; S2: no accepted answer; S3: no accepted answer; S4: no accepted answer; S6: no accepted answer; S7: no accepted answer) |  |
| Q-004 | D | 3 | ht-20270101-085010-3f8170 | selected | yes |  | exception for this run id, replay: 문제 확장 분석 S3: content differs; exception for this run id, one_local_problem_per_scope: S3: 1 added pairs (S3-IFR1); 8 orders on them |
| Q-004 | BASE | 1 | single call | selected | yes |  |  |
| Q-001 | A | 1 | ht-20270101-083229-80c640 | selected | yes |  |  |
| Q-001 | A_r2 | 1 | ht-20270101-091319-2deaf1 | selected | yes |  | the replay worker sub-1 went on to solve 1 orders outside the list (model claude-haiku-4-5-20251001); memory index differs between helpers |
| Q-001 | B | 1 | ht-20270101-091322-fdde3b | discarded | no | discarded: replay worker changed two answers; completion (no completion response from the server; 2 orders not settled); replay (자원과 범위 분석 S-P1: content differs; 문제 확장 분석 S4: content differs) | repaired source: S4~emibr of the source run had brackets set right inside the answer, looked at by hand; the list equals the answers as parsed |
| Q-001 | B | 2 | ht-20270101-093623-6ca797 | discarded | no | discarded: gate: replayed answers differ; completion (no completion response from the server; 12 orders not settled); replay (문제 확장 분석 S2: content differs; 문제 확장 분석 S4: content differs; 문제 확장 분석 S8: content differs) | repaired source: S4~emibr of the source run had brackets set right inside the answer, looked at by hand; the list equals the answers as parsed |
| Q-001 | B | 3 | ht-20270101-094742-e7f53c | selected | yes |  | repaired source: S4~emibr of the source run had brackets set right inside the answer, looked at by hand; the list equals the answers as parsed; two possible texts for accepted orders: S1-U4~1fe3m |
| Q-001 | C | 1 | ht-20270101-091319-827b10 | selected | yes |  | the replay worker sub-1 went on to solve 9 orders outside the list (model claude-haiku-4-5-20251001) |
| Q-001 | D | 1 | ht-20270101-093619-d42550 | discarded | no | discarded: gate: replayed answers differ; completion (no completion response from the server; 15 orders not settled); replay (문제 확장 분석 S10: content differs; 문제 확장 분석 S7: content differs); one_local_problem_per_scope (S10: 1 added pairs (S10-IFR1); S10-IFR1-TC1~24xkz rests on an added pair; local problem id S7-S7-S7-IFR0 used 2 times) |  |
| Q-001 | D | 2 | ht-20270101-094741-08f1de | selected | yes |  |  |
| Q-001 | BASE | 1 | single call | selected | yes |  |  |
| Q-007 | A | 1 | ht-20270101-095514-84df07 | selected | yes |  |  |
| Q-007 | B | 1 | ht-20270101-102056-364ac7 | selected | yes |  | exception for this run id, one_local_problem_per_scope: S1: 0 original pairs; S1: 1 added pairs (S1-IFR1); 15 orders on them |
| Q-007 | C | 1 | ht-20270101-102047-78ae5b | selected | yes |  | memory index differs between helpers |
| Q-007 | D | 1 | ht-20270101-113803-31c7ca | selected | yes |  |  |
| Q-007 | BASE | 1 | single call | selected | yes |  |  |
| Q-003 | A | 1 | ht-20270101-095516-3e4d11 | selected | yes |  |  |
| Q-003 | B | 1 | ht-20270101-102056-ef40a6 | discarded | no | discarded: gate: one replayed answer incomplete; completion (no completion response from the server; 13 orders not settled); models (sub-1 on claude-sonnet-5-6: accepted orders are not the replay list (14 of 15 identical, 15 accepted)); replay (자원과 범위 분석 S-P3: content differs) | repaired source: S4~1b626 of the source run had brackets set right inside the answer, looked at by hand; the list equals the answers as parsed |
| Q-003 | B | 2 | ht-20270101-104802-1cb79c | selected | yes |  | repaired source: S4~1b626 of the source run had brackets set right inside the answer, looked at by hand; the list equals the answers as parsed |
| Q-003 | C | 1 | ht-20270101-102057-bbb7a6 | selected | yes |  |  |
| Q-003 | D | 1 | ht-20270101-113803-9a0dc1 | selected | yes |  | repaired source: S16~1n2vr S9~pfbhj of the source run had brackets set right inside the answer, looked at by hand; the list equals the answers as parsed |
| Q-003 | BASE | 1 | single call | selected | yes |  |  |
| Q-006 | A | 1 | ht-20270101-095751-080386 | selected | yes |  |  |
| Q-006 | B | 1 | ht-20270101-102049-94978b | selected | yes |  |  |
| Q-006 | C | 1 | ht-20270101-102052-d909e2 | selected | yes |  | memory index differs between helpers |
| Q-006 | D | 1 | ht-20270101-113755-793e84 | selected | no | completion (1 orders not settled) | raw ideas collected 68, closing line 70 |
| Q-006 | BASE | 1 | single call | selected | yes |  |  |
| Q-013 | A | 1 | ht-20270101-095752-c7c424 | selected | yes |  |  |
| Q-013 | B | 1 | ht-20270101-102059-1de6e2 | discarded | no | discarded: gate: the replay worker solved orders itself; completion (no completion response from the server); models (sub-1 on claude-sonnet-5-6: accepted orders are not the replay list (0 of 11 identical, 55 accepted); 48 orders outside the list submitted); replay (문제 재정의 Q1: content differs; 읽는 사람이 찾을 것 Q1: content differs; 자원과 범위 분석 S-P1: content differs; 자원과 범위 분석 S-P2: content differs; 분석할 범위 고르기 scopes4: content differs; 문제 확장 분석 S1: content differs and 9 more); one_local_problem_per_scope (S11: no accepted answer; S14: no accepted answer; S5: no accepted answer; S7: no accepted answer; S1: 1 added pairs (S1-IFR1); S10: 1 added pairs (S10-IFR1) and 24 more) | the replay worker sub-1 went on to solve 48 orders outside the list (model claude-sonnet-5-6) |
| Q-013 | B | 2 | ht-20270101-104753-b10c01 | selected | yes |  |  |
| Q-013 | C | 1 | ht-20270101-102058-264134 | selected | yes |  |  |
| Q-013 | D | 1 | ht-20270101-113802-54f7cf | selected | yes |  | raw ideas collected 137, closing line 136 |
| Q-013 | BASE | 1 | single call | selected | yes |  |  |

## Checks

| run id | question | run | completion | input | settings | models | tools | replay | identical | list against source | depth | one pair per scope | orders on added pairs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ht-20270101-073945-566e27 | Q-004 | A | pass | pass | pass | pass | pass | not applicable |  |  | not applicable | not applicable | 45 |
| ht-20270101-082547-ad120a | Q-004 | A_r2 | pass | pass | pass | pass | pass | pass | 1 of 1 | equal | not applicable | not applicable | 48 |
| ht-20270101-073946-d86cbc | Q-004 | B | fail | pass | pass | pass | pass | fail |  |  | not applicable | fail | 25 |
| ht-20270101-082545-9e14b2 | Q-004 | B | pass | pass | pass | pass | pass | pass | 10 of 10 | equal | not applicable | pass | 0 |
| ht-20270101-073941-4b3d10 | Q-004 | C | fail | pass | pass | pass | pass | fail |  |  | pass | not applicable | 48 |
| ht-20270101-082544-7927ca | Q-004 | C | pass | pass | pass | pass | pass | pass | 1 of 1 | equal | pass | not applicable | 60 |
| ht-20270101-073941-47b2eb | Q-004 | D | fail | pass | pass | pass | pass | fail |  |  | pass | fail | 28 |
| ht-20270101-083919-046377 | Q-004 | D | fail | pass | pass | pass | pass | fail | 1 of 11 | equal | fail | fail | 0 |
| ht-20270101-085010-3f8170 | Q-004 | D | pass | pass | pass | pass | pass | excepted | 10 of 11 | equal | pass | excepted | 8 |
| ht-20270101-083229-80c640 | Q-001 | A | pass | pass | pass | pass | pass | not applicable |  |  | not applicable | not applicable | 79 |
| ht-20270101-091319-2deaf1 | Q-001 | A_r2 | pass | pass | pass | pass | pass | pass | 2 of 2 | equal | not applicable | not applicable | 56 |
| ht-20270101-091322-fdde3b | Q-001 | B | fail | pass | pass | pass | pass | fail | 9 of 11 | equal | not applicable | pass | 0 |
| ht-20270101-093623-6ca797 | Q-001 | B | fail | pass | pass | pass | pass | fail | 8 of 11 | equal | not applicable | pass | 0 |
| ht-20270101-094742-e7f53c | Q-001 | B | pass | pass | pass | pass | pass | pass | 11 of 11 | equal | not applicable | pass | 0 |
| ht-20270101-091319-827b10 | Q-001 | C | pass | pass | pass | pass | pass | pass | 2 of 2 | equal | pass | not applicable | 19 |
| ht-20270101-093619-d42550 | Q-001 | D | fail | pass | pass | pass | pass | fail | 9 of 11 | equal | pass | fail | 1 |
| ht-20270101-094741-08f1de | Q-001 | D | pass | pass | pass | pass | pass | pass | 11 of 11 | equal | pass | pass | 0 |
| ht-20270101-095514-84df07 | Q-007 | A | pass | pass | pass | pass | pass | not applicable |  |  | not applicable | not applicable | 61 |
| ht-20270101-102056-364ac7 | Q-007 | B | pass | pass | pass | pass | pass | pass | 11 of 11 | equal | not applicable | excepted | 15 |
| ht-20270101-102047-78ae5b | Q-007 | C | pass | pass | pass | pass | pass | pass | 2 of 2 | equal | pass | not applicable | 54 |
| ht-20270101-113803-31c7ca | Q-007 | D | pass | pass | pass | pass | pass | pass | 11 of 11 | equal | pass | pass | 0 |
| ht-20270101-095516-3e4d11 | Q-003 | A | pass | pass | pass | pass | pass | not applicable |  |  | not applicable | not applicable | 38 |
| ht-20270101-102056-ef40a6 | Q-003 | B | fail | pass | pass | fail | pass | fail | 14 of 15 | equal | not applicable | pass | 0 |
| ht-20270101-104802-1cb79c | Q-003 | B | pass | pass | pass | pass | pass | pass | 15 of 15 | equal | not applicable | pass | 0 |
| ht-20270101-102057-bbb7a6 | Q-003 | C | pass | pass | pass | pass | pass | pass | 2 of 2 | equal | pass | not applicable | 34 |
| ht-20270101-113803-9a0dc1 | Q-003 | D | pass | pass | pass | pass | pass | pass | 15 of 15 | equal | pass | pass | 0 |
| ht-20270101-095751-080386 | Q-006 | A | pass | pass | pass | pass | pass | not applicable |  |  | not applicable | not applicable | 48 |
| ht-20270101-102049-94978b | Q-006 | B | pass | pass | pass | pass | pass | pass | 8 of 8 | equal | not applicable | pass | 0 |
| ht-20270101-102052-d909e2 | Q-006 | C | pass | pass | pass | pass | pass | pass | 2 of 2 | equal | pass | not applicable | 49 |
| ht-20270101-113755-793e84 | Q-006 | D | fail | pass | pass | pass | pass | pass | 8 of 8 | equal | pass | pass | 0 |
| ht-20270101-095752-c7c424 | Q-013 | A | pass | pass | pass | pass | pass | not applicable |  |  | not applicable | not applicable | 69 |
| ht-20270101-102059-1de6e2 | Q-013 | B | fail | pass | pass | fail | pass | fail | 0 of 11 | equal | not applicable | fail | 20 |
| ht-20270101-104753-b10c01 | Q-013 | B | pass | pass | pass | pass | pass | pass | 11 of 11 | equal | not applicable | pass | 0 |
| ht-20270101-102058-264134 | Q-013 | C | pass | pass | pass | pass | pass | pass | 2 of 2 | equal | pass | not applicable | 50 |
| ht-20270101-113802-54f7cf | Q-013 | D | pass | pass | pass | pass | pass | pass | 11 of 11 | equal | pass | pass | 0 |

## Models by role, and the memory index

inside and outside: accepted orders of the replay worker that are in the replay list and outside it. The index is the workspace's auto-memory list in a helper's context; only its length is recorded.

| run id | question | run | replay worker model | role | inside | outside | generating models | helpers | helpers with index | index characters, min | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ht-20270101-073945-566e27 | Q-004 | A |  |  |  |  | claude-haiku-4-5-20251001 | 49 | 49 | 541 | 541 |
| ht-20270101-082547-ad120a | Q-004 | A_r2 | claude-haiku-4-5-20251001 | replay | 1 | 0 | claude-haiku-4-5-20251001 | 45 | 45 | 701 | 861 |
| ht-20270101-073946-d86cbc | Q-004 | B |  |  |  |  | claude-haiku-4-5-20251001 | 40 | 40 | 541 | 541 |
| ht-20270101-082545-9e14b2 | Q-004 | B | claude-haiku-4-5-20251001 | both | 10 | 1 | claude-haiku-4-5-20251001 | 60 | 60 | 701 | 701 |
| ht-20270101-073941-4b3d10 | Q-004 | C |  |  |  |  | claude-haiku-4-5-20251001 | 17 | 17 | 541 | 541 |
| ht-20270101-082544-7927ca | Q-004 | C | claude-haiku-4-5-20251001 | both | 1 | 2 | claude-haiku-4-5-20251001 | 65 | 65 | 701 | 701 |
| ht-20270101-073941-47b2eb | Q-004 | D |  |  |  |  | claude-haiku-4-5-20251001 | 30 | 30 | 541 | 541 |
| ht-20270101-083919-046377 | Q-004 | D | claude-haiku-4-5-20251001 | replay | 1 | 0 | claude-haiku-4-5-20251001 | 1 | 1 | 701 | 701 |
| ht-20270101-085010-3f8170 | Q-004 | D | claude-haiku-4-5-20251001 | replay | 10 | 0 | claude-haiku-4-5-20251001 | 45 | 45 | 701 | 701 |
| ht-20270101-083229-80c640 | Q-001 | A |  |  |  |  | claude-haiku-4-5-20251001 | 55 | 55 | 701 | 701 |
| ht-20270101-091319-2deaf1 | Q-001 | A_r2 | claude-haiku-4-5-20251001 | both | 2 | 1 | claude-haiku-4-5-20251001 | 54 | 54 | 701 | 997 |
| ht-20270101-091322-fdde3b | Q-001 | B | claude-haiku-4-5-20251001 | replay | 9 | 0 | claude-haiku-4-5-20251001 | 21 | 21 | 701 | 701 |
| ht-20270101-093623-6ca797 | Q-001 | B | claude-haiku-4-5-20251001 | replay | 8 | 0 | claude-haiku-4-5-20251001 | 1 | 1 | 701 | 701 |
| ht-20270101-094742-e7f53c | Q-001 | B | claude-sonnet-5-6 | replay | 11 | 0 | claude-haiku-4-5-20251001 | 41 | 41 | 861 | 861 |
| ht-20270101-091319-827b10 | Q-001 | C | claude-haiku-4-5-20251001 | both | 2 | 9 | claude-haiku-4-5-20251001 | 41 | 41 | 701 | 701 |
| ht-20270101-093619-d42550 | Q-001 | D | claude-haiku-4-5-20251001 | replay | 9 | 0 | claude-haiku-4-5-20251001 | 1 | 1 | 701 | 701 |
| ht-20270101-094741-08f1de | Q-001 | D | claude-sonnet-5-6 | replay | 11 | 0 | claude-haiku-4-5-20251001 | 35 | 35 | 861 | 861 |
| ht-20270101-095514-84df07 | Q-007 | A |  |  |  |  | claude-haiku-4-5-20251001 | 55 | 55 | 861 | 861 |
| ht-20270101-102056-364ac7 | Q-007 | B | claude-sonnet-5-6 | replay | 11 | 0 | claude-haiku-4-5-20251001 | 46 | 46 | 861 | 861 |
| ht-20270101-102047-78ae5b | Q-007 | C | claude-sonnet-5-6 | replay | 2 | 0 | claude-haiku-4-5-20251001 | 55 | 55 | 861 | 997 |
| ht-20270101-113803-31c7ca | Q-007 | D | claude-sonnet-5-6 | replay | 11 | 0 | claude-haiku-4-5-20251001 | 43 | 43 | 997 | 997 |
| ht-20270101-095516-3e4d11 | Q-003 | A |  |  |  |  | claude-haiku-4-5-20251001 | 56 | 56 | 861 | 861 |
| ht-20270101-102056-ef40a6 | Q-003 | B | claude-sonnet-5-6 | replay | 14 | 0 | claude-haiku-4-5-20251001 | 1 | 1 | 861 | 861 |
| ht-20270101-104802-1cb79c | Q-003 | B | claude-sonnet-5-6 | replay | 15 | 0 | claude-haiku-4-5-20251001 | 49 | 49 | 861 | 861 |
| ht-20270101-102057-bbb7a6 | Q-003 | C | claude-sonnet-5-6 | replay | 2 | 0 | claude-haiku-4-5-20251001 | 52 | 52 | 861 | 861 |
| ht-20270101-113803-9a0dc1 | Q-003 | D | claude-sonnet-5-6 | replay | 15 | 0 | claude-haiku-4-5-20251001 | 37 | 37 | 997 | 997 |
| ht-20270101-095751-080386 | Q-006 | A |  |  |  |  | claude-haiku-4-5-20251001 | 61 | 61 | 861 | 861 |
| ht-20270101-102049-94978b | Q-006 | B | claude-sonnet-5-6 | replay | 8 | 0 | claude-haiku-4-5-20251001 | 38 | 38 | 861 | 861 |
| ht-20270101-102052-d909e2 | Q-006 | C | claude-sonnet-5-6 | replay | 2 | 0 | claude-haiku-4-5-20251001 | 64 | 64 | 861 | 997 |
| ht-20270101-113755-793e84 | Q-006 | D | claude-sonnet-5-6 | replay | 8 | 0 | claude-haiku-4-5-20251001 | 39 | 39 | 997 | 997 |
| ht-20270101-095752-c7c424 | Q-013 | A |  |  |  |  | claude-haiku-4-5-20251001 | 59 | 59 | 861 | 861 |
| ht-20270101-102059-1de6e2 | Q-013 | B | claude-sonnet-5-6 | both | 0 | 48 | claude-haiku-4-5-20251001 claude-sonnet-5-6 | 1 | 1 | 861 | 861 |
| ht-20270101-104753-b10c01 | Q-013 | B | claude-sonnet-5-6 | replay | 11 | 0 | claude-haiku-4-5-20251001 | 47 | 47 | 861 | 861 |
| ht-20270101-102058-264134 | Q-013 | C | claude-sonnet-5-6 | replay | 2 | 0 | claude-haiku-4-5-20251001 | 51 | 51 | 861 | 861 |
| ht-20270101-113802-54f7cf | Q-013 | D | claude-sonnet-5-6 | replay | 11 | 0 | claude-haiku-4-5-20251001 | 48 | 48 | 997 | 997 |

## Counts after merging

families: families of the last merge level. closing line: unique solutions in the run's own closing line. offered: solution ids listed for the choice of solutions to research.

| run id | question | run | raw ideas | raw ideas, closing line | families | closing line | offered |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ht-20270101-073945-566e27 | Q-004 | A | 164 | 164 | 32 | 22 | 34 |
| ht-20270101-082547-ad120a | Q-004 | A_r2 | 150 | 150 | 21 | 18 | 21 |
| ht-20270101-073946-d86cbc | Q-004 | B | 178 |  | 48 |  | 59 |
| ht-20270101-082545-9e14b2 | Q-004 | B | 114 | 114 | 30 | 16 | 30 |
| ht-20270101-073941-4b3d10 | Q-004 | C | 109 |  |  |  |  |
| ht-20270101-082544-7927ca | Q-004 | C | 161 | 161 | 28 | 24 | 34 |
| ht-20270101-073941-47b2eb | Q-004 | D | 99 |  | 11 |  | 11 |
| ht-20270101-083919-046377 | Q-004 | D | 0 |  |  |  |  |
| ht-20270101-085010-3f8170 | Q-004 | D | 114 | 114 | 19 | 10 | 20 |
| ht-20270101-083229-80c640 | Q-001 | A | 197 | 197 | 40 | 20 | 39 |
| ht-20270101-091319-2deaf1 | Q-001 | A_r2 | 164 | 164 | 15 | 12 | 15 |
| ht-20270101-091322-fdde3b | Q-001 | B | 97 |  | 15 |  | 15 |
| ht-20270101-093623-6ca797 | Q-001 | B | 0 |  |  |  |  |
| ht-20270101-094742-e7f53c | Q-001 | B | 115 | 115 | 24 | 14 | 14 |
| ht-20270101-091319-827b10 | Q-001 | C | 107 | 107 | 18 | 18 | 18 |
| ht-20270101-093619-d42550 | Q-001 | D | 0 |  |  |  |  |
| ht-20270101-094741-08f1de | Q-001 | D | 108 | 108 | 14 | 15 | 15 |
| ht-20270101-095514-84df07 | Q-007 | A | 176 | 176 | 22 | 13 | 24 |
| ht-20270101-102056-364ac7 | Q-007 | B | 134 | 134 | 21 | 16 | 22 |
| ht-20270101-102047-78ae5b | Q-007 | C | 192 | 192 | 18 | 11 | 19 |
| ht-20270101-113803-31c7ca | Q-007 | D | 112 | 112 | 45 | 30 | 42 |
| ht-20270101-095516-3e4d11 | Q-003 | A | 232 | 232 | 26 | 9 | 27 |
| ht-20270101-102056-ef40a6 | Q-003 | B | 0 |  |  |  |  |
| ht-20270101-104802-1cb79c | Q-003 | B | 187 | 187 | 28 | 25 | 28 |
| ht-20270101-102057-bbb7a6 | Q-003 | C | 199 | 199 | 38 | 18 | 42 |
| ht-20270101-113803-9a0dc1 | Q-003 | D | 176 | 176 | 26 | 13 | 25 |
| ht-20270101-095751-080386 | Q-006 | A | 105 | 105 | 23 | 20 | 23 |
| ht-20270101-102049-94978b | Q-006 | B | 71 | 71 | 26 | 21 | 24 |
| ht-20270101-102052-d909e2 | Q-006 | C | 121 | 121 | 44 | 43 | 43 |
| ht-20270101-113755-793e84 | Q-006 | D | 68 | 70 | 19 | 17 | 19 |
| ht-20270101-095752-c7c424 | Q-013 | A | 182 | 182 | 20 | 18 | 21 |
| ht-20270101-102059-1de6e2 | Q-013 | B | 43 |  |  |  |  |
| ht-20270101-104753-b10c01 | Q-013 | B | 109 | 109 | 18 | 12 | 18 |
| ht-20270101-102058-264134 | Q-013 | C | 153 | 153 | 38 | 16 | 38 |
| ht-20270101-113802-54f7cf | Q-013 | D | 137 | 136 | 17 | 9 | 17 |
