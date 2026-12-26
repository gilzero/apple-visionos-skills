# Reviewing visionOS code

Prioritise findings by user impact. Use the linked references for fixes and validation.

## Report format

Report each finding like this, most serious first:

```
[severity] path/to/File.swift:LINE — short title
What happens: the effect on the person using the app.
Why: the platform rule behind it.
Fix: the corrected code.
```

Severities: **breaks** (input dead, crash, wrong scene, will not compile for the target), **rejects** (App Review or upload failure), **discomfort** (motion, ergonomics, legibility), **polish**.

Finish with what compiled, what ran and what still needs [a physical device](build-and-release.md).

## 1. Things that will not respond

- [ ] An enabled `InputTargetComponent` covers each interactive entity. Collision shapes on the target or its descendants match the model in local space, including offsets, scale and rotation. Search: `targetedToAnyEntity`, `targetedToEntity`, `GestureComponent`. → realitykit.md
- [ ] Entity drags respond at the intended distance without stealing taps. Check the gesture threshold, coordinate conversion and initial grab offset. → realitykit.md
- [ ] A view that should take game controller input has `.handlesGameControllerEvents(matching:)`. → arkit-and-input.md
- [ ] No logic depends on hover or gaze. Search: `onHover`, `onContinuousHover`, hover closures with side effects. → spatial-ui.md
- [ ] Hand and world tracking run in a Full Space. Allow focused accessory tracking and entitled main camera access in Shared Space. Clear per-hand state on removal, loss or interruption. → arkit-and-input.md
- [ ] Custom components and systems are registered before scenes load. Search: `: Component`, `: System`, `registerComponent`, `registerSystem`. → realitykit.md

## 2. Crashes, hangs and wrong scenes

- [ ] Each provider requiring authorization has its matching purpose string. World tracking alone needs none. → arkit-and-input.md
- [ ] `isSupported` is checked before running a provider, and denial has a fallback. → arkit-and-input.md
- [ ] No `RealityView` update feeds changes back into its own observed inputs. Check captures of state assigned in `make`. Search: `.observable` and `update:`. → realitykit.md
- [ ] Assets load asynchronously. Failure leaves the view in a usable state. → realitykit.md
- [ ] The app handles all `openImmersiveSpace` outcomes, blocks overlapping transitions and resets on external dismissal. → scenes.md
- [ ] Multi-scene apps enable `UIApplicationSupportsMultipleScenes` inside `UIApplicationSceneManifest`. The launch scene matches `UIApplicationPreferredDefaultSceneSessionRole`. → scenes.md
- [ ] Transient scenes opt out of restoration and launch. Check whether each secondary scene should persist. Search: `WindowGroup(id:`, `Window(`. → scenes.md
- [ ] Build the native target with its declared deployment target. Verify SDK availability and remove redundant version checks. → build-and-release.md
- [ ] Every call to `ARKitSession.run` includes all providers that must stay active. Recreate stopped providers before starting again. → arkit-and-input.md

## 3. Comfort and ergonomics

- [ ] Nothing is locked to the head. Search: `.head`, `queryDeviceAnchor` used every frame to position content. → design.md
- [ ] The app launches in a window, volume or `.mixed`, with a visible control to enter and leave immersion. → design.md
- [ ] `.progressive` or `.full` is not used where people need to walk more than about 1.5 m. → scenes.md
- [ ] No sustained oscillation, world rotation or large motion at the edges of view. Search: `repeatForever`, continuous rotation of root entities. → design.md
- [ ] Interactive elements have 60 points of space and are not crowded. → design.md
- [ ] Sustained reading content sits about a metre or more away. → design.md

## 4. Looks and legibility

- [ ] Windows keep their glass; no opaque full-window backgrounds. Search: `.background(Color.`, `.background(.black)`. → spatial-ui.md
- [ ] Custom interactive views have `.hoverEffect()` and a rounded `.contentShape(.hoverEffect, ...)`. → spatial-ui.md
- [ ] Window controls live in ornaments, toolbars or tab bars. → spatial-ui.md
- [ ] Text is at least 12 pt, uses semantic styles, has no depth, and labels in space billboard. → design.md
- [ ] Volumes are sized with a unit (`in: .meters`). → scenes.md
- [ ] Stacks that mix 2D and 3D content set a depth alignment. → spatial-ui.md

## 5. Performance

- [ ] Draw calls and triangles are near Apple's guidance for the space in use. → realitykit.md
- [ ] Entities and attachments are created once and toggled, not rebuilt each frame. Search inside `update:` closures and `System.update`. → realitykit.md
- [ ] Collision shapes are simple; `generateCollisionShapes` is not used where a box or sphere fits. → realitykit.md
- [ ] Large or transparent surfaces avoid `PhysicallyBasedMaterial`. → realitykit.md
- [ ] Systems return early when there is nothing to do. → realitykit.md

## 6. Release

- [ ] Confirm the archive meets current upload requirements. Complete app motion information. → build-and-release.md
- [ ] Verify privacy labels against collection by the app and partners. On-device tracking alone requires no Surroundings or Body disclosure. → build-and-release.md
- [ ] Check `PrivacyInfo.xcprivacy`, applicable SDK manifests and the accuracy of `ITSAppUsesNonExemptEncryption`. → build-and-release.md
- [ ] The icon is layered. → build-and-release.md
