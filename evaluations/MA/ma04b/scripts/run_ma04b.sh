#!/usr/bin/env bash
# usage: run_ma04b.sh <tools/ma> <MA/scripts> <folder with key_map.jsonl, manifest.json, verdicts/> <masked sample.jsonl> <work dir>
set -eu
T=$1; X=$2; J=$3; SA=$4; W=$5; py="python -I"
merge() { n=$1; shift; $py "$X/drop_answers.py" "$J/verdicts" "$W/$n/v" "$@"; $py "$T/merge_verdicts.py" "$J" "$W/$n/v" "$SA" "$W/$n/merged_protocol"; $py "$X/two_votes_undecided.py" "$SA" "$W/$n/merged_protocol" "$W/$n/merged"; }
merge main
$py "$T/analyze.py" "$SA" "$W/main/merged/merged.jsonl" "$W/main/merged/reliability.csv" "$W/main/results"
for r in 1 2 3; do
  merge without_round$r round$r
  $py "$T/analyze.py" "$SA" "$W/without_round$r/merged/merged.jsonl" "$W/without_round$r/merged/reliability.csv" "$W/without_round$r/results"
  mkdir -p "$W/round${r}_only"; $py "$X/single_round.py" "$J" "$W/main/v" $r "$W/round${r}_only/merged.jsonl"
  $py "$T/analyze.py" "$SA" "$W/round${r}_only/merged.jsonl" "$W/main/merged/reliability.csv" "$W/round${r}_only/results"
done
