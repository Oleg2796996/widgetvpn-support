# CatTrack — Golden Build Reference

**Commit:** `e47cd25` (branch: `cattrack-friday-build`)
**Date:** 05.06.2026
**Result:** App Store upload SUCCESS, version 1.0.1 (build 2)

## What was required for App Store acceptance

### 1. Assets.xcassets in `sources` (NOT `resources`)

xcodegen 2.45.4 ignores `Assets.xcassets` in the `resources` section (even with `buildPhase: resources`). Must be in `sources`:

```yaml
sources:
  - path: CatTrackApp.swift
  - path: Components
  - ...
  - path: Assets.xcassets    # HERE, not in resources!
```

Without this, xcodegen generates a project with **no asset catalog at all** → no Assets.car in .app bundle → errors 91111 (missing 1024x1024) and 90022 (missing 120x120).

### 2. Explicit Info.plist with CFBundleIcons

`GENERATE_INFOPLIST_FILE: NO` + explicit `Info.plist` at project root with:

```xml
<key>CFBundleIconName</key>
<string>AppIcon</string>
<key>CFBundleIcons</key>
<dict>
  <key>CFBundlePrimaryIcon</key>
  <dict>
    <key>CFBundleIconFiles</key>
    <array><string>AppIcon60x60</string></array>
    <key>CFBundleIconName</key><string>AppIcon</string>
  </dict>
</dict>
<key>CFBundleIcons~ipad</key>
<dict>
  <key>CFBundlePrimaryIcon</key>
  <dict>
    <key>CFBundleIconFiles</key>
    <array><string>Icon-60@2x</string></array>
  </dict>
</dict>
```

This references legacy icon files in bundle root.

### 3. Legacy icons in bundle root

App Store requires `AppIcon60x60@2x.png` (120x120) in the .app bundle root for iOS >= 10.0 compatibility. These are NOT inside Assets.car — they're loose files copied via postBuildScript:

```yaml
postBuildScripts:
  - name: Copy Legacy Icons
    script: |
      set -e
      DEST="$TARGET_BUILD_DIR/$UNLOCALIZED_RESOURCES_FOLDER_PATH"
      mkdir -p "$DEST"
      for icon in AppIcon60x60.png AppIcon60x60@2x.png AppIcon60x60@3x.png Icon-60@2x.png Icon-60@3x.png; do
        [ -f "$SRCROOT/$icon" ] && cp "$SRCROOT/$icon" "$DEST/"
      done
```

Files in project root:
- `AppIcon60x60.png` (60x60)
- `AppIcon60x60@2x.png` (120x120) ← critical for error 90022
- `AppIcon60x60@3x.png` (180x180)
- `Icon-60@2x.png` (120x120) ← for iPad
- `Icon-60@3x.png` (180x180)

### 4. Contents.json — 15 slots with filenames

No `iphone 120x120` entry! The 120x120 slot is `iphone 60x60 @2x`. Having an explicit `120x120` size entry breaks validation.

### 5. Version

```yaml
MARKETING_VERSION: "1.0.1"
CURRENT_PROJECT_VERSION: "2"
```

Version 1.0.0 was already approved, so 1.0.1 required.

## Common mistakes to avoid

1. **Don't put Assets.xcassets in `resources`** — xcodegen 2.45.4 silently ignores it
2. **Don't add `iphone 120x120` entry to Contents.json** — use `iphone 60x60 @2x` instead
3. **Don't rely on `GENERATE_INFOPLIST_FILE: YES`** — explicit Info.plist with CFBundleIcons is required
4. **Don't forget `AppIcon-1024.png`** (not just `AppIcon.png`) — must match Contents.json filename
5. **Legacy icons must be CgBI format** — copy from golden archive or let Xcode convert via Copy Bundle Resources
6. **Always `rm -rf DerivedData` + `rm -rf .xcodeproj` + `xcodegen generate`** before building after project.yml changes

## Build commands on Mac

```bash
cd ~/Dev/CatTrack
git pull origin cattrack-friday-build
rm -rf CatTrack.xcodeproj
rm -rf ~/Library/Developer/Xcode/DerivedData/CatTrack-*
xcodegen generate
# Verify Assets.xcassets in project:
grep "Assets" CatTrack.xcodeproj/project.pbxproj | head -3
# Open Xcode, select Team, Clean (⇧⌘K), Archive, Distribute
```
