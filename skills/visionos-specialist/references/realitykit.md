# RealityKit on visionOS

Signatures checked against the visionOS 27.3 SDK. Behaviour from WWDC25 sessions 274 and 287, WWDC26 sessions 279 and 393, Apple's "Reducing the rendering cost of RealityKit content on visionOS" article and the visionOS 26 and 27 release notes.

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
11. New in visionOS 27
12. Known issues

## 1. `RealityView`

```swift
struct PlantVolume: View {
    @State private var plant: Entity?

    var body: some View {
        RealityView { content in
            guard let entity = try? await Entity(named: "Plant", in: realityKitContentBundle) else { return }
            content.add(entity)
            plant = entity
        } update: { content in
            plant?.isEnabled = showsPlant
        }
    }
}
```

- `make` runs once and is `async`. Load assets there with the async initialisers. The synchronous loaders block the main actor and drop frames.
- `update` runs whenever any state the view reads changes. Keep it cheap and idempotent. Large views re-run it often, so split them.
- `realityKitContentBundle` comes from the Reality Composer Pro Swift package in the Xcode template (`import RealityKitContent`). It is a package symbol, so it will not appear in an SDK lookup.
- In a volume, the origin is the centre of the volume. In an immersive space, the origin is on the floor near the person's feet, with y up and negative z forward.
- `.realityViewLayoutBehavior(.fixedSize)` (26) makes the view wrap the content's bounds, measured once after `make`. Other options are `.flexible` and `.centered`.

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

Register both once, before any scene uses them, typically in the `App` initialiser:

```swift
SpinComponent.registerComponent()
SpinSystem.registerSystem()
```

A custom component that is never registered is silently dropped when a Reality Composer Pro scene loads. Prefer a system to a timer or `onChange` loop for per-frame work, and make the system do nothing when there is nothing to do.

## 3. Input on entities

An entity receives system gestures only if it has **both** an `InputTargetComponent` and a `CollisionComponent` with a shape. The system finds the target by testing against collision shapes, so a missing shape means the gesture never fires. Add a `HoverEffectComponent` so people can see it is interactive.

```swift
let shape = ShapeResource.generateBox(size: entity.visualBounds(relativeTo: nil).extents)
entity.components.set(CollisionComponent(shapes: [shape]))
entity.components.set(InputTargetComponent())
entity.components.set(HoverEffectComponent())
```

Attach the gesture to the `RealityView`:

```swift
RealityView { content in ... }
    .gesture(
        TapGesture()
            .targetedToAnyEntity()
            .onEnded { value in
                select(value.entity)
            }
    )
```

From visionOS 26 a gesture can live on the entity itself:

```swift
entity.components.set(GestureComponent(
    TapGesture().onEnded { select(entity) }
))
```

- `InputTargetComponent` applies to descendants, so the collision shapes may sit on child entities.
- Convert gesture locations into scene space with `value.convert(value.location3D, from: .local, to: .scene)`.
- `DragGesture` on an entity has a default `minimumDistance` of 10 that is unitless here, so small drags may not register. Apple's workaround is `DragGesture(minimumDistance: 0.001, coordinateSpace: .local)`.
- Apple's older sample "Transforming RealityKit entities using gestures" defines its own type named `GestureComponent`. It clashes with the system type from visionOS 26; rename one if a project has both.

## 4. Picking things up: `ManipulationComponent` (visionOS 26)

```swift
ManipulationComponent.configureEntity(entity)

var manipulation = ManipulationComponent()
manipulation.releaseBehavior = .stay
entity.components.set(manipulation)
```

- `configureEntity(_:hoverEffect:allowedInputTypes:collisionShapes:)` adds the manipulation, input target, collision and hover effect components in one call. It **replaces** any input target, collision and hover components already on the entity, and builds a bounding-box shape from the model's mesh when you pass none.
- By default a released entity animates back to where it started. Set `releaseBehavior = .stay` to leave it where it was dropped.
- Subscribe to `ManipulationEvents` (`WillBegin`, `DidUpdateTransform`, `WillRelease`, `WillEnd`, `DidHandOff`) to react.
- Prefer this to hand-written drag, rotate and scale gestures. It handles both hands, hand-offs and inertia the way the rest of the system does.

## 5. SwiftUI inside the scene: attachments and presentations

From visionOS 26, put a SwiftUI view on an entity directly:

```swift
let label = Entity()
label.components.set(ViewAttachmentComponent(rootView: NameTag(text: "Fern")))
label.components.set(BillboardComponent())
label.position = [0, 0.3, 0]
plant.addChild(label)
```

- `BillboardComponent` keeps the view facing the person. Text placed in space should always billboard, or it is read at an angle.
- `PresentationComponent` shows a popover or other presentation anchored to an entity.
- The older `RealityView(make:update:attachments:)` form with `Attachment(id:)` still works and is right for targets below visionOS 26.
- Creating and destroying attachments every frame is expensive. Create them once and toggle `isEnabled`.

## 6. Observing and animating entities

From visionOS 26, `entity.observable` exposes entity state to SwiftUI observation:

```swift
Text("Height: \(plant.observable.position.y, format: .number.precision(.fractionLength(2)))")
```

Only reads through `.observable` register a dependency. Writing to that same state inside a `RealityView` `update` closure re-runs the body, which runs `update` again, without end. Mutate in gesture handlers or systems. If a write in `update` is unavoidable, compare against the current value first and write only on change.

Animate component changes with SwiftUI animations (26):

```swift
Entity.animate(.spring) {
    entity.position.y += 0.2
}
```

Inside `RealityView` closures the equivalent is `content.animate { }`. Supported built-in components include transform, model, audio and light.

## 7. Anchors and the real world

`AnchorEntity` attaches content to something the system tracks:

```swift
let table = AnchorEntity(.plane(.horizontal, classification: .table, minimumBounds: [0.3, 0.3]))
let palm = AnchorEntity(.hand(.left, location: .palm), trackingMode: .continuous)
```

- Targets: `.world(transform:)`, `.head`, `.hand(_:location:)`, `.plane(_:classification:minimumBounds:)`, `.image(group:name:)`, `.referenceObject(from:)`, `.accessory(from:location:)`.
- Tracking modes: `.once`, `.continuous`, and `.predicted` (lower latency, can overshoot on fast motion).
- By default an app cannot read an anchor's transform; the system places the content and keeps the pose private. To read transforms, run a `SpatialTrackingSession` for the capabilities you need. It asks for permission and requires an immersive space for hand and world data.

```swift
let session = SpatialTrackingSession()
let configuration = SpatialTrackingSession.Configuration(
    tracking: [.plane, .hand],
    sceneUnderstanding: [.collision, .physics]
)
let unavailable = await session.run(configuration)
```

- `sceneUnderstanding: [.collision, .physics]` (26) lets the real room's mesh collide with your entities, so a ball can bounce off a real table. On visionOS only `.collision` and `.physics` take effect.
- From visionOS 26, subscribe to `AnchorStateEvents.DidAnchor` and read `entity.components[ARKitAnchorComponent.self]?.anchor`, casting to `PlaneAnchor` or another ARKit type for details such as extent.
- Parent content under the `AnchorEntity`. Copying its transform to another entity lags a frame.
- A visionOS 27 beta forum report, answered by an Apple engineer, says running `SpatialTrackingSession` with `.world` alongside an `ARKitSession` with `WorldTrackingProvider` removes world anchors. Use one of them for world tracking.
- `EnvironmentBlendingComponent` (26) lets static real objects hide an entity. Moving people and pets do not hide it, and such entities draw behind other virtual content.

## 8. Physics and collision shapes

- Pick the simplest shape that fits: box, sphere or capsule. `generateCollisionShapes(recursive:static:)` can produce a complex mesh-fitting shape that costs more than it is worth, and many colliders added only for tapping add up.
- Pass `static: true` for things that never move.
- A dynamic body needs both `PhysicsBodyComponent` and `CollisionComponent`.
- `PhysicsSimulationComponent`'s `simulationEntity` was renamed `simulationRootEntity` in visionOS 26.

## 9. Materials, Reality Composer Pro and assets

- `PhysicallyBasedMaterial` is efficient for small, fully opaque content. For large or transparent content the environment lighting is expensive; consider `UnlitMaterial` with lighting painted into the texture.
- Author custom shaders in Reality Composer Pro's Shader Graph and load them:

```swift
let material = try await ShaderGraphMaterial(named: "/Root/Glow", from: "Materials.usda", in: realityKitContentBundle)
```

- `CustomMaterial` and Metal shader functions from iOS do not exist on visionOS. Shader Graph is the route.
- Assets are USD (`.usdz`, `.usda`, `.usdc`). Keep them in the Reality Composer Pro package (`.rkassets`), which Xcode compiles to an optimised `.reality` file.
- Reality Composer Pro 3 (2026) adds Animation Graph, Behavior Tree, Script Graph, Compute Graph for GPU particles, and a Navigation Mesh component, plus new Shader Graph nodes. The matching runtime types (`AnimationGraphComponent`, `BehaviorTreeComponent`, `NavigationMeshComponent`) need visionOS 27.
- visionOS 26 added `MeshInstancesComponent` to draw one mesh many times cheaply. All instances cull as one entity, so split large fields into several.

## 10. Performance

Apple's general guidance for RealityKit content:

| | Shared Space | Full Space |
|---|---|---|
| Draw calls | under 250 | under 500 |
| Triangles and vertices | under 250,000 | under 500,000 |

These are guidelines from an article that predates current hardware. Apple publishes no figures for texture memory, entity count or physics.

- One draw call per mesh part. Merge parts that share a material. Keep parts that are far apart separate, because a partly visible part renders in full while a fully hidden one is skipped.
- Create entities ahead of time and toggle `isEnabled`. Each creation or removal is encoded by the app and decoded by the render server.
- Remove `GroundingShadowComponent` where the shadow adds nothing.
- Profile with the **RealityKit Trace** template in Instruments on a device. Watch Entity Commits and Custom RealityKit Systems.
- visionOS 27: use `LevelOfDetailComponent.addByCameraDistance(to:levels:)` or `addByScreenArea(to:levels:)`, and watch `ProcessInfo.thermalStateDidChangeNotification`. When the state is `.serious` or `.critical`, make level-of-detail thresholds more aggressive or lower shadow quality.

## 11. New in visionOS 27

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

An app can use up to 8 shadow-casting directional and spot lights; in visionOS 27 that no longer depends on what other apps are running.

## 12. Known issues (visionOS 26 release notes)

- A `@State` value set in `make` and read only in `update` can be stale there. Capture it explicitly: `update: { [entity] content in ... }`.
- Some properties do not trigger SwiftUI updates when read through `.observable`.
- `breakthroughEffect` has no effect in the simulator.
