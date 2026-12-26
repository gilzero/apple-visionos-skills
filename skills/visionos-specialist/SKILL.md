---
name: visionos-specialist
description: Build, debug and review native Apple Vision Pro apps targeting visionOS 27.3. Use for visionOS SwiftUI scenes, volumes, immersive spaces, spatial UI, RealityKit input and rendering, ARKit providers, spatial accessories, headset testing and App Store readiness. Use for visionOS SDK lookups and build errors. For generic SwiftUI, RealityKit or ARKit requests, check for a Vision Pro target first.
---

# visionOS specialist

Use **visionOS 27.3** as the minimum deployment target and Swift 6 language mode. Call available APIs directly. Keep checks for hardware support, permissions and tracking state.

## Establish the context

- Check `XROS_DEPLOYMENT_TARGET`, the package platform or the XcodeGen spec. Update the native target at its source of truth. Report mismatches during review. Preserve higher deployment targets and other platforms' settings.
- Decide whether the feature needs to hide other apps. A window or volume can coexist with them in Shared Space. Any immersive style, including `.mixed`, puts the app in a Full Space.

| Choose | For |
|---|---|
| `WindowGroup` or a single `Window` | Conventional interfaces, navigation and controls |
| `.windowStyle(.volumetric)` | Bounded 3D objects alongside other apps |
| `ImmersiveSpace` with `.mixed` | Unbounded content in the room, hand skeletons or world tracking |
| `.progressive` or `.full` | Environments that partly or fully replace the room |

## Read only the relevant references

| Task | Reference |
|---|---|
| Scene setup, launch, restoration, placement and immersion | [Scenes](references/scenes.md) |
| Glass, hover, ornaments, scrolling, 3D layout and drag and drop | [Spatial UI](references/spatial-ui.md) |
| `RealityView`, taps, manipulation, attachments, assets, rendering and performance | [RealityKit](references/realitykit.md) |
| Hands, spatial accessories, world anchors, permissions and tracking loss | [ARKit and input](references/arkit-and-input.md) |
| Sizes, spacing, typography, comfort and motion | [Design](references/design.md) |
| Native build settings, simulator limits and App Store submission | [Build and release](references/build-and-release.md) |
| Reviewing an existing app | [Review checklist](references/review-checklist.md) |

## Check the SDK and the result

Resolve `scripts/` and `references/` from this file's directory. Select a stable Xcode. The scripts report its visionOS SDK version and check against the skill's deployment target. Pass absolute project paths when working from the skill directory.

```bash
scripts/sdk.sh
scripts/sdk-lookup.sh 'var highFrameRateTrackingEnabled'
scripts/sdk-lookup.sh 'func draggable<Item>' 3
scripts/typecheck.sh /path/to/GardenSpace.swift /path/to/GardenModel.swift
```

Check unfamiliar names, signatures and compiler errors with the lookup. Read the enclosing declarations too. `@available(visionOS, unavailable)` excludes a symbol. A newer SDK can expose APIs above the deployment target. Confirm availability with the compiler. A missing match is inconclusive. Imported C and Objective-C APIs, generated symbols and package code may be absent from Swift interfaces. Typecheck a minimal use or build the project. If the SDK is missing, use Apple's documentation and say what remains uncompiled.

For a full app, [build the actual target](references/build-and-release.md) and inspect the built Info.plist when investigating scene or authorization failures.

## Frequent failure modes

- **Nothing opens.** Check the scene ID, launch role and `UIApplicationSceneManifest` → `UIApplicationSupportsMultipleScenes`. Await the immersive action, handle cancellation and errors, and synchronise state on dismissal. Suppress transient scenes at launch and disable their restoration.
- **Taps miss a model.** Check the input target and its descendant collision shapes. Generate shapes in the correct local space and account for an off-centre mesh. Use `ManipulationComponent.configureEntity(_:)` for standard manipulation.
- **The view stalls.** Load assets asynchronously. Keep `RealityView` updates idempotent. Reading `entity.observable` and writing the same value back in an update can produce a feedback loop.
- **Tracking fails.** Check each provider separately. Spatial accessories work in Shared Space. World tracking needs a Full Space and has no permission prompt. Hand tracking needs both a Full Space and permission. Keep a usable fallback for unavailable hardware or denied access.
- **A control depends on gaze.** The system renders hover privately. Use an explicit action for side effects.
- **The interface feels uncomfortable.** Use glass and semantic text styles, allocate 60 points per interactive element, and anchor persistent content to a window or the room. Prefer metres for physical volumes and points for windows.

Report what compiled, what ran, and what still needs a headset. For reviews, lead with actionable findings and give file and line, user impact, evidence and a concrete fix. Distinguish documented behaviour from unverified runtime hypotheses.

Baseline checked against the [visionOS 27.3 release](https://developer.apple.com/news/releases/release-20261214c/) and [Xcode 27.3 release notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-27_3-release-notes). The references distinguish SDK declarations, documented behaviour and device-only checks.
