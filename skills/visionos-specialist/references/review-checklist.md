# Reviewing visionOS code

Work through the groups in order. They are sorted by how badly a miss hurts the person using the app: things that do not respond, then crashes and refusals, then discomfort, then polish. Each item names what to search for. Details and fixes are in the reference named at the end of the line.

## Report format

Report each finding like this, most serious first:

```
[severity] path/to/File.swift:LINE — short title
What happens: the effect on the person using the app.
Why: the platform rule behind it.
Fix: the corrected code.
```

Severities: **breaks** (input dead, crash, wrong scene, will not compile for the target), **rejects** (App Review or upload failure), **discomfort** (motion, ergonomics, legibility), **polish**.

Finish with what you could not check from the code alone (anything listed under "Only a device shows" in [porting-and-release.md](porting-and-release.md)), so nobody reads silence as a pass.

## 1. Things that will not respond

- [ ] Every entity targeted by a gesture, hover or manipulation has both `InputTargetComponent` and `CollisionComponent` with a shape, on itself or a descendant. Search: `targetedToAnyEntity`, `targetedToEntity`, `GestureComponent`. → realitykit.md
- [ ] `DragGesture` on entities sets a small `minimumDistance`. → realitykit.md
- [ ] A view that should take game controller input has `.handlesGameControllerEvents(matching:)`. → arkit-and-input.md
- [ ] No logic depends on hover or gaze. Search: `onHover`, `onContinuousHover`, hover closures with side effects. → spatial-ui.md
- [ ] ARKit providers run only after `openImmersiveSpace` returned `.opened`. → arkit-and-input.md
- [ ] Custom components and systems are registered before scenes load. Search: `: Component`, `: System`, `registerComponent`, `registerSystem`. → realitykit.md

## 2. Crashes, hangs and wrong scenes

- [ ] Each ARKit capability used has its `Info.plist` usage string. → arkit-and-input.md
- [ ] `isSupported` is checked before running a provider, and denial has a fallback. → arkit-and-input.md
- [ ] No observed entity state is written in a `RealityView` `update` closure. Search: `.observable` and `update:`. → realitykit.md
- [ ] Assets load with async initialisers. Search: `try Entity.load(`, `Entity.loadModel(`, `try! Entity(`. → realitykit.md
- [ ] The result of `openImmersiveSpace` is switched on, and only one space is open at a time. → scenes.md
- [ ] The launch scene's type matches `UIApplicationPreferredDefaultSceneSessionRole`. → scenes.md
- [ ] Transient and secondary scenes opt out of restoration and launch. Search: `WindowGroup(id:`, `Window(`. → scenes.md
- [ ] APIs newer than the deployment target sit behind `#available`. → whats-new.md
- [ ] No API that is unavailable on visionOS: `glassEffect`, `ARView`, `ARSession`, `CustomMaterial`, `UIScreen`. Run `scripts/typecheck.sh` on the file to find these for certain. → whats-new.md
- [ ] UIKit apps use the scene life cycle (required by the visionOS 27 SDK). → porting-and-release.md
- [ ] `SpatialTrackingSession` with `.world` and `WorldTrackingProvider` are not both running. → realitykit.md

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

- [ ] Built with Xcode 26 or later; motion information and privacy labels (Surroundings, Body) are filled in. → porting-and-release.md
- [ ] `PrivacyInfo.xcprivacy` is present and `ITSAppUsesNonExemptEncryption` is set. → porting-and-release.md
- [ ] The icon is layered. → porting-and-release.md
