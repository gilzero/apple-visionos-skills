# Build, test and release a native visionOS app

## 1. Verify the native target

1. Check the Apple Vision destination and deployment target in the project, generator or package. Use Swift 6 language mode. The [skill baseline](../SKILL.md) was verified with Xcode 27.3.
2. Confirm binary dependencies provide slices for each build destination. Device and simulator builds use distinct slices.
3. Check the [scene configuration](scenes.md) and generated Info.plist. For authorization failures, match the active [ARKit providers](arkit-and-input.md) to the app's purpose strings and entitlements.
4. Check availability in the selected SDK. When importing both SwiftUI and RealityKit, qualify ambiguous names such as `SwiftUI.Scene` and `RealityKit.Scene`.

Build from the app directory with its actual scheme. Use the generic destination for a compile check. To run or test, choose an installed simulator by ID.

```bash
xcodebuild -scheme Garden -destination 'generic/platform=visionOS Simulator' build
xcrun simctl list devices available
```

An app build checks linked packages, generated code and bundled resources that standalone Swift compilation misses. Inspect [Apple’s platform release notes](https://developer.apple.com/documentation/visionos-release-notes/) when diagnosing a behaviour change.

## 2. Test in Simulator and on Apple Vision Pro

| The simulator shows | Only a device shows |
|---|---|
| Layout, navigation, windows, volumes and immersive spaces in sample rooms | Gaze and hover effects as the eyes drive them |
| Taps, drags and two-handed gestures emulated with pointer and keyboard | Hand tracking and custom hand gestures |
| RealityKit content, materials, animation | World sensing in a real room, object tracking, accessory tracking |
| Most SwiftUI behaviour | Breakthrough effects, Gaussian splats |
| | Real frame rate, heat and comfort |

Check each provider’s `isSupported` at runtime. Keep the interface usable when tracking is unavailable. Record which behaviours still need [testing on a physical device](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices).

## 3. App Store submission

- **Build.** Check the archive's Xcode and SDK versions against [Apple’s current upload requirements](https://developer.apple.com/support/upcoming-requirements/) before each submission. The app's deployment target controls which devices can install it.
- **Motion.** Complete [app motion information](https://developer.apple.com/help/app-store-connect/manage-app-information/set-the-app-motion-information-for-apple-vision-pro) for every visionOS app. High-motion experiences such as sudden turns or abrupt camera changes can trigger a product page badge.
- **Privacy labels.** Audit data collected by the app and its partners. Map collected environment data to Surroundings and collected hand or head data to Body as appropriate. Data processed solely on-device requires no collection disclosure. Assess derived data sent off-device separately using [Apple's definition of collection](https://developer.apple.com/app-store/app-privacy-details/).
- **Usage strings.** Match each provider to its required authorization and purpose string, even for on-device processing. World tracking alone requires neither. See the [provider matrix](arkit-and-input.md).
- **Privacy manifests.** Include `PrivacyInfo.xcprivacy` and audit the actual data and required-reason APIs. Verify each SDK against [Apple's manifest rules](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files) and [required SDK list](https://developer.apple.com/support/third-party-SDK-requirements/).
- **Export compliance.** Set [`ITSAppUsesNonExemptEncryption`](https://developer.apple.com/documentation/bundleresources/information-property-list/itsappusesnonexemptencryption) based on the app and linked libraries. Use `false` only for exempt or absent encryption.
- **Product page.** Supply a square 1024 × 1024 px layered icon with one background and one or two foreground layers. The system masks it to a circle. Verify the [screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) before exporting the 3840 × 2160 px Vision Pro assets.
- **Controllers.** Declare `GCRequiresControllerUserInteraction` for games that require a controller. Check [visionOS submission guidance](https://developer.apple.com/visionos/submit/) for controller badge details.
