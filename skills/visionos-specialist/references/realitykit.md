# RealityKit on visionOS

Checked against the [target SDK](../SKILL.md). Sources include [SwiftUI and RealityKit](https://developer.apple.com/videos/play/wwdc2025/274/), [advances in RealityKit](https://developer.apple.com/videos/play/wwdc2026/279/), [Reality Composer Pro](https://developer.apple.com/videos/play/wwdc2026/393/) and [Apple’s rendering guidance](https://developer.apple.com/documentation/visionos/reducing-the-rendering-cost-of-realitykit-content-on-visionos).

## Contents

1. `RealityView`
2. Entities, components and systems
3. Input on entities
4. Picking things up: `ManipulationComponent`
5. SwiftUI inside the scene: attachments and presentations
6. Observing and animating entities
7. Anchors and the real world
8. Physics and collision shapes
9. Materials, Reality Composer Pro and assets
10. Performance
11. Rendering features and constraints

## 1. `RealityView`

```swift
import ARKit
import RealityKit
import SwiftUI

struct PlantVolume: View {
    let showsPlant: Bool
    @State private var plant: Entity?
    @State private var loadError: String?

    var body: some View {
        RealityView { content in
            do {
                let entity = try await Entity(named: "Plant", in: .main)
                entity.isEnabled = showsPlant
                content.add(entity)
                plant = entity
            } catch {
                loadError = error.localizedDescription
            }
        } update: { [plant] _ in
            plant?.isEnabled = showsPlant
        }
        .overlay {
            if let loadError { Text(loadError) }
        }
    }
}
```

- `make` runs once and is `async`. Load assets there with the async initialisers. The synchronous loaders block the main actor and drop frames.
- `update` reconciles SwiftUI state with scene content. It can run repeatedly, so keep it cheap and idempotent. In the example, `[plant]` captures the current entity for each update closure.
- This sample assumes Plant is bundled with the app. For packaged scenes, pass `realityKitContentBundle` from the Reality Composer Pro Swift package in the Xcode template (`import RealityKitContent`). It is a package symbol, so it will not appear in an SDK lookup.
- In a volume, the origin is the centre of the volume. In an immersive space, the origin is on the floor near the person's feet, with y up and negative z forward.
- `.realityViewLayoutBehavior(.fixedSize)` makes the view wrap the content's bounds, measured once after `make`. Other options are `.flexible` and `.centered`.

## 2. Entities, components and systems

Behaviour lives in components (data) and systems (logic that runs each frame over matching entities).

```swift
struct SpinComponent: Component {
    var radiansPerSecond: Float = 1
}

struct SpinSystem: System {
    static let query = EntityQuery(where: .has(SpinComponent.self))

    init(scene: RealityKit.Scene) {}

    func update(context: SceneUpdateContext) {
        for entity in context.entities(matching: Self.query, updatingSystemWhen: .rendering) {
            guard let spin = entity.components[SpinComponent.self] else { continue }
            let angle = spin.radiansPerSecond * Float(context.deltaTime)
            entity.transform.rotation *= simd_quatf(angle: angle, axis: [0, 1, 0])
        }
    }
}
```

Call `SpinComponent.registerComponent()` and `SpinSystem.registerSystem()` once in the app initialiser before loading the first scene.

A custom component that is never registered is silently dropped when a Reality Composer Pro scene loads. Prefer a system to a timer or `onChange` loop for per-frame work, and make the system do nothing when there is nothing to do.

## 3. Input on entities

For a targeted gesture, put `InputTargetComponent` on the interactive entity and collision shapes on it or its children. Check for disabled input on descendants and for shapes on unrelated siblings. Add hover feedback so people can discover the target.

[Visual bounds](https://developer.apple.com/documentation/realitykit/hastransform/visualbounds(recursive:relativeto:excludeinactive:)) measured relative to `nil` are in world space. A [box collider](https://developer.apple.com/documentation/realitykit/shaperesource/generatebox(size:)) starts at the local origin. Measure relative to its owner and offset by the bounds centre to handle scaled or off-centre assets.

```swift
@MainActor
func makeTappable(_ entity: Entity) throws {
    enum MissingGeometry: Error { case emptyBounds }
    let bounds = entity.visualBounds(relativeTo: entity)
    guard !bounds.isEmpty else { throw MissingGeometry.emptyBounds }
    let box = ShapeResource.generateBox(size: bounds.extents)
        .offsetBy(translation: bounds.center)
    entity.components.set(CollisionComponent(shapes: [box]))
    entity.components.set(InputTargetComponent())
    entity.components.set(HoverEffectComponent())
}
```

Use a thicker shape for flat content. Preserve existing physics colliders and filters when they already fit. A single box across separated parts also hits the empty space between them. Use per-part shapes when selection must be precise.

Choose a targeted gesture on the view for shared handling or a `GestureComponent` for an individual entity. Avoid a strong reference cycle when an entity retains its own gesture.

```swift
struct PickableModel: View {
    let entity: Entity
    let select: (Entity) -> Void

    var body: some View {
        RealityView { content in content.add(entity) }
            .gesture(TapGesture().targetedToAnyEntity().onEnded { select($0.entity) })
    }
}

@MainActor
func installTap(on entity: Entity, select: @escaping (Entity) -> Void) {
    let tap = TapGesture().onEnded { [weak entity] in
        if let entity { select(entity) }
    }
    entity.components.set(GestureComponent(tap))
}
```

- Both examples assume an input target and a collision shape. Use one gesture path per action.
- Convert gesture locations to the entity parent's space before assigning `position`, or use `setPosition(_:relativeTo:)` with the corresponding reference. Preserve the initial grab offset to prevent jumps.
- When small movements are ignored, test a lower `minimumDistance` on the targeted `DragGesture`. [Apple's 3D painting sample](https://developer.apple.com/documentation/visionos/creating-a-painting-space-in-visionos) uses zero for immediate input. If taps and drags compete, tune a positive threshold on the device.

## 4. Picking things up: `ManipulationComponent`

```swift
@MainActor
func makeMovable(_ entity: Entity) {
    ManipulationComponent.configureEntity(entity)
    var manipulation = ManipulationComponent()
    manipulation.releaseBehavior = .stay
    entity.components.set(manipulation)
}
```

- `configureEntity(_:hoverEffect:allowedInputTypes:collisionShapes:)` adds the manipulation, input target, collision and hover effect components in one call. It **replaces** any input target, collision and hover components already on the entity, and builds a bounding-box shape from the model's mesh when you pass none.
- By default a released entity animates back to where it started. Set `releaseBehavior = .stay` to leave it where it was dropped.
- Subscribe to `ManipulationEvents` (`WillBegin`, `DidUpdateTransform`, `WillRelease`, `WillEnd`, `DidHandOff`) to react.
- Prefer this to hand-written drag, rotate and scale gestures. It handles both hands, hand-offs and inertia the way the rest of the system does.

## 5. SwiftUI inside the scene: attachments and presentations

Put a SwiftUI view on an entity directly.

```swift
@MainActor
func attachLabel(to plant: Entity) {
    let label = Entity()
    label.components.set(ViewAttachmentComponent(rootView: Text("Fern").padding().glassBackgroundEffect()))
    label.components.set(BillboardComponent())
    label.position = [0, 0.3, 0]
    plant.addChild(label)
}
```

- `BillboardComponent` keeps the view facing the person. Text placed in space should always billboard, or it is read at an angle.
- `PresentationComponent` shows a popover or other presentation anchored to an entity.
- Creating and destroying attachments every frame is expensive. Create them once and toggle `isEnabled`.

## 6. Observing and animating entities

Read `entity.observable` in SwiftUI to follow changes. Write from a gesture or system. Avoid a cycle where `update` reads a property through observation and writes it back. If updating it there is necessary, compare the new and existing values first.

```swift
struct PlantHeight: View {
    let plant: Entity

    var body: some View {
        Button {
            Entity.animate(.spring) {
                plant.position.y += 0.2
            }
        } label: {
            Text("Height: \(plant.observable.position.y, format: .number.precision(.fractionLength(2)))")
        }
    }
}
```

Inside `RealityView` closures the equivalent is `content.animate { }`. Supported built-in components include transform, model, audio and light.

## 7. Anchors and the real world

Use `AnchorEntity(.plane(.horizontal, classification: .table, minimumBounds: [0.3, 0.3]))` for a tabletop or `AnchorEntity(.hand(.left, location: .palm), trackingMode: .continuous)` for a palm.

- Targets: `.world(transform:)`, `.head`, `.hand(_:location:)`, `.plane(_:classification:minimumBounds:)`, `.image(group:name:)`, `.referenceObject(from:)`, `.accessory(from:location:)`.
- Tracking modes: `.once`, `.continuous`, and `.predicted` (lower latency, can overshoot on fast motion).
- System anchoring can place content without exposing the underlying pose. To read transforms, keep a `SpatialTrackingSession` alive for the feature's lifetime. Check the [provider and permission matrix](arkit-and-input.md) first.

```swift
@MainActor
func roomTrackingConfiguration() -> SpatialTrackingSession.Configuration {
    SpatialTrackingSession.Configuration(
        tracking: [.plane, .hand],
        sceneUnderstanding: [.collision, .physics]
    )
}
```

Run `let unavailable = await session.run(roomTrackingConfiguration())`. Disable dependent features for unavailable capabilities and stop tracking when leaving the space.

- `sceneUnderstanding: [.collision, .physics]` lets the real room's mesh collide with your entities, so a ball can bounce off a real table. On visionOS only `.collision` and `.physics` take effect.
- Subscribe to `AnchorStateEvents.DidAnchor` and read `entity.components[ARKitAnchorComponent.self]?.anchor`, casting to `PlaneAnchor` or another ARKit type for details such as extent.
- Parent content under the `AnchorEntity`. Copying its transform to another entity lags a frame.
- If anchor updates stop when another feature starts, check the [active ARKit providers](arkit-and-input.md).
- `EnvironmentBlendingComponent` lets static real objects hide an entity. Moving people and pets do not hide it, and such entities draw behind other virtual content.

## 8. Physics and collision shapes

- Pick the simplest shape that fits: box, sphere or capsule. `generateCollisionShapes(recursive:static:)` can produce a complex mesh-fitting shape that costs more than it is worth, and many colliders added only for tapping add up.
- Pass `static: true` for things that never move.
- A dynamic body needs both `PhysicsBodyComponent` and `CollisionComponent`.
- On `PhysicsSimulationEvents.WillSimulate` and `.DidSimulate`, handle the optional `simulationRootEntity`.

## 9. Materials, Reality Composer Pro and assets

- `PhysicallyBasedMaterial` is efficient for small, fully opaque content. For large or transparent content the environment lighting is expensive; consider `UnlitMaterial` with lighting painted into the texture.
- Author custom shaders in Reality Composer Pro's Shader Graph and load them:

```swift
@MainActor
func glowMaterial(in bundle: Bundle) async throws -> ShaderGraphMaterial {
    try await ShaderGraphMaterial(named: "/Root/Glow", from: "Materials.usda", in: bundle)
}
```

- Assets are USD (`.usdz`, `.usda`, `.usdc`). Keep them in the Reality Composer Pro package (`.rkassets`), which Xcode compiles to an optimised `.reality` file.
- Use Reality Composer Pro to author animation graphs, behaviour trees and navigation meshes. Their runtime components include `AnimationGraphComponent`, `BehaviorTreeComponent` and `NavigationMeshComponent`.
- Use `MeshInstancesComponent` with `LowLevelInstanceData` to draw many instances of a mesh. All instances cull as one entity, so split large fields into several.

## 10. Performance

Apple's general guidance for RealityKit content:

| | Shared Space | Full Space |
|---|---|---|
| Draw calls | under 250 | under 500 |
| Triangles and vertices | under 250,000 | under 500,000 |

Use these as starting points. Profile the actual scene on a headset, including texture memory, entity count and physics.

- One draw call per mesh part. Merge parts that share a material. Keep parts that are far apart separate, because a partly visible part renders in full while a fully hidden one is skipped.
- Create entities ahead of time and toggle `isEnabled`. Each creation or removal is encoded by the app and decoded by the render server.
- Remove `GroundingShadowComponent` where the shadow adds nothing.
- Profile with the **RealityKit Trace** template in Instruments on a device. Watch Entity Commits and Custom RealityKit Systems.
- Use `LevelOfDetailComponent.addByCameraDistance(to:levels:)` or `addByScreenArea(to:levels:)`, and watch `ProcessInfo.thermalStateDidChangeNotification`. When the state is `.serious` or `.critical`, make level-of-detail thresholds more aggressive or lower shadow quality.

## 11. Rendering features and constraints

| Feature | Types | Catch |
|---|---|---|
| Soft spotlight shadows | `SpotLightComponent.Shadow` `lightSize`, `quality` | `quality` must be `.medium` or `.high`; with `.low` the shadow stays hard whatever `lightSize` is |
| Simulated room acoustics | `ReverbComponent`, `ReverbMeshResource` | Active only in `.progressive` or `.full` spaces; elsewhere the real room's acoustics apply |
| Gaussian splats | `GaussianSplatResource`, `GaussianSplatComponent` | No file loader: parse PLY or USD yourself and supply buffers. Does not render in the simulator |
| Pathfinding | `NavigationMeshResource`, `NavigationComponent`, `NavigationController` | |
| Level of detail | `LevelOfDetailComponent` | |
| Mesh deformation | `MeshDeformerComponent`, `SkinningDeformer`, `BlendShapeDeformer` | |
| Decals, bloom, tone mapping | `PhysicallyBasedDecalComponent`, `BloomComponent`, `ToneMappingComponent` | |
| Baked lighting | `LightmapComponent`, `DiffuseLightProbeGroupComponent` | |

An app can use up to eight shadow-casting directional and spot lights. Check shadow quality and light size together.

```swift
@MainActor
func addSpotlight(to lamp: Entity) {
    lamp.components.set(SpotLightComponent())
    var shadow = SpotLightComponent.Shadow()
    shadow.quality = .medium
    shadow.lightSize = 0.3
    lamp.components.set(shadow)
}
```

- [ReverbComponent](https://developer.apple.com/documentation/realitykit/reverbcomponent) blends with the real room as progressive immersion changes. Check the current style and the Digital Crown setting before debugging the mesh.
- [Apple’s Gaussian splat sample](https://developer.apple.com/documentation/visionos/rendering-gaussian-splats-with-realitykit) shows the buffer path. Decode the file's actual layout into `GaussianSplatResource.BufferDescriptor` values and construct a `GaussianSplatResource.BufferResource`. Check the exporter’s conventions for rotation and spherical harmonics. Match `scaleActivation` and `opacityActivation` to the stored data. Log scales and logit opacities need exponential and sigmoid activation respectively. Avoid applying each transform twice.
