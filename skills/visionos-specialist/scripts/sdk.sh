#!/bin/bash
# @file: sdk.sh
# @desc: Resolve and verify the visionOS SDK
set -euo pipefail

readonly deployment_target=27.3
if ! sdk_version=$(xcrun --sdk xros --show-sdk-version); then
  echo "Select Xcode with the visionOS $deployment_target SDK or newer." >&2
  exit 1
fi

IFS=. read -r major minor <<< "$deployment_target"
if [[ ! "$sdk_version" =~ ^([0-9]+)\.([0-9]+)(\.[0-9]+)?$ ]] ||
   (( BASH_REMATCH[1] < major || (BASH_REMATCH[1] == major && BASH_REMATCH[2] < minor) )); then
  echo "Expected visionOS SDK $deployment_target or newer, found '$sdk_version'." >&2
  exit 1
fi

sdk=$(xcrun --sdk xros --show-sdk-path)
if [[ ! -d "$sdk/System/Library/Frameworks" ]]; then
  echo "Missing visionOS frameworks in SDK at '$sdk'." >&2
  exit 1
fi
echo "visionOS SDK $sdk_version, deployment target $deployment_target"
