# API availability by visionOS version

Read from the availability annotations in the visionOS 27.3 SDK on 2026-12-24. Use this to decide whether a call needs an availability check for the project's deployment target, and to find what replaced something. For anything not listed, run `scripts/sdk-lookup.sh '<name>'`.

visionOS version numbers jumped from 2 to 26 in 2025, in line with Apple's other platforms. There is no visionOS 3 through 25.

```swift
if #available(visionOS 26.0, *) {
    entity.components.set(GestureComponent(tap))
} else {
    // targeted gesture on the RealityView
}
```

## Contents

1. Not available on visionOS at all
2. visionOS 27
3. visionOS 26
4. visionOS 2
5. Deprecated or renamed

## 1. Not available on visionOS at all

| API | Use instead |
|---|---|
| `glassEffect(_:in:)`, `GlassEffectContainer` (iOS 26 Liquid Glass) | `glassBackgroundEffect(displayMode:)` |
| `ARView`, `ARSCNView`, `ARSession`, `ARConfiguration` | `RealityView`, `ARKitSession` with data providers |
| RealityKit `CustomMaterial` | `ShaderGraphMaterial` |
| `UIScreen` (the whole class, in a native target) | `GeometryReader`, `containerRelativeFrame`, the view's size |
| GLKit, AddressBook, AssetsLibrary, iAd, Accounts, NewsstandKit | Current replacements, or none |

## 2. visionOS 27

**RealityKit**

| Area | API |
|---|---|
| Soft shadows | `SpotLightComponent.Shadow.lightSize`, `.quality` (`.low`, `.medium`, `.high`) |
| Acoustics | `ReverbMeshResource`, `Reverb.simulated(mesh:materials:)` |
| Gaussian splats | `GaussianSplatResource`, `GaussianSplatComponent` |
| Navigation | `NavigationMeshResource`, `NavigationMeshComponent`, `NavigationComponent`, `NavigationController` |
| Level of detail | `LevelOfDetailComponent` |
| Behaviour and animation graphs | `BehaviorTreeComponent`, `BehaviorTreeResource`, `AnimationGraphComponent`, `AnimationGraphResource` |
| Mesh deformation | `MeshDeformerComponent`, `SkinningDeformer`, `BlendShapeDeformer`, `SubdivisionSurfaceDeformer` |
| Rendering | `BloomComponent`, `ToneMappingComponent`, `PhysicallyBasedDecalComponent`, `ClippingComponent`, `RenderLayerComponent`, `OcclusionCullingComponent` |
| Baked light | `LightmapComponent`, `LightmapResource`, `DiffuseLightProbeGroupComponent` |

**ARKit**

- `ReferenceObject.Configuration` with `highFrameRateTrackingEnabled`, for tracking moving and handheld objects
- `coordinateSpace(correction:)` on tracked anchors, with `.rendered` and `.none`
- `AccessoryTrackingProvider.updateAccessories(_:)`
- Custom third-party spatial accessories

**SwiftUI** (all platforms, including visionOS)

- `reorderable()`, `reorderContainer(for:...)`, `reorderDestination(for:...)`
- `ToolbarOverflowMenu`, `toolbarOverflowMenu { }`, `ToolbarItemVisibilityPriority`, `.topBarPinnedTrailing`
- `Document`, `ReadableDocument`, `WritableDocument`, replacing `FileDocument`
- `CrossFadeNavigationTransition`, `TabsPickerStyle`
- `@State` implemented as a macro (see [porting-and-release.md](porting-and-release.md))

**Tools**: Reality Composer Pro 3, with Animation Graph, Behavior Tree, Script Graph, Compute Graph and on-device live preview.

## 3. visionOS 26

**Scenes**

| API | Purpose |
|---|---|
| `.defaultLaunchBehavior(_:)` | Which scene shows at launch |
| `.restorationBehavior(.disabled)` | Opt a scene out of restoration |
| `@Environment(\.surfaceSnappingInfo)` | Whether a window or volume is snapped to a surface |
| `.preferredWindowClippingMargins(_:_:)`, `\.windowClippingMargins` | Draw outside a volume's bounds |
| `.presentationBreakthroughEffect(_:)`, `.breakthroughEffect(_:)` | Show UI through 3D content |
| `.progressive(aspectRatio:)`, `ProgressiveImmersionAspectRatio` | Portrait progressive immersion |
| `.immersiveEnvironmentBehavior(_:)` | Coexist with a system environment |
| `.onWorldRecenter(action:)` | React to recentring |
| `RemoteImmersiveSpace`, `CompositorContent` | Render from a Mac |
| `UIHostingSceneDelegate` | SwiftUI scenes in a UIKit app |
| `OrnamentAttachmentAnchor.parent(_:)` | Ornament relative to a view |

**Layout and interaction**

| API | Purpose |
|---|---|
| `Layout.depthAlignment(_:)` | Align stack children in depth |
| `.rotation3DLayout(_:axis:)` | Rotation that affects layout |
| `SpatialContainer`, `.spatialOverlay(alignment:content:)` | Views sharing one 3D space |
| `.scaledToFit3D()` | Fit a model in three dimensions |
| `.manipulable(...)` | Move, rotate and scale a view by hand |
| `ScrollInputKind.look` | Look to Scroll |
| `Model3DAsset` | Preload a model and play its animations |

**RealityKit**

| API | Purpose |
|---|---|
| `Entity.observable` | Observe entity state from SwiftUI |
| `ViewAttachmentComponent(rootView:)` | SwiftUI view on an entity |
| `GestureComponent` | SwiftUI gesture on an entity |
| `PresentationComponent` | Popover from an entity |
| `ManipulationComponent`, `ManipulationEvents` | Pick up and move entities |
| `Entity.animate(_:body:completion:)`, `content.animate` | Animate component changes |
| `.realityViewLayoutBehavior(_:)` | How a `RealityView` sizes |
| `SpatialTrackingSession.Configuration(tracking:sceneUnderstanding:)` | Room mesh in physics and collision |
| `AnchorStateEvents`, `ARKitAnchorComponent` | Read ARKit anchors from RealityKit |
| `AnchoringComponent.Target.accessory(from:location:)` | Anchor to a tracked accessory |
| `EnvironmentBlendingComponent` | Occlusion by static real objects |
| `MeshInstancesComponent`, `LowLevelInstanceData` | Instanced drawing |
| `ImagePresentationComponent` | 2D, spatial photos and spatial scenes |

**ARKit**: `AccessoryTrackingProvider`, `SurfaceClassification`, stricter `HandSkeleton.Joint.isTracked`, `CameraFrameProvider` outside immersive spaces for enterprise apps.

## 4. visionOS 2

Useful to know as the floor for many projects: `.defaultWindowPlacement(_:)`, `.defaultWorldScaling(_:)`, `.volumeWorldAlignment(_:)`, `.onVolumeViewpointChange`, `.supportedVolumeViewpoints(_:)`, `pushWindow`, `.handlesGameControllerEvents(matching:)`, `SpatialTrackingSession`, `ObjectTrackingProvider`, `RoomTrackingProvider`, custom `.hoverEffect { }` closures, `BillboardComponent`, passthrough tint with `SurroundingsEffect`.

## 5. Deprecated or renamed

| Old | New | In |
|---|---|---|
| `Text` + `Text` | String interpolation with `Text` | 26 |
| `PlaneAnchor.classification` | `surfaceClassification` | 26 |
| `MeshAnchor.MeshClassification` | `SurfaceClassification` | 26 |
| `geometries(of:)` | `geometries(classifiedAs:)` | 26 |
| `PhysicsSimulationComponent` `simulationEntity` | `simulationRootEntity` | 26 |
| `NSEnterpriseMCAMUsageDescription` | `NSMainCameraUsageDescription` | 26 |
| `movingObjectTrackingRate`, `stationaryObjectTrackingRate` | `ReferenceObject.Configuration.highFrameRateTrackingEnabled` | 27 |
| On Demand Resources, `NSBundleResourceRequest` | Background Assets | 27 |
| `FileDocument` | `ReadableDocument`, `Document` | 27 |
| App-delegate-only UIKit life cycle | Scene-based life cycle (required) | 27 |
