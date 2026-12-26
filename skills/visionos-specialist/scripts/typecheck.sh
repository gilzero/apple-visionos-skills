#!/bin/bash
# @file: typecheck.sh
# @desc: Check Swift against visionOS
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "usage: typecheck.sh <file.swift> [more.swift ...]" >&2
  exit 2
fi

for file in "$@"; do
  if [[ "$file" != *.swift || "$file" == -* || ! -f "$file" ]]; then
    echo "Expected a Swift source file: $file" >&2
    exit 2
  fi
done

source "$(dirname "$0")/sdk.sh"
# Swift 6 checks actor transfers after the typechecking phase.
xcrun --sdk xros swiftc -sdk "$sdk" -swift-version 6 -parse-as-library \
  -target "arm64-apple-xros$deployment_target" -module-name VisionOSCheck \
  -whole-module-optimization -emit-sil -o /dev/null "$@"
echo "typecheck passed"
