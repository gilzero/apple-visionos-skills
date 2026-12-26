#!/bin/bash
# @file: sdk-lookup.sh
# @desc: Find Swift declarations and enclosing availability
set -euo pipefail

limit=${2-15}
if [[ $# -lt 1 || $# -gt 2 || -z "$1" || ! "$limit" =~ ^[1-9][0-9]*$ ]]; then
  echo "usage: sdk-lookup.sh <regex> [max-results]" >&2
  echo "example: sdk-lookup.sh 'var highFrameRateTrackingEnabled' 3" >&2
  exit 2
fi

source "$(dirname "$0")/sdk.sh"
roots=("$sdk/System/Library/Frameworks")
for directory in "$sdk/System/Library/SubFrameworks" "$sdk/usr/lib/swift"; do
  if [[ -d "$directory" ]]; then roots+=("$directory"); fi
done
export LC_ALL=C LOOKUP_PATTERN=$1
find -L "${roots[@]}" -name 'arm64*-apple-xros.swiftinterface' -exec awk -v limit="$limit" '
    function tidy(line) {
      sub(/^[[:space:]]+/, "", line)
      gsub(/(SwiftUICore|SwiftUI|RealityFoundation|RealityKit|Swift|Foundation|Spatial|ARKit|CoreFoundation|_RealityKit_SwiftUI|_Concurrency)(::|\.)/, "", line)
      return substr(line, 1, 420)
    }
    BEGIN { pattern = ENVIRON["LOOKUP_PATTERN"] }
    FNR == 1 {
      depth = 0
      pending = ""
      module = FILENAME
      sub(/\.swiftmodule\/.*/, "", module)
      sub(/.*\//, "", module)
    }
    /^[[:space:]]*(#|$)/ { next }
    {
      # Swift interfaces indent members of nested declarations.
      indent = match($0, /[^ ]/) - 1
      while (depth && levels[depth] >= indent) depth--
      if (match($0, /@available\(/)) {
        pending = pending "    " substr($0, RSTART) "\n"
        next
      }
      if ($0 ~ /^[[:space:]]*@[A-Za-z_.]+(\([^)]*\))?[[:space:]]*$/) next

      if ($0 ~ pattern) {
        printf "\n[%s:%d]\n", module, FNR
        for (i = 1; i <= depth; i++) printf "  in: %s\n%s", scopes[i], availability[i]
        printf "%s  %s\n", pending, tidy($0)
        if (++found >= limit) exit
      }
      if ($0 ~ /(^| )(extension|struct|class|enum|protocol|actor) / && $0 ~ /\{ *$/) {
        levels[++depth] = indent
        scopes[depth] = tidy($0)
        availability[depth] = pending
      }
      pending = ""
    }
  ' {} + | awk -v limit="$limit" '
    /^\[/ { hits++ }
    hits <= limit { print }
    END {
      if (!hits) print "No Swift interface match. Check imported C or Objective-C headers and typecheck a minimal use."
    }
  '
