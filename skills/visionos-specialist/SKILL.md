---
name: visionos-specialist
description: Build, review, debug and port apps for Apple Vision Pro on visionOS 26 and 27, with API names checked against the visionOS 27.3 SDK. Covers SwiftUI windows, volumes and immersive spaces, ornaments, glass and hover effects, 3D layout, RealityKit and RealityView, Reality Composer Pro, ARKit data providers, hand tracking, spatial accessories, Apple's spatial design guidelines, performance, and bringing iPhone or iPad apps to Vision Pro and the App Store. Use this whenever the work touches visionOS, Apple Vision Pro, xrOS, spatial computing, RealityKit, RealityView, ImmersiveSpace, volumetric windows, Model3D, ARKitSession, hand tracking, spatial accessories or a Reality Composer Pro package, and whenever someone asks why an entity will not respond to taps, how to place a window or volume, or how to make an existing app work in the headset, even if they never say "visionOS". Not for ARKit on iPhone or iPad (ARView, ARSCNView, ARSession), WebXR, Unity or Unreal projects, or ordinary SwiftUI with no spatial target.
---

# visionOS specialist

visionOS changed a great deal in versions 26 and 27, after most training data was written. API names that look right from memory are often wrong, renamed or missing on this platform. `glassEffect`, the Liquid Glass modifier on iOS 26, is marked unavailable on visionOS, where the modifier is `glassBackgroundEffect`. So treat this skill and the installed SDK as the source of truth, and treat memory as a hint.

Everything in the reference files was checked on 2026-12-24 against the visionOS 27.3 SDK (Xcode 27.3) and Apple's documentation. Each file says where its facts came from.

## Start by pinning down four facts

Most wrong answers come from skipping these. Find them in the project before writing code; ask only if the project does not say.

1. **Deployment target.** Read `XROS_DEPLOYMENT_TARGET` (or the `visionOS` platform in `Package.swift` or `project.yml`). An API from visionOS 26 or 27 needs `if #available(visionOS 26.0, *)` when the target is lower. [references/whats-new.md](references/whats-new.md) maps APIs to versions.
2. **Installed SDK.** Run `xcrun --sdk xros --show-sdk-version`. If it is older than 27, the visionOS 27 APIs here will not compile.
3. **Native or compatible.** A target built with the visionOS SDK is native. An iOS target running as "Designed for iPad" is a compatible app, with no volumes, immersive spaces or RealityKit content in 3D. See [references/porting-and-release.md](references/porting-and-release.md).
4. **Which space the feature lives in.** This decides which APIs work at all (next section).

## Choose the container before the code

| Container | Declared as | Use for | What you can read |
|---|---|---|---|
| Window | `WindowGroup` or `Window` | 2D interfaces, the default | System gestures only |
| Volume | `.windowStyle(.volumetric)` | Bounded 3D content shown beside other apps | System gestures, spatial accessories |
| Immersive space, `.mixed` | `ImmersiveSpace` | Unbounded 3D content in the person's room | ARKit data, hand tracking |
| Immersive space, `.progressive` or `.full` | `ImmersiveSpace` | Environments that replace the surroundings | ARKit data, hand tracking |

Windows and volumes share the room with other apps (the Shared Space). Opening an immersive space hides other apps (a Full Space). ARKit data such as hand skeletons, planes and the scene mesh arrives only while an immersive space is open, because that is the point where the person has agreed to give one app their surroundings. Apple's guidance is to launch in a window or volume, or in `.mixed`, and let the person choose to go further.

## Read the reference that matches the work

Read only the files the task needs. Each is self-contained.

| Task | Read |
|---|---|
| Declaring scenes, opening and placing windows, volumes, immersive spaces, restoration, launch | [references/scenes.md](references/scenes.md) |
| Ornaments, glass, hover effects, Look to Scroll, depth and 3D layout, `Model3D`, `manipulable` | [references/spatial-ui.md](references/spatial-ui.md) |
| `RealityView`, entities, components, systems, gestures on entities, attachments, materials, Reality Composer Pro, physics, performance | [references/realitykit.md](references/realitykit.md) |
| `ARKitSession`, hand tracking, anchors, scene mesh, object tracking, spatial accessories, game controllers, permissions | [references/arkit-and-input.md](references/arkit-and-input.md) |
| Design decisions: sizes, spacing, type, depth, comfort, motion, immersion | [references/design.md](references/design.md) |
| Porting from iOS or iPadOS, build errors, simulator limits, App Store submission | [references/porting-and-release.md](references/porting-and-release.md) |
| Whether an API exists on a given visionOS version, or what replaced a deprecated one | [references/whats-new.md](references/whats-new.md) |
| Reviewing or auditing existing visionOS code | [references/review-checklist.md](references/review-checklist.md) |

## Check any API you are not sure of

The scripts sit beside this file; resolve `scripts/` and `references/` relative to this file's folder, wherever the skill is installed. They need Xcode with the visionOS SDK.

`scripts/sdk-lookup.sh` searches the Swift interfaces of the installed visionOS SDK and prints each matching declaration with its availability. It takes about a second.

```bash
scripts/sdk-lookup.sh 'func defaultLaunchBehavior'
```

```bash
scripts/sdk-lookup.sh 'struct ManipulationComponent' 3
```

Use it before writing a call you have not seen in these references, and whenever a build fails with "has no member" or "cannot find in scope". A line reading `@available(visionOS, unavailable)` means the API exists on other platforms only. No match means the symbol is not in this SDK. This check is cheap and a hallucinated modifier costs a failed build, so prefer checking to guessing.

`scripts/typecheck.sh` compiles Swift files against the visionOS SDK with no Xcode project, which is the quickest proof that a snippet or a single file is right:

```bash
scripts/typecheck.sh Sources/GardenSpace.swift
```

```bash
XROS_DEPLOYMENT_TARGET=2.0 scripts/typecheck.sh Sources/GardenSpace.swift
```

The second form reports every call that needs an `#available` check for that minimum version. It checks files in isolation, so a file that depends on other project types needs those files passed too, or a real `xcodebuild`.

## Rules that prevent the usual failures

These account for most visionOS bugs. Each has a reason; knowing it lets you handle the cases this list does not name.

- **An entity that should respond to a tap, drag or look needs both `InputTargetComponent` and `CollisionComponent`.** The system finds the target by casting against collision shapes, so an entity without a shape is invisible to input. This is the first thing to check when a gesture never fires. `ManipulationComponent.configureEntity(_:)` adds both for you.
- **Load 3D assets with the async initialisers** (`try await Entity(named:in:)`). The synchronous ones block the main actor and stall the frame.
- **Do not write to observed entity state inside a `RealityView` `update` closure.** From visionOS 26, reading `entity.observable` registers a SwiftUI dependency, so writing there re-runs the body and loops. Mutate in gesture handlers or a `System`.
- **Hover effects cannot run your code.** The system draws them outside your process so that an app never learns where someone is looking. Anything that must happen needs a tap.
- **ARKit data needs an open immersive space and the right `Info.plist` usage string**, and the person can refuse or revoke it. Always keep a path that works without it.
- **Size volumes in metres and windows in points.** Volumes keep a fixed physical size; windows scale with distance so they look the same size from anywhere.
- **Opt transient scenes out of restoration.** From visionOS 26 the system restores windows and volumes and can lock them to a room. A tool palette or login window that reappears alone on relaunch is a bug: use `.restorationBehavior(.disabled)` and `.defaultLaunchBehavior(.suppressed)`.
- **Keep the standard glass window background**, and put controls for a window in an ornament or toolbar. Opaque windows block the room and feel heavy.
- **Stay near Apple's rendering guidance**: about 250 draw calls and 250,000 triangles in the Shared Space, 500 and 500,000 in a Full Space. These are guidelines, and the headset renders at up to 120 Hz in two eyes, so overruns show up as discomfort.
- **Do not fix content to the person's head.** Anchor it in the room or to a window. Head-locked content makes people feel confined.

## Build, then say what was and was not checked

Build for the simulator to prove the code compiles:

```bash
xcodebuild -scheme <Scheme> -destination 'platform=visionOS Simulator,name=Apple Vision Pro' build
```

Trust `xcodebuild` over editor diagnostics when they disagree. The simulator cannot show everything, so do not report these as verified from a simulator run: gaze-driven hover effects, hand tracking and custom hand gestures, world sensing against a real room, object and accessory tracking, breakthrough effects, Gaussian splats, and real performance or thermal behaviour. Name what still needs a device when you hand the work back.

## When reviewing code

Follow [references/review-checklist.md](references/review-checklist.md) and report each finding with its file and line, what will go wrong for the person using the app, and the corrected code. Lead with the problems that break input, crash, or fail App Review, and leave style for last.
