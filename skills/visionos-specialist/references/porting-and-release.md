# Porting to visionOS, testing and App Store release

From Apple's "Determining whether to bring your app to visionOS", "Making your existing app compatible with visionOS", the visionOS submission page, the App Store upcoming-requirements page and the visionOS 26 and 27 release notes, read on 2026-12-24. Release requirements change; recheck the linked pages before a submission.

## Contents

1. Compatible app or native app
2. What a compatible app cannot do
3. Moving to a native target
4. Build errors you will meet
5. Changes in the visionOS 26 and 27 SDKs that break existing code
6. Simulator or device
7. App Store submission

## 1. Compatible app or native app

| | Compatible | Native |
|---|---|---|
| Built with | iOS SDK | visionOS SDK |
| How to get it | Automatic: the "Designed for iPad" destination | Add Apple Vision as a supported destination |
| Looks like | The iPad app in a window | The system's glass, ornaments and hover |
| Volumes, immersive spaces, 3D RealityKit content | No | Yes |
| App Store | Published automatically with existing metadata, unless you opt out | Its own build and visionOS metadata |

A compatible app is the fast route and often good enough for content apps. Go native when the app benefits from depth, 3D content or immersion, or when it should feel like it belongs on the platform.

## 2. What a compatible app cannot do

Unavailable to an iPad or iPhone app running on visionOS:

- Core Motion, barometer and magnetometer data
- Location services other than the standard service
- HealthKit data
- Photo and video capture, and camera features such as autofocus and flash. The front camera path returns the person's Persona, and Continuity Camera works.
- Background modes for location, external accessories and Bluetooth peripherals
- App Clips, keyboard extensions, Messages extensions, photo-editing extensions, device activity monitors, and SMS and call-reporting extensions. Apple's page also lists widgets; visionOS 26 added widgets for native apps, so check that item against current documentation.

Behaviour to audit:

- `UIStatusBarManager.statusBarFrame` is zero. Use safe areas.
- `UIScreen` values are placeholders in a compatible app and should not drive layout. In a native target `UIScreen` does not exist at all (section 4). Read size from the view, the window scene or `GeometryReader`.
- The system shows a rotation control only when `UISupportedInterfaceOrientations` is present.
- Windows of background apps stay visible. Do not assume a backgrounded app is hidden.
- At most two simultaneous touches.
- Custom tappable views need `.contentShape(.hoverEffect, .rect(cornerRadius: 12)).hoverEffect()` to feel alive.

Check for capabilities at run time and degrade gracefully. Do not assume hardware from the device type.

## 3. Moving to a native target

1. Add Apple Vision to the target's supported destinations and build. Fix errors (section 4).
2. Isolate what cannot come across behind `#if os(visionOS)` or `#if !os(visionOS)`, and prefer `#if canImport(...)` for whole frameworks.
3. Replace fixed colours and opaque backgrounds with system materials and semantic styles, so glass and vibrancy work.
4. Move primary navigation to `TabView` and toolbars so they become ornaments.
5. Add hover effects to custom controls and check spacing against the 60-point guidance in [design.md](design.md).
6. Replace layout driven by screen size or orientation with layout driven by the container's size. Windows resize freely.
7. Then consider what depth adds: a volume for a 3D model, an immersive space for an environment.

UIKit apps can keep UIKit. From visionOS 26 they can add SwiftUI volumes and immersive spaces through `UIHostingSceneDelegate`.

## 4. Build errors you will meet

| Error | Cause | Fix |
|---|---|---|
| "Cannot find 'ARView' in scope", `ARSession`, `ARSCNView` | iOS ARKit views do not exist on visionOS | Use `RealityView`, and `ARKitSession` providers for data |
| Missing symbol for an API that only warned on iOS | Symbols deprecated on iOS were removed on visionOS | Move to the replacement API |
| "No such module" for GLKit, AddressBook, AssetsLibrary, iAd, Accounts, NewsstandKit, NotificationCenter | Whole frameworks are absent | Remove or replace |
| `CustomMaterial` unavailable | Metal shader materials are not supported in RealityKit here | Shader Graph in Reality Composer Pro |
| "'glassEffect' is unavailable in visionOS" | iOS Liquid Glass modifier | `glassBackgroundEffect()` |
| "'UIScreen' is unavailable in visionOS" | There is no screen; windows resize freely | `GeometryReader`, `containerRelativeFrame`, or the view's own size |
| A third-party binary fails to link | No visionOS slice in the XCFramework | Get a visionOS build, or exclude the dependency on this platform |

Trust `xcodebuild` over editor diagnostics when they disagree.

## 5. Changes in the visionOS 26 and 27 SDKs that break existing code

**visionOS 27 SDK (Xcode 27):**

- UIKit apps must adopt the scene-based life cycle, or they fail to launch.
- `@State` is now a macro. Assigning in `init` to a `@State` property that also has a default value no longer compiles, the synthesised private memberwise initialiser is gone, and `@State` cannot be combined with other property wrappers or macros.
- On Demand Resources and `NSBundleResourceRequest` are deprecated. Use Background Assets.
- SwiftUI `FileDocument` is deprecated in favour of `ReadableDocument` and `Document`.

**visionOS 26 SDK:**

- Joining `Text` values with `+` is deprecated.
- Confirmation dialogs and action sheets present as popovers anchored to their source view, so put the modifier on the view they should point at.
- `NSEnterpriseMCAMUsageDescription` is replaced by `NSMainCameraUsageDescription`.
- ARKit classification types were renamed; see [arkit-and-input.md](arkit-and-input.md).

## 6. Simulator or device

| The simulator shows | Only a device shows |
|---|---|
| Layout, navigation, windows, volumes and immersive spaces in sample rooms | Gaze and hover effects as the eyes drive them |
| Taps, drags and two-handed gestures emulated with pointer and keyboard | Hand tracking and custom hand gestures |
| RealityKit content, materials, animation | World sensing in a real room, object tracking, accessory tracking |
| Most SwiftUI behaviour | Breakthrough effects, Gaussian splats |
| | Real frame rate, heat and comfort |

```bash
xcrun simctl list devices available | grep -i vision
```

```bash
xcodebuild -scheme <Scheme> -destination 'platform=visionOS Simulator,name=Apple Vision Pro' build
```

Most ARKit providers report `isSupported == false` in the simulator, so guard for that and give previews something to show. Say plainly which parts of a change were not exercised on hardware.

## 7. App Store submission

- **SDK**: since 28 April 2026, uploads must be built with Xcode 26 or later and the visionOS 26 SDK or later. Apple's visionOS submission page still names the visionOS 2 SDK; the upcoming-requirements page is the newer source.
- **Motion information**: App Store Connect requires every visionOS app to declare motion such as quick turns or sudden camera changes. It appears as a badge on the product page.
- **Privacy labels**: visionOS adds two data groups, Surroundings and Body. Declare hand, world-sensing and similar data there.
- **Usage strings**: every ARKit capability used needs its `Info.plist` string, written for the person reading it.
- **Icon**: a layered image, one background layer and one or two layers on top, at 1024 by 1024 px. The system masks it to a circle and adds depth. Keep the layers square and let the system crop.
- **Screenshots**: App Store Connect's specification page lists 3840 by 2160 px for Apple Vision Pro. Confirm on that page before producing final assets.
- **Controllers**: if the game needs one, set `GCRequiresControllerUserInteraction` to get the "Requires Game Controller" badge.
- **Encryption**: set `ITSAppUsesNonExemptEncryption` in `Info.plist` to avoid the missing-compliance hold in TestFlight.
- **Privacy manifest**: include `PrivacyInfo.xcprivacy`, and check that each third-party SDK ships its own.
- **Compatible apps**: published on visionOS automatically; change availability in App Store Connect to opt out.

Sources to recheck: `developer.apple.com/visionos/submit/` and `developer.apple.com/news/upcoming-requirements/`.
