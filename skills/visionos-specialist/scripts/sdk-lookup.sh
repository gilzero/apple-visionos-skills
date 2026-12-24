#!/bin/bash
# @file: sdk-lookup.sh
# @desc: look up declarations in installed visionOS SDK
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "usage: sdk-lookup.sh <regex> [max-results]" >&2
  echo "  e.g. sdk-lookup.sh 'func defaultLaunchBehavior'" >&2
  echo "       sdk-lookup.sh 'struct ManipulationComponent' 3" >&2
  echo "       sdk-lookup.sh 'class [A-Za-z]+Provider' 40" >&2
  exit 2
fi

pattern=$1
max_results=${2:-15}
sdk_path=$(xcrun --sdk xros --show-sdk-path)
sdk_version=$(xcrun --sdk xros --show-sdk-version)
echo "visionOS SDK $sdk_version"

# -L because the versioned SDK directory is a symlink
find -L "$sdk_path/System/Library/Frameworks" "$sdk_path/System/Library/SubFrameworks" "$sdk_path/usr/lib/swift" \
  -name 'arm64e-apple-xros.swiftinterface' -print0 2>/dev/null |
  LOOKUP_PATTERN="$pattern" xargs -0 awk -v max_results="$max_results" '
    function tidy(line) {
      sub(/^[[:space:]]+/, "", line)
      gsub(/(SwiftUICore|SwiftUI|RealityFoundation|RealityKit|Swift|Foundation|Spatial|ARKit|CoreFoundation|_RealityKit_SwiftUI|_Concurrency)(::|\.)/, "", line)
      return substr(line, 1, 420)
    }
    BEGIN { pattern = ENVIRON["LOOKUP_PATTERN"] }
    FNR == 1 {
      pending = ""; scope = ""; scope_availability = ""
      module = FILENAME
      sub(/\.swiftmodule\/.*/, "", module)
      sub(/.*\//, "", module)
    }
    # availability sits on its own line above the declaration it applies to
    /^[[:space:]]*@available/ { pending = pending "    " tidy($0) "\n"; next }
    /^[[:space:]]*(#if|#else|#endif|@[A-Za-z_.]+(\([^)]*\))?[[:space:]]*$)/ { next }
    {
      is_top_level = ($0 !~ /^[[:space:]]/)
      if ($0 ~ pattern && found < max_results) {
        found++
        printf "\n[%s:%d]\n", module, FNR
        if (!is_top_level && scope != "") printf "  in: %s\n%s", scope, scope_availability
        printf "%s  %s\n", pending, tidy($0)
      }
      if (is_top_level && $0 ~ /(extension|struct|class|enum|protocol|actor) /) {
        scope = tidy($0); scope_availability = pending
      }
      pending = ""
    }
    END { if (!found) print "\nno match in this invocation (symbol may be absent from this SDK or Objective-C only)" }
  ' | awk '/^no match/ { misses = misses $0 "\n"; next } NF { hits++ } { print } END { if (!hits) printf "%s", misses }'
