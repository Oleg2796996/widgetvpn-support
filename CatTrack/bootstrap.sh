#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

command -v xcodegen >/dev/null 2>&1 || {
  echo "xcodegen is missing. Install it on the Mac, then rerun ./bootstrap.sh"
  exit 1
}

rm -rf CatTrack.xcodeproj
xcodegen generate
open CatTrack.xcodeproj
