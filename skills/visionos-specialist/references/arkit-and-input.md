# ARKit and spatial input on visionOS

Use system gestures first. For custom manipulation, try `.manipulable()` or `ManipulationComponent`. Use `SpatialEventGesture` for simultaneous spatial events. Only request joint data for features that need a skeleton, and provide an alternative to custom gestures.

## 1. Choose the provider, space and permission together

| Feature | Where it works | Info.plist usage key | Authorization |
|---|---|---|---|
| System gestures, built-in manipulation | Shared or Full Space | None | None |
| `AccessoryTrackingProvider`, tracked stylus or controller | Focused app in Shared or Full Space | `NSAccessoryTrackingUsageDescription` | `.accessoryTracking` |
| `HandTrackingProvider`, hand joints | Full Space | `NSHandsTrackingUsageDescription` | `.handTracking` |
| Plane detection, image tracking, scene reconstruction | Full Space | `NSWorldSensingUsageDescription` | `.worldSensing` |
| `WorldTrackingProvider`, device pose and persistent anchors | Full Space | None | None |
| `CameraFrameProvider`, main camera | Shared or Full Space with enterprise access | `NSMainCameraUsageDescription` | `.cameraAccess` |

A mixed immersive space counts as a Full Space. World tracking and world sensing have different permissions. Query each provider's static `requiredAuthorizations`, including when combining capabilities. Explain the benefit in every required usage string. Missing keys can prevent access or terminate the app.

Apps receive gesture events. The system keeps raw gaze private. `VisualFidelityProvider` can validate device fit and a configured field of view. Its `FieldOfViewAnchor` describes the specified boundary, not where someone is looking.

Main camera access requires the `com.apple.developer.arkit.main-camera-access.allow` entitlement and enterprise licence. Check eligibility separately for each enterprise API.

Sources include [ARKit access](https://developer.apple.com/documentation/visionos/setting-up-access-to-arkit-data), [spatial accessories in Shared Space](https://developer.apple.com/videos/play/wwdc2025/289/), [main camera requirements](https://developer.apple.com/documentation/visionos/accessing-the-main-camera) and [visual fidelity](https://developer.apple.com/documentation/arkit/visualfidelityprovider).

## 2. Manage the session

- Check `isSupported` before creating the provider. Bind Full Space providers to the immersive content's lifetime. Use its `.task` or start after a successful open. Accessory tracking can start in a focused volume.
- Request permission at the point of use. On denial keep the standard controls working. Request only what each mode needs and avoid repeating a denied request.
- Pass the full set of active providers to `session.run`. A subsequent call stops omitted providers. Construct fresh providers after a stop. Passing an unsupported, stopped or already-owned provider can throw or assert.
- Consume each provider's updates separately. Monitor `session.events` for authorization changes, pauses and failures. Clear interaction state on tracking loss and stop the session on exit.

See [ARKitSession.run](https://developer.apple.com/documentation/arkit/arkitsession/run(_:)) and the [ARKit provider index](https://developer.apple.com/documentation/arkit/arkit-in-visionos).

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

## 3. Detect a pinch

Own one tracker per immersive scene in `@State`. Call `try await tracker.run()` from a single scene task, handle its errors in the view and fall back to a button. Each run owns fresh session resources. The threshold here is an example to tune on hardware.

```swift
import ARKit
import RealityKit
import SwiftUI

@MainActor
@Observable
final class PinchTracker {
    enum Failure: Error { case unsupported, denied }
    private(set) var pinching: Set<HandAnchor.Chirality> = []

    func run() async throws {
        guard HandTrackingProvider.isSupported else { throw Failure.unsupported }
        let session = ARKitSession()
        let status = await session.requestAuthorization(for: HandTrackingProvider.requiredAuthorizations)
        guard status[.handTracking] == .allowed else { throw Failure.denied }
        try Task.checkCancellation()

        let hands = HandTrackingProvider()
        try await session.run([hands])
        let monitor = Task {
            for await event in session.events {
                switch event {
                case .authorizationChanged(.handTracking, .denied):
                    pinching.removeAll()
                    session.stop()
                    return
                case .dataProviderStateChanged(_, let state, _) where state != .running:
                    pinching.removeAll()
                default: break
                }
            }
        }
        defer {
            monitor.cancel()
            session.stop()
            pinching.removeAll()
        }

        for await update in hands.anchorUpdates {
            try Task.checkCancellation()
            let hand = update.anchor
            guard update.event != .removed, hand.isTracked,
                  let skeleton = hand.handSkeleton else {
                pinching.remove(hand.chirality)
                continue
            }
            let thumb = skeleton.joint(.thumbTip).anchorFromJointTransform.columns.3
            let index = skeleton.joint(.indexFingerTip).anchorFromJointTransform.columns.3
            let active = simd_distance(thumb, index) < 0.02
            guard active != pinching.contains(hand.chirality) else { continue }
            if active {
                pinching.insert(hand.chirality)
            } else {
                pinching.remove(hand.chirality)
            }
        }
    }
}
```

- A rigid hand transform preserves the distance between two fingertips of the same hand. Both homogeneous position columns have w = 1. Compare them directly. To compare hands or place an object in the world, use `hand.originFromAnchorTransform * joint.anchorFromJointTransform`.
- A whole hand can leave tracking. An individual joint's `isTracked` can also become false during ordinary occlusion even when a usable estimate exists. [Apple recommends checking joint confidence](https://developer.apple.com/documentation/arkit/handskeleton/joint/istracked) only for high-accuracy tasks. A fingertip confidence gate can break the pinch itself.
- Use `hands.handAnchors(at:)` for display-time prediction. To attach content without reading joint data, use `AnchorEntity(.hand(...))`. Fade virtual hands when tracking stops.

## 4. World anchors, planes and the scene mesh

- `WorldAnchor` positions persist across launches in the same room. Store the anchor's `id` with your own data and match it up again when `anchorUpdates` delivers it. Call `removeAnchor` for anchors you no longer need; there is a limit.
- `queryDeviceAnchor(atTimestamp: CACurrentMediaTime())` gives the headset pose. Use it to place content in front of the person once, not to lock content to the head.
- Use `PlaneAnchor.surfaceClassification` for detected planes and `RoomAnchor.geometries(classifiedAs:)` to filter room geometry by `SurfaceClassification`. Check the SDK declaration on the specific anchor type.
- Scene mesh anchors become collision shapes with `ShapeResource.generateStaticMesh(from:)`. If you only need the room to collide, `SpatialTrackingSession` with `sceneUnderstanding: [.collision, .physics]` does it without ARKit code.

## 5. `ARKitSession` or `SpatialTrackingSession`

| Use `SpatialTrackingSession` (RealityKit) when | Use `ARKitSession` when |
|---|---|
| You want `AnchorEntity` transforms to be readable | You need raw data: joints, mesh geometry, plane extents over time |
| You want the room in physics and collision | You manage persistent world anchors |
| Less code matters more than control | You need a provider RealityKit does not wrap |

When anchor updates stop, inspect each call to [`ARKitSession.run(_:)`](https://developer.apple.com/documentation/arkit/arkitsession/run(_:)). Running `[world]` and then `[hands]` on the same session stops the world provider. Pass `[world, hands]` together to keep both running. A stopped provider ends updates and does not imply that saved anchors were deleted.

## 6. Object tracking

Train a USDZ model in Create ML and bundle the resulting `.referenceobject` file. For handheld or fast-moving objects, opt in when loading the reference. Higher update rates consume more power.

```swift
func movingObject(at url: URL) async throws -> ReferenceObject {
    var configuration = ReferenceObject.Configuration()
    configuration.highFrameRateTrackingEnabled = true
    return try await ReferenceObject(from: url, configuration: configuration)
}
```

Use `coordinateSpace(correction: .rendered)` for visual alignment and `.none` for the metric pose. Extended training can improve handheld tracking. See [Apple’s object tracking sample](https://developer.apple.com/documentation/visionos/exploring_object_tracking_with_arkit).

## 7. Spatial accessories and game controllers

Opt the receiving view into gamepad events with `.handlesGameControllerEvents(matching: .gamepad)`. Otherwise input can drive the system interface. Use `GCRequiresControllerUserInteraction` only for a game that requires a controller.

For PlayStation VR2 Sense or Logitech Muse, add Game Controller → Spatial Gamepad and the accessory usage string. Discover `GCController` and `GCStylus`, including connection and disconnection events. Confirm the product category supports tracking. Select the appropriate named location on the device instead of assuming the first location represents the tip.

For a visual marker that should attach when a stylus connects, use [deferred accessory anchoring](https://developer.apple.com/documentation/realitykit/anchoringcomponent/accessoryanchoringsource/init(type:location:)). The source requests the tip. An unsupported location falls back to the device origin, so verify the reported location before making precision measurements.

```swift
@MainActor
func stylusMarker() -> AnchorEntity {
    let source = AnchoringComponent.AccessoryAnchoringSource(type: .stylus, location: "tip")
    return AnchorEntity(.accessory(from: source, location: .origin), trackingMode: .continuous)
}
```

- Use `.continuous` for accuracy or `.predicted` for lower rendering latency. Prediction can overshoot sudden motion. Pause interactions on focus loss.
- For readable RealityKit poses, run `SpatialTrackingSession` with `.accessory`. For direct ARKit updates, use `AccessoryTrackingProvider` and `try await provider.updateAccessories(accessories)` when devices change.
- For custom accessories, check the [WWDC26 visionOS guide](https://developer.apple.com/wwdc26/guides/visionos/) and the accessory description file requirements.
