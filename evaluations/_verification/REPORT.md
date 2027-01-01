# Independent verification of the evaluation numbers

Date: 2027-01-01. Paths are relative to the scratch root (S) or to the evidence repository (`rp/`).
My numbers were written to `eval/verification/derived.json` at 19:49:15. `CLAIMS.md` was opened after that. Checks marked "after" were made after the claims were read and are not in `derived.json`.
All scripts are my own (`eval/verification/scripts/`). No script from the evaluation's tools was run or imported.

Result: parts B and D agree in full. The items that differ, or hold only under a definition the claim does not state, are:
- A: the maximum of raw ideas per local row (21.4, should be 21.3); calls per local row (12.5 includes reused calls, the claimed call total does not).
- C: two DOI ratings; "different work" is 226 plus 1 undecidable in my reading, 227 in the claim.
- E: "unique after merging" for Q-004 A, B, D and Q-001 A (the 92 of Q-001 A counts families twice); the source of one replayed answer in Q-004 D.

## A. Regular runs, 20 questions

Main source: `rp/Q-NNN/logs/run_terminal.json` (calls plus reused calls of each agent; cross-checked with `agent_usage.csv`). Others: `rp/Q-NNN/Q-NNN_totalreport.html`, `rp/Q-NNN/Q-NNN_ideas.xlsx`, `rp/Q-NNN/logs/late_stage_workers.csv`, `eval/Q0NN_input.json`.

| quantity | claimed | derived | same? | how derived |
|---|---|---|---|---|
| interpretations set up / lost / passed | 63 / 7 / 56 | 63 / 7 / 56 | yes | pre-research calls, minus failed; equals the perspectives in the reports |
| interpretations passed, median (range) | 2.5 (1-6) | 2.5 (1-6) | yes | per question |
| scopes | 743 | 743 | yes | scope-analysis calls |
| local-problem rows | 2,246 | 2,246 | yes | function-analysis calls; equals trend calls |
| trade-offs | 2,605 | 2,605 | yes | technical-contradiction calls |
| paradoxes | 2,219 | 2,219 | yes | physical-contradiction calls, 2 failed calls included |
| raw ideas | 43,273 | 43,273 | yes | number printed in each report; the logs do not hold it |
| merge calls | 818 | 818 | yes | 23 failed calls included |
| unique solutions after merging | 1,644 | 1,644 | yes | solutions entering the late stage; the reports print 1,612 |
| passed review / reviewed | 1,566 / 1,619 | 1,566 / 1,619 | yes | run-end counts |
| final solutions | 1,565 | 1,565 | yes | rows of the ideas workbooks |
| model calls | 27,403 | 27,403 | yes | fresh calls, 228 failed calls included |
| calls per local row, overall | 12.5 | 12.49 with reused calls; 12.20 without | only with reused calls | 28,056 / 2,246; 27,403 / 2,246 |
| calls per local row, range | 10.0-15.3 | 10.02-15.35 with reused; 5.15-15.35 without | only with reused calls | per question |
| scopes per problem | 13.1 (9.5-22.0) | 13.1 (9.5-22.0) | yes | problems that passed; with problems set up, 11.4 (6-22) |
| local rows per scope | 3.04 (2.12-3.86) | 3.04 (2.12-3.86) | yes | per question |
| raw ideas per local row | 19.0 (13.0-21.4) | 19.0 (13.0-21.3) | **no** | maximum is Q-019: 5,465 / 256 = 21.348 |
| medians of the levels | 2.5, 31.5, 85, 1,615 | 2.5, 31.5, 85, 1,615 | yes | per question |
| effect-database items | 3,194 | not in the run logs | see Could not verify | |
| question length, median (range) | 423.5 (253-636) | 423.5 (253-636) | yes | field `question`, characters |
| business lane | Q-004, 017, 019, 032 | same 4 | yes | business calls in the logs |

## B. Reference solutions

| quantity | claimed | derived | same? | how derived |
|---|---|---|---|---|
| 20 questions | 210 (129 / 62 / 19) | 210 (129 / 62 / 19) | yes | `rp/total evalset.xlsx`, one row per solution, status column; the per-question workbooks agree |
| Q-018 | 14 | 14 (5 / 9 / 0) | yes | same |

## C. E-13, DOIs

| quantity | claimed | derived | same? | how derived |
|---|---|---|---|---|
| unique DOIs | 450 | 450 | yes | `doi_occurrences.csv` without Q-018, one raw response file each |
| not registered, truncated included | 184 + 1 | 185 | yes | Handle code 100 and Crossref 404 in `raw/` |
| truncated | 1 | 1 | yes | 10.1016/j.tribology.2019.102 |
| same work | 38 | 38 | total yes, membership no | my own reading of text against registry record |
| different work | 227 | 226, plus 1 I could not decide | **no, by 1** | same |
| database DOIs rated same work | 30 of 31 | 30 of 31 with the evaluation's ratings | yes (after) | DOIs in the two effect catalogues (not published) |
| other DOIs rated same work | 8 of 419 | 8 of 419 | yes (after) | same |

Agreement of my 265 ratings with `decisions.tsv`: 180 agree (22 same work, 158 different), 2 differ, 83 have no row there. Against the class column: 263 agree, the same 2 differ.

| DOI | question, occurrence | mine | evaluation | why |
|---|---|---|---|---|
| 10.1007/s10551-025-06024-7 | Q-019, 466 | same work | N, kept as different | same subject; the written title differs from the registered one |
| 10.3390/app15189917 | Q-032, 609 | undecidable | same work | the occurrence has no surrounding text; the evaluation judged from the idea's topic |

## D. AB-13, single-call baseline

| quantity | claimed | derived | same? | how derived |
|---|---|---|---|---|
| answers | 20 | 20 | yes | `eval/AB-13/answers/` |
| solutions | 197 | 197 | yes | entries of the `solutions` field. Numbered headings alone give 179; Q-002 (8) and Q-017 (10) use another layout |
| output tokens | 140,069 | 140,069 | yes | sum over answers |
| model | claude-haiku-4-5-20251001 | same, all 20 | yes | model field |

## E. Finished AB runs

Sources: `eval/sessions/{q004_a, q004_b2, q004_d2, q001_a, q001_c}` (also q004_c2, the source of Q-004 D). The registry assigns q004_b2 to Q-004 B.

| quantity | claimed | derived | same? | how derived |
|---|---|---|---|---|
| Q-004 A accepted / issued | 162 / 166 | 162 / 166 | yes | sum of the server's recorded counts / distinct order ids |
| Q-004 A workers, rounds | 49, 5 | 49, 5 | yes | launches; a gap over 60 s starts a round |
| Q-004 A resources by depth | 11/22/19 | 11/22/19 | yes | accepted answers |
| Q-004 A scopes | 9 | 9 listed, 4 selected, 6 analysed | yes | 9 is the number listed |
| Q-004 A local problems | 6 + 5 | 6 + 5 | yes | original + added |
| Q-004 A raw ideas | 164 | 164 | yes | |
| Q-004 A unique after merging | 32 | 22 (run's closing line); 34 (ids offered for selection) | **no** | see Differences |
| Q-004 A output tokens | 1,619,263 | 1,619,263 | yes | workers 1,581,666 + lead 37,597, once per message id |
| Q-004 B accepted / issued | 131 / 133 | 131 / 133 | yes | |
| Q-004 B local, raw | 6 + 0, 114 | 6 + 0, 114 | yes | |
| Q-004 B unique | 30 | 16 (closing line); 30 (ids offered) | depends on definition | |
| Q-004 B replay | 10 of 10 identical | 5 of 10 identical to Q-004 A in full; the other 5 identical once the added local problem is removed | yes, against the edited replay list | an 11th answer was not replayed |
| Q-004 D accepted / issued | 120 / 122 | 120 / 122 | yes | |
| Q-004 D local, raw | 6 + 1, 114 | 6 + 1, 114 | yes | violation confirmed, scope S3 |
| Q-004 D unique | 19 | 10 (closing line); 20 (ids offered) | **no** | |
| Q-004 D replay | 10 of 11 identical | against Q-004 C: 4 in full, 5 after removing the added local problem, 1 different (S3), 1 with no accepted answer in C | **partly** | the last one equals Q-004 A |
| Q-001 A accepted / issued | 198 / 199 | 198 / 199 | yes | |
| Q-001 A workers, rounds | 55, 6 | 55, 6 | yes | |
| Q-001 A raw ideas | 197 | 197 | yes | |
| Q-001 A unique | 92 | 20 (closing line); 39 (ids offered); 40 (last review, after) | **no** | 92 counts twice |
| Q-001 A output tokens | 1,836,523 | 1,836,523 | yes | workers 1,796,523 + lead 40,000 |
| Q-001 C accepted / issued | 118 / 120 | 118 / 120 | yes | |
| Q-001 C depth, local, raw | 17/33/0, 6 + 3, 107 | same | yes | |
| Q-001 C unique | 18 | 18 (closing line and ids offered) | yes | |

Not in the claims, derived for completeness:

| run | output tokens, workers / lead | workers, rounds | returned events (orders) | failed |
|---|---|---|---|---|
| Q-004 A | 1,581,666 / 37,597 | 49, 5 | 25 (19) | 4 |
| Q-004 B | 1,472,268 / 42,392 | 60, 7 | 20 (17) | 2 |
| Q-004 D | 1,380,483 / 28,370 | 45, 6 | 20 (15) | 2 |
| Q-001 A | 1,796,523 / 40,000 | 55, 6 | 18 (16) | 1 |
| Q-001 C | 1,128,767 / 31,543 | 41, 5 | 11 (8) | 2 |

- Model: every response of leads and workers is claude-haiku-4-5-20251001.
- Worker tools: only the five allowed tools were called.
- Conditions: no depth-2 resource in Q-004 D or Q-001 C. No added local problem in Q-004 B. One in Q-004 D.
- Q-001 C replay: the 2 replayed answers are identical to Q-001 A.

## Differences

1. **Raw ideas per local row, maximum 21.4.** The value is 21.348 (Q-019), which rounds to 21.3.
2. **Calls per local row, 12.5.** This uses 28,056 calls: 27,403 fresh ones plus 653 that Q-001 reused from an earlier run. The claimed call total is 27,403, which gives 12.2. The two claims rest on different bases. Without Q-001, fresh calls per row are 12.59.
3. **"Unique after merging" in part E.** The claimed 32, 30, 19, 92 and 18 are the number of families in the accepted merge-review answers, summed over all such answers. The run's own closing line gives 22, 16, 10, 20 and 18.
4. **Q-001 A, 92.** That run had three merge-review answers: 27 and 25 families in a first pass, then 40 in a second pass. The second pass had 52 entries as input, which is 27 + 25, and its entries carry the principle text written in the first pass. So 92 = 27 + 25 + 40 counts the first-pass families twice. On the family definition the value is 40. The other four runs had one merge review each and are not affected.
5. **Q-004 D, replay and violation.** The replay worker first sent S3 with one local problem, matching the replay list. The server returned it, reporting a missing resource mapping. The worker then resent S3 with a second, added local problem, whose text also differs from the one in Q-004 C. The violation therefore entered in the replay step, after a return for correction.
6. **Q-004 D, reader-needs answer.** It is counted as a replay of Q-004 C. Q-004 C has no accepted answer for that order: it was returned twice and recorded as failed. The answer in D is identical to the one in Q-004 A. The 10 of 11 holds against the replay list, not against run C.
7. **Q-004 B, reader-needs answer.** Its replay list had no entry for this stage, so the worker wrote a new answer (28 needs; Q-004 A has 26). B and A therefore differ in this stage as well as in the added local problems.
8. **DOI ratings.** See the two rows in part C. [One sentence on the database split removed before publication: read together with the table in part C it would show which single DOI is in the catalogue.]

The one-unit gap 1,565 / 1,566 comes from Q-005. The report says 192 solutions were researched and that 1 of them is shown inside another because they proved to be the same. The workbook has 191 rows for Q-005. All other questions agree.

## Could not verify

- **Question text in AB-13.** The records hold only a short hash of the prompt file, and the prompt files are not under S. The hashes of the question, of the input files and of simple joins of their fields match none of them.
- **Raw ideas in part A.** The count appears only in the reports, not in the logs.
- **3,194 effect-database items.** No count in the run logs equals it. It is the size of the catalogues (after): the engineering and the business effect catalogue (not published) hold 2,100 and 1,094 entries, together 3,194. What the logs do hold: 12,865 searches with 102,920 returned results over the whole log period, including runs outside the 20, and 1,623 completed effect-stage answers.
- **Wholly blind DOI ratings.** I saw about 10 rows of `decisions.tsv`, occurrence 466 among them, while checking its format and before I rated.
- **Some answers from the session records alone.** A few submissions have broken brackets. I read them with my own repair. In Q-001 C, 5 of 118 came out different from the collector's version (S3-U2 twice, S7-U1, S7-U7 twice); I did not establish which reading the server used.

## Observations

- Q-004 C, the source of Q-004 D, has no closing line in its session record. One order (the key summary) was issued and is neither accepted nor recorded as failed; it was returned once and resent. The run is not in the list of finished runs.
- One 10.1177 DOI, a paper on peer reviewers (occurrences 297, 528, 308, 309), is cited for its own work twice and for other works twice. I counted it as same work.
- The engineering catalogue contains no DOI. All 634 database DOIs are in the business catalogue, so "database DOI" here means "business-catalogue DOI".
- Several unregistered or mismatched DOIs look like placeholders, for example 10.1016/j.cej.2019.123456 and 10.1016/j.cej.2017.065432.
- Worker sessions in part E had an attached memory index in their context (541 characters in the Q-004 A worker checked, 701 in the two Q-001 workers checked). It describes the thesis project. Its length is not the same in all runs.
- Output tokens must be counted once per message id. Summing every line gives about three times as much.
- Session files and stage answers contain text worded as instructions. It was treated as data.

## Source files and times (2027-01-01, local)

| files | modified |
|---|---|
| `rp/Q-NNN/` logs, reports, workbooks; `rp/total evalset.xlsx` | 17:22 |
| `rp/evaluations/E-13/doi_occurrences.csv`, `decisions.tsv` | 18:27:27 |
| `eval/AB-13/answers/` | 18:19:40 |
| `eval/sessions/q004_a` | 19:25:29-19:25:48 |
| `eval/sessions/q004_b2` | 19:26:15-19:26:46 |
| `eval/sessions/q004_d2` | 19:27:27-19:27:45 |
| `eval/sessions/q001_a` | 19:27:50-19:28:14 |
| `eval/sessions/q001_c` | 19:29:40-19:30:02 |
| `eval/collected2` Q-001 A, Q-001 C | 19:28:37, 19:30:06 |
| `eval/collected2` Q-004 A, B, C, D | first read at 19:25:52-19:27:49; rewritten by another process at 19:49:23-19:56:06, during the comparison |

The full list for each file is in `derived.json` (`mtimes`, and `files` under each run).
