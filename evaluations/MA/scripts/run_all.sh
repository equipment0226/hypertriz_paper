#!/usr/bin/env bash
# usage: run_all.sh <tools/ma> <judging dir> <sample.jsonl> <work dir>     (judging dir holds key_map.jsonl and verdicts/)
set -eu
here=$(cd "$(dirname "$0")" && pwd); T=$1; J=$2; SA=$3; W=$4; py="python -I"
X="R1-MA-05-042 R2-MA-05-053 R3-MA-05-010"   # answered by another model, see the audit
merge() { n=$1; shift; $py "$here/drop_answers.py" "$J/verdicts" "$W/$n/v" "$@"; $py "$T/merge_verdicts.py" "$J" "$W/$n/v" "$SA" "$W/$n/merged_protocol"; $py "$here/two_votes_undecided.py" "$SA" "$W/$n/merged_protocol" "$W/$n/merged"; }
tables() { # run, merged folder, name of the output
  $py "$here/select_group.py" "$SA" "$W/$1/$2/reliability.csv" regular "$W/$1/$3_in"
  $py "$T/analyze.py" "$W/$1/$3_in/sample.jsonl" "$W/$1/$2/merged.jsonl" "$W/$1/$3_in/reliability.csv" "$W/$1/$3"; rm -f "$W/$1/$3"/tables/*_exception.tex; }
merge main $X
$py "$here/select_group.py" "$SA" "$W/main/merged/reliability.csv" regular "$W/main/pick"; mv "$W/main/pick/sample.jsonl" "$W/main/regular20_sample.jsonl"; rm -r "$W/main/pick"
tables main merged regular20 &
tables main merged_protocol regular20_protocol_rule &
$py "$T/analyze.py" "$SA" "$W/main/merged/merged.jsonl" "$W/main/merged/reliability.csv" "$W/main/with_q018" &
(merge all_answers; tables all_answers merged regular20) &
for r in 1 2 3; do
  (merge without_round$r $X round$r; tables without_round$r merged regular20) &
  (mkdir -p "$W/round${r}_only"; $py "$here/single_round.py" "$J" "$W/main/v" $r "$W/round${r}_only/merged.jsonl"
   $py "$T/analyze.py" "$W/main/regular20_sample.jsonl" "$W/round${r}_only/merged.jsonl" "$W/main/merged/reliability.csv" "$W/round${r}_only/regular20") &
done
wait
