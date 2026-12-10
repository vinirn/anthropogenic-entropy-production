#!/usr/bin/env bash
# Run TheDiaTo (indirect method) for historical and hist-nat, one model
# realization at a time: generate recipes, run ESMValTool, collect the annual
# global means into results/smat_annual.csv, then delete the downloaded data
# and the ESMValTool output so the disk never holds more than one model.
#
# Usage: ./run_batch.sh MODEL:MEMBER [MODEL:MEMBER ...]
# Needs the micromamba env "esmvaltool" (see README.md).
set -u
cd "$(dirname "$0")"

MAMBA="$HOME/micromamba/bin/micromamba run -n esmvaltool"
DATA="$HOME/climate_data"
LOGDIR="$DATA/logs"
mkdir -p "$LOGDIR" results

for item in "$@"; do
  model=${item%%:*}; member=${item##*:}; tag="${model}_${member}"
  echo "=== $tag  $(date -u +%H:%M:%S)"
  ok=1
  for exp in hist-nat historical; do
    recipe=$(python3 make_recipe.py "$exp" "$item" --tag "$tag")
    log="$LOGDIR/${exp}_${tag}.log"
    if $MAMBA esmvaltool run "$PWD/$recipe" > "$log" 2>&1 \
       && grep -q "Run was successful" "$log"; then
      echo "  $exp ok"
    else
      echo "  $exp FAILED (see $log)"; ok=0
    fi
  done
  runs=$(ls -d "$DATA"/esmvaltool_output/recipe_thediato_*_"$tag"_* 2>/dev/null)
  if [ "$ok" = 1 ]; then
    $MAMBA python collect_results.py $runs 2>&1 | grep -E "^\s+$model|rows"
    echo "$tag" >> results/done.txt
  fi
  # free disk: raw data of this model and the ESMValTool output
  find "$DATA/esgf" -type d -name "$model" -prune -exec rm -rf {} +
  [ "$ok" = 1 ] && rm -rf $runs
  df -h "$HOME" | awk 'NR==2 {print "  disk free: " $4}'
done
