#!/usr/bin/env bash
set -euo pipefail

src_dir="$(cd "$(dirname "$0")" && pwd)"
dst_dir="$(dirname "$src_dir")/CatTrackFresh"

command -v xcodegen >/dev/null 2>&1 || {
  echo "xcodegen is missing. Install it on the Mac, then rerun this script."
  exit 1
}

rm -rf "$dst_dir"
mkdir -p "$dst_dir"

rsync -a \
  --exclude '.git' \
  --exclude 'CatTrack.xcodeproj' \
  --exclude 'DerivedData' \
  --exclude 'xcuserdata' \
  --exclude '.aider.*' \
  --exclude 'one_shot.sh' \
  "$src_dir"/ "$dst_dir"/

cat > "$dst_dir/project.yml" <<'YAML'
name: CatTrack

options:
  bundleIdPrefix: com.olegkonovalov
  deploymentTarget:
    iOS: 17.0

settings:
  base:
    SWIFT_VERSION: 5.0
    GENERATE_INFOPLIST_FILE: YES

configurations:
  Debug: debug
  Release: release

targets:
  CatTrack:
    type: application
    platform: iOS
    sources:
      - path: CatTrackApp.swift
      - path: Components
      - path: Models
      - path: Services
      - path: Views
    resources:
      - path: Localization
    settings:
      base:
        PRODUCT_BUNDLE_IDENTIFIER: com.olegkonovalov.CatTrack
        TARGETED_DEVICE_FAMILY: "1"
        SUPPORTS_MACCATALYST: NO
        SUPPORTED_PLATFORMS: iphoneos iphonesimulator
        CODE_SIGN_STYLE: Automatic
YAML

cd "$dst_dir"
rm -rf CatTrack.xcodeproj
xcodegen generate
open CatTrack.xcodeproj
