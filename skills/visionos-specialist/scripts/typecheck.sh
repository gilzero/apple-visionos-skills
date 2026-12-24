#!/bin/bash
# @file: typecheck.sh
# @desc: typecheck Swift files against visionOS SDK
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "usage: typecheck.sh <file.swift> [more.swift ...]" >&2
  echo "  Checks that the files compile for visionOS without needing an Xcode project." >&2
  echo "  Set XROS_DEPLOYMENT_TARGET to test against an older minimum, e.g. 2.0 or 26.0." >&2
  exit 2
fi

sdk_version=$(xcrun --sdk xros --show-sdk-version)
deployment_target=${XROS_DEPLOYMENT_TARGET:-$sdk_version}
echo "visionOS SDK $sdk_version, deployment target $deployment_target"

# -parse-as-library lets a file hold @main and top-level declarations without a main.swift
if xcrun --sdk xros swiftc -typecheck -parse-as-library \
  -target "arm64-apple-xros${deployment_target}" "$@"; then
  echo "typecheck passed"
else
  echo "typecheck failed" >&2
  exit 1
fi
