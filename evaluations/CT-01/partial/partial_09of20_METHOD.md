# 부분 참고값: 9문항 / 계획 20문항

This folder is a partial reference, not the planned measurement of 20 questions. It holds the eligible finished runs of 9 questions.
- File names start with `partial_NNofMM_` (runs in the table, questions planned). Every CSV has the column `scope`, and summary.json and stalls.json the field `scope`, with the text above. A folder never holds a partial reference and a full result together.
- Runs are judged and chosen by the same rules as in the full measurement (below). Statistics cover the chosen runs only. attempts.csv and the last table of table.md list everything left out with the reason: unfinished, not eligible, not started. An unfinished run has no tokens, time or cost here.
- The 9 questions are not a random sample of the 20, so the mean does not estimate that of the 20.

## conditions.csv
- `t_start`, `t_end`, `wall_s`: as below. `last_record`: last time stamp of the leader or any worker, also after the end.
- `other_eval_sessions`: other leading sessions that wrote at least one transcript row (leader or helper) between `t_start` and `t_end` and that launched at least one helper whose type starts with `triz-worker-`, `triz-replay-`, `ab-judge-`, `ma-judge-`, `baseline-` (or that are in the CT-01 registry). `of_which_ct01`: those in the CT-01 registry. `..._per_10min`: number of them that wrote a row, per 10-minute window counted from `t_start` (mean, minimum, maximum). Sessions without such a helper are in `sessions_not_evaluation`. Searched in: the session records of the client on the measuring computer. A session whose record is not there is not counted.
- `silent_over_8min_*`: gaps of more than 8 minutes without a row of the leader or any worker, within `t_start`..`t_end`: number and sum in seconds. `leader_silent_over_8min_*`: the same over the leader's rows alone. The leader writes nothing while it waits for its workers, so those gaps are mostly waiting, not idle time.
- `workers_interrupted`: workers whose transcript holds the client's own row for an interrupted request. Their tokens are counted as far as the transcript has them; the count of a response that was cut off can be too low.

---

# How attempts.csv, runs.csv, token_tiers.csv, summary.json and table.md are computed

Input: one leader transcript (`main.jsonl`) and its worker transcripts (`subagents/agent-*.jsonl`) per run, the registry, the collected folder, and `prices.json`.

## Which runs count
- The list of questions is fixed in the script (the 20 of PROTOCOL.md). The registry gives every attempt; attempt 1 has no suffix in folder names, attempt 2 has `_r2`.
- An attempt is eligible only if all of these hold: one solve call at least and a completion response, for the same run id where both texts show one; end later than start; at least one worker transcript with a response; token usage on every response; no row, of leader or workers, from a model other than `claude-haiku-5-5`; no message id that two files give with different content; registered once; at most 2 attempts; question in the list.
- The model check reads every `assistant` row of every file before message ids are merged, so a worker of another model stays visible even if it shares an id with the leader. Rows the client writes itself for a failed request (`<synthetic>`) are not responses and are counted in `client_error_rows`.
- The first eligible attempt of a question is the chosen one; attempts.csv gives the reason for every attempt. runs.csv, table.md and the statistics hold the chosen runs only, one per question.
- Numbers are written when every question is settled: one chosen run, or declared failed (`--failed`) after 2 attempts without an eligible one. summary.json names the failed questions.
- All files of this folder are written in one go; summary.json holds their SHA-256 and that of the price file, and `recompute_cost.py` refuses a folder in which they do not fit.

## Time
- `t_start`: timestamp of the leader's first tool call whose name ends with `triz_solve`.
- `t_end`: timestamp of the first tool result in the leader transcript that answers a `triz_*` call and whose text starts with `# 완료` (the full first line is `# 완료: 리포트가 준비되었습니다`). Every earlier `triz_next` result starts with `# 하위 에이전트 N개를 띄우세요`, or is a work bundle. No such result: `t_end` is empty and the run is not finished.
- `wall_s` = `t_end - t_start`. The time before the solve call (loading tools) and the leader's closing message are outside it. If a worker's last submit already carried the completion response, `worker_completion_seen_s_before_t_end` gives how much earlier that was.
- Stall: more than 120 s between two consecutive timestamped transcript rows of any type, over the leader and all workers together, within `t_start`..`t_end`. `ended_by` is the kind of row that ended it. A transcript row is written only when a content block is complete, so a stall ended by `model response` can be one long generation (or a wait at the provider) and not idle time: `wall_without_stalls_s` is a lower bound, `wall_s` is the main figure.

## Tokens
- Source: `message.usage` of the `assistant` rows. One API response is written as several rows, one per content block, with the same `message.id`; each id counts once, with the usage of its last row. Ids are also compared across files.
- `uncached_input` = `input_tokens`; `cache_write` = `cache_creation_input_tokens` (`cache_write_1h` is the part with the 1-hour lifetime, the rest is 5-minute); `cache_read` = `cache_read_input_tokens`; `output` = `output_tokens`, which includes thinking tokens.
- All responses of the session count, also those before `t_start` and after `t_end`; `input_side_before_solve`, `output_before_solve`, `input_side_after_done`, `output_after_done` show how much that is.
- The collected output-token figure is `output_tokens_total` in the run's `run.json` (`summary.json` has no token figure). It uses the same rule except that it takes the largest usage of an id; `output_minus_collected` is the difference (0 when the snapshot and the collected folder are of the same moment, empty when `collected_folder_found` is False).
- Not in the transcripts, so not counted: the request that summarises a conversation when it is compacted (`compactions` counts them), failed requests that the client repeated, and side requests of the client. Where a session was closed before the snapshot, `ledger_output_tokens` and `ledger_cost_usd` give the client's own total for comparison; it is written when the session is closed, so it lacks whatever a reopened session did afterwards.

## Cost
- Two conventions. `list_no_cache_discount` (정가, 캐시 할인 없음): (uncached input + cache write + cache read) x base input price + output x output price. `cache_rates` (캐시 요금 적용): each kind at its own listed price, with 5-minute and 1-hour cache writes priced separately.
- Each response is priced on its own. Where a model's price depends on prompt length (Claude Haiku 5.5: up to / over 100,000 tokens, counting cache reads and writes), the response takes the row of its own prompt length, for output too. So a cost cannot be recomputed from the token totals of a run. token_tiers.csv gives the tokens by role (leader, worker), model, request tier (prompt of at most 100,000 tokens, above) and kind (uncached input, 5-minute cache write, 1-hour cache write, cache read, output); `recompute_cost.py` multiplies them by prices.json and compares with the sum over requests in attempts.csv and runs.csv, without rounding.
- A price set that lacks a price for some response's prompt length gives an empty cost for the run.
- The tokens are those of the model that ran. Under another model's prices the result is only a price comparison at equal token counts; tokenizers differ (see `tokenizer_note` in prices.json).

## Counts
- Workers: worker transcripts. Rounds: groups of worker launches separated by a leader `triz_*` call. Accepted orders: `orders.accepted` in the collected `run.json`.
- token_tiers.csv and attempts.csv cover every attempt that has a completion response, also those not chosen; the cost of an attempt with another model is left empty.

## What the numbers are not
- Not a bill. The runs were made through a chat client; the cost is the list price of the tokens in the transcripts.
- Not the cost of an implementation that sends one request per order. On the chat path the whole conversation is read again at every tool round, by the leader and by each worker, so input-side tokens are higher.
- Not a property of the method alone: the time depends on launching about ten workers per round, on the slowest worker of each round, on provider load, and on other sessions running at the same time.
