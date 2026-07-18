# CatTrack on Mac

## What is ready
- SwiftUI source in `CatTrack/`
- SwiftData models
- RU/EN/FR/ES/DE localization files
- Milky minimal/cute design direction

## Fastest way to open in Xcode
1. In Terminal, from this folder run `./one_shot.sh`.
2. That creates `../CatTrackFresh`, copies the current app files, generates `CatTrack.xcodeproj`, and opens it.
3. Run on an iPhone Simulator.

## Files to inspect first
- `Views/HomeView.swift`
- `Views/CatProfileView.swift`
- `Views/AddEntryView.swift`
- `Views/DiaryView.swift`

## Notes
- The first launch seeds a default cat profile.
- Quick actions create entries immediately.
- Current code is ready for visual polish and localization wiring.
