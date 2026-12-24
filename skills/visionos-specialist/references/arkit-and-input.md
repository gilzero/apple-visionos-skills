# ARKit, hand tracking and input on visionOS

Signatures checked against the visionOS 27.3 SDK. Behaviour from Apple's "Setting up access to ARKit data", "Adopting best practices for privacy and user preferences", the ARKit in visionOS index, WWDC24 session 10094, WWDC25 session 289, WWDC26 session 283 and the visionOS 26 release notes.

ARKit on visionOS shares a name with ARKit on iOS and almost nothing else. There is no `ARSession`, `ARView`, `ARSCNView` or `ARWorldTrackingConfiguration`. Code written for iPhone will not compile, and visionOS cannot show a window that contains an ARKit view.

## Contents

1. Choose the lightest input that works
2. What an app can and cannot sense
3. Permissions
4. `ARKitSession` and data providers
5. Hand tracking
6. World anchors, planes and the scene mesh
7. `ARKitSession` or `SpatialTrackingSession`
8. Object tracking
9. Spatial accessories and game controllers
10. Renamed and deprecated ARKit API

## 1. Choose the lightest input that works

| Level | API | Works in | Needs permission |
|---|---|---|---|
| System gestures: tap, long press, drag, magnify, rotate | SwiftUI gestures, `.targetedToAnyEntity()` | Everywhere | No |
| Built-in manipulation | `.manipulable()`, `ManipulationComponent` | Everywhere | No |
| Raw touches from both hands | `SpatialEventGesture` | Everywhere | No |
| Hand skeleton, custom gestures | `HandTrackingProvider` | Immersive space only | Yes |
| Tracked controller or stylus | Game Controller plus `.accessory` anchors | Everywhere | Yes |

Start at the top. System gestures work with eyes and a pinch, with direct touch, with a trackpad and with accessibility features, all for free. Custom hand gestures exclude people who cannot make them and need a Full Space, so Apple advises using them sparingly and always offering another way.

The system reports at most two simultaneous touches, one for each hand. Recognisers that need three or more must be redesigned.

## 2. What an app can and cannot sense

| Data | Available to apps |
|---|---|
| Where the person is looking | Never. The app learns only that a tap happened |
| Raw camera frames | Only with an enterprise entitlement (below) |
| Hand joints | In an immersive space, with permission |
| Planes, scene mesh, images, rooms | In an immersive space, with permission |
| Device pose, world anchors | In an immersive space, no permission |
| The person's field of view | Never |

Design around these limits. Features such as "select what I am looking at without pinching" or "record what the user sees" are not possible in an App Store app.

Main camera access needs the `com.apple.developer.arkit.main-camera-access.allow` entitlement, `NSMainCameraUsageDescription` and an enterprise licence file. Apple documents it as part of the enterprise APIs.

## 3. Permissions

| Feature | `Info.plist` key | Authorization type |
|---|---|---|
| Hand tracking | `NSHandsTrackingUsageDescription` | `.handTracking` |
| Plane detection, scene reconstruction, image tracking, surface classification | `NSWorldSensingUsageDescription` | `.worldSensing` |
| Spatial accessory tracking | `NSAccessoryTrackingUsageDescription` | `.accessoryTracking` |
| Main camera (enterprise) | `NSMainCameraUsageDescription` | `.cameraAccess` |
| World tracking: device pose, world anchors | none | none |

For any other provider, ask it: every provider has a static `requiredAuthorizations`.

Without the usage string the request cannot succeed, and the system may terminate the app. The person can refuse, and can revoke later in Settings, so handle `.denied` with a working fallback and do not ask again in a loop. Write usage strings that say what the feature does for the person.

## 4. `ARKitSession` and data providers

Each capability is a separate provider. Run the ones you need on one session, after the immersive space is open.

```swift
@MainActor
final class TrackingModel {
    private let session = ARKitSession()
    private let hands = HandTrackingProvider()
    private let planes = PlaneDetectionProvider(alignments: [.horizontal])

    func start() async {
        guard HandTrackingProvider.isSupported, PlaneDetectionProvider.isSupported else { return }

        let needed = HandTrackingProvider.requiredAuthorizations + PlaneDetectionProvider.requiredAuthorizations
        let status = await session.requestAuthorization(for: needed)
        guard status.values.allSatisfy({ $0 == .allowed }) else { return }

        do {
            try await session.run([hands, planes])
        } catch {
            logger.error("ARKit session failed: \(error)")
        }
    }
}
```

- Check `isSupported` first. Most providers are unsupported in the simulator, and calling `run` with one throws.
- Call `run` only after `openImmersiveSpace` returns `.opened`. Earlier, no data arrives.
- Watch `session.events` for `.authorizationChanged` and `.dataProviderStateChanged`, and stop depending on a provider that stops. From visionOS 26 providers change state individually, so the second event fires more often.
- Read updates from each provider's `anchorUpdates` async sequence in its own task.

| Provider | Gives you |
|---|---|
| `WorldTrackingProvider` | Device pose, persistent world anchors |
| `HandTrackingProvider` | Both hand skeletons |
| `PlaneDetectionProvider` | Horizontal and vertical surfaces with classification |
| `SceneReconstructionProvider` | Mesh of the room |
| `ImageTrackingProvider` | Known 2D images |
| `ObjectTrackingProvider` | Known 3D objects from trained reference files |
| `RoomTrackingProvider` | The current room's boundaries |
| `AccessoryTrackingProvider` | Tracked controllers and styli |
| `BarcodeDetectionProvider`, `CameraFrameProvider`, `CameraRegionProvider` | Enterprise camera features |
| `EnvironmentLightEstimationProvider`, `StereoPropertiesProvider`, `SharedCoordinateSpaceProvider`, `VisualFidelityProvider` | Lighting, optics, shared spaces between nearby people, display fit |

## 5. Hand tracking

```swift
for await update in hands.anchorUpdates {
    let anchor = update.anchor
    guard let skeleton = anchor.handSkeleton else { continue }

    let thumb = skeleton.joint(.thumbTip)
    let index = skeleton.joint(.indexFingerTip)
    let thumbInWorld = anchor.originFromAnchorTransform * thumb.anchorFromJointTransform
    let indexInWorld = anchor.originFromAnchorTransform * index.anchorFromJointTransform
    let distance = simd_distance(thumbInWorld.columns.3.xyz, indexInWorld.columns.3.xyz)
    isPinching[anchor.chirality] = distance < 0.02
}
```

(`xyz` is a small extension that drops the w component; simd has no built-in one.)

- A joint's world transform is `originFromAnchorTransform * anchorFromJointTransform`. Forgetting the first factor gives positions relative to the wrist. Distances between joints of the same hand come out the same either way; the factor matters when comparing across hands or against world content.
- From visionOS 26, `joint.isTracked` is stricter and can be `false` in poor light or when a finger is hidden, while ARKit still supplies a plausible transform. Apple advises checking it only when you need high accuracy. Gating a custom gesture on it makes the gesture drop out whenever one finger covers another.
- For per-frame rendering, `hands.handAnchors(at:)` returns poses predicted for a display time, which reduces lag.
- To attach content to a hand without reading joints, use `AnchorEntity(.hand(...))` instead. It needs no permission.
- If you replace the person's hands with virtual ones and tracking stops, fade the virtual hands out so the real ones show.

## 6. World anchors, planes and the scene mesh

- `WorldAnchor` positions persist across launches in the same room. Store the anchor's `id` with your own data and match it up again when `anchorUpdates` delivers it. Call `removeAnchor` for anchors you no longer need; there is a limit.
- `queryDeviceAnchor(atTimestamp: CACurrentMediaTime())` gives the headset pose. Use it to place content in front of the person once, not to lock content to the head.
- Scene mesh anchors become collision shapes with `ShapeResource.generateStaticMesh(from:)`. If you only need the room to collide, `SpatialTrackingSession` with `sceneUnderstanding: [.collision, .physics]` does it without ARKit code.

## 7. `ARKitSession` or `SpatialTrackingSession`

| Use `SpatialTrackingSession` (RealityKit) when | Use `ARKitSession` when |
|---|---|
| You want `AnchorEntity` transforms to be readable | You need raw data: joints, mesh geometry, plane extents over time |
| You want the room in physics and collision | You manage persistent world anchors |
| Less code matters more than control | You need a provider RealityKit does not wrap |

Do not run both for world tracking at once: a report on the visionOS 27 beta, answered by an Apple engineer, says world anchors get removed.

## 8. Object tracking

- Reference objects are trained in Create ML from a USDZ model and bundled as `.referenceobject` files (visionOS 2).
- visionOS 27 tracks objects in motion, including handheld ones. Enable it per object before starting the session:

```swift
var configuration = ReferenceObject.Configuration()
configuration.highFrameRateTrackingEnabled = true
let object = try await ReferenceObject(from: url, configuration: configuration)
```

- It is a runtime setting, so existing reference objects work. The new "extended" Create ML training mode improves handheld tracking and takes much longer to train.
- `coordinateSpace(correction: .rendered)` gives a pose adjusted so virtual content lines up visually with the object; `.none` gives the uncorrected metric pose for measuring.
- `ObjectTrackingProvider.TrackingConfiguration`'s `movingObjectTrackingRate` and `stationaryObjectTrackingRate` are deprecated in 27 in favour of the setting above.

## 9. Spatial accessories and game controllers

**Game controllers** (Xbox, DualSense and others) work in every space through the Game Controller framework. From visionOS 2 the view that should receive input must opt in:

```swift
RealityView { content in ... }
    .handlesGameControllerEvents(matching: .gamepad)
```

Without it, controller input drives the system interface. If the game cannot be played without a controller, declare `GCRequiresControllerUserInteraction` in `Info.plist`, which adds a badge to the App Store page.

**Tracked accessories** (visionOS 26): PlayStation VR2 Sense controllers and Logitech Muse. They work in the Shared Space as well as in immersive spaces.

1. Add the Game Controller capability with the Spatial Gamepad profile (`GCSupportedGameControllers` with a `SpatialGamepad` entry) and `NSAccessoryTrackingUsageDescription`.
2. Discover devices with `GCController` and `GCStylus`. Check `productCategory` for a spatial controller or stylus first, because not every controller supports tracking.
3. Anchor content with RealityKit, or read poses with ARKit:

```swift
let source = try await AnchoringComponent.AccessoryAnchoringSource(device: controller)
guard let grip = source.accessoryLocations.first else { return }
let anchor = AnchorEntity(.accessory(from: source, location: grip), trackingMode: .predicted)
```

- `.predicted` has less lag and can overshoot on jerky motion. `.continuous` is more accurate and slightly behind.
- Only the focused, authorised app receives accessory motion.
- With `AccessoryTrackingProvider`, connecting or disconnecting a device used to mean running the session again. visionOS 27 adds `updateAccessories(_:)` to swap them in place.
- visionOS 27 supports custom third-party accessories, registered through an accessory description file declared as a type in `Info.plist`.

## 10. Renamed and deprecated ARKit API

| Old | Replacement | Since |
|---|---|---|
| `PlaneAnchor.classification`, `PlaneAnchor.Classification` | `surfaceClassification`, `SurfaceClassification` | 26 |
| `MeshAnchor.MeshClassification`, `geometries(of:)` | `SurfaceClassification`, `geometries(classifiedAs:)` | 26 |
| Camera frame sample `pixelBuffer` | `buffer` | 26 |
| `NSEnterpriseMCAMUsageDescription` | `NSMainCameraUsageDescription` | 26 |
| `movingObjectTrackingRate`, `stationaryObjectTrackingRate` | `ReferenceObject.Configuration.highFrameRateTrackingEnabled` | 27 |
