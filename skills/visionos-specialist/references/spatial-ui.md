# Spatial UI in SwiftUI: ornaments, glass, hover, scrolling and 3D layout

Checked against the [target SDK](../SKILL.md), [SwiftUI drag and drop](https://developer.apple.com/documentation/swiftui/drag-and-drop), WWDC25 sessions 273, 290 and 303, and [Apple’s eye interaction guidelines](https://developer.apple.com/design/human-interface-guidelines/eyes).

## Contents

1. Glass
2. Ornaments, toolbars and tab bars
3. Hover effects
4. Look to Scroll
5. Depth and 3D layout
6. `Model3D` or `RealityView`
7. Moving things by hand: `manipulable`
8. Drag and drop between views

## 1. Glass

Windows get the system glass background automatically. It adapts to the lighting and colours of the room, which keeps text legible anywhere.

```swift
import SwiftUI
import RealityKit
import CoreTransferable

struct Caption: View {
    let title: String

    var body: some View {
        Text(title).padding().glassBackgroundEffect()
    }
}
```

- `glassBackgroundEffect(displayMode:)` is the visionOS modifier. `glassEffect(_:in:)`, the iOS Liquid Glass modifier, is `@available(visionOS, unavailable)` and will not compile here.
- Add glass yourself only for content that sits outside a window: ornaments built by hand, `RealityView` attachments, and views in an immersive space.
- Keep the window's glass. Apple's guidance is to prefer translucency to opaque fills, because an opaque window hides the room and feels heavy.
- Text on glass is white by default with system vibrancy. Use the semantic styles (`.primary`, `.secondary`, `.tertiary`) so contrast holds on any background.

## 2. Ornaments, toolbars and tab bars

An ornament is a control surface attached to a window or volume edge, floating slightly in front of it.

```swift
struct PlayerPanel: View {
    let play: () -> Void

    var body: some View {
        Text("Recording")
            .ornament(attachmentAnchor: .scene(.bottom), contentAlignment: .center) {
                Button("Play", systemImage: "play.fill", action: play)
                    .padding()
                    .glassBackgroundEffect()
            }
    }
}
```

- `TabView` becomes a vertical tab bar ornament on the leading edge, and `.toolbar` items with `placement: .bottomOrnament` become a bottom ornament. Prefer these to a hand-built ornament, because they follow system behaviour for free.
- In the current SDK `contentAlignment` is an `Alignment3D` and defaults to `.back`. `.parent(_:)` attaches to the parent view instead of the scene.
- Keep an ornament no wider than its window. On a volume, avoid the edge already used by a toolbar or tab bar and prefer one extra ornament.
- Borderless buttons suit ornaments, since the glass is already the background.

## 3. Hover effects

The system highlights what a person looks at. It draws the highlight outside your process, so the app never learns where the eyes are. Two consequences follow:

1. Every custom interactive view needs a hover effect, or it looks dead. Standard controls have one already.
2. A hover effect can change appearance only. It cannot call your code, start a download or select anything.

```swift
struct CardButton: View {
    let open: () -> Void

    var body: some View {
        Button(action: open) { Text("Open exhibit").padding() }
            .buttonStyle(.plain)
            .contentShape(.hoverEffect, .rect(cornerRadius: 16))
            .hoverEffect()
    }
}
```

- `.contentShape(.hoverEffect, ...)` gives the highlight one rounded region over the whole control, including an image with a label beside it. Rounded shapes are easier to hold with the eyes than sharp corners.
- Custom effects describe two states and let the system animate between them. For a subtle scale change, use `.hoverEffect { effect, active, _ in effect.scaleEffect(active ? 1.05 : 1) }`.
- `.hoverEffectGroup()` makes several views activate together. `.hoverEffectDisabled()` removes the effect from non-interactive content.
- Keep custom effects small and subtle. Use the standard highlight on high-traffic controls such as toolbar buttons and list rows. Do not reveal a new tappable control the instant someone looks, because the eyes jump to it and the next pinch hits the wrong target.
- In RealityKit the equivalent is `HoverEffectComponent` (`.spotlight`, `.highlight` or `.shader`).
- The simulator does not reproduce gaze. Test hover on a device.

## 4. Look to Scroll

Looking at the edge of a scroll view scrolls it. It is opt-in for each scroll view:

```swift
struct Article: View {
    let text: String

    var body: some View {
        ScrollView { Text(text) }
            .scrollInputBehavior(.enabled, for: .look)
    }
}
```

Turn it on for reading and browsing content that fills the window's width or height. Leave it off for lists of controls such as settings and sidebars, and avoid parallax or scroll-linked animation in a view that uses it.

## 5. Depth and 3D layout

Measure the current container with `GeometryReader` or `GeometryReader3D`. Use `containerRelativeFrame` for proportional sizing. The app can have several windows of different sizes.

Every view on visionOS has a depth and a z position as well as width and height. Text, images and colours have zero depth. `Model3D` has a fixed depth. `RealityView` and `GeometryReader3D` take all the depth offered. A window offers a fixed depth; a volume's depth is resizable.

| Need | API |
|---|---|
| Give a view depth | `.frame(depth:alignment:)` |
| Push a view forward or back | `.offset(z:)` |
| Pad in three dimensions | `.padding3D(_:)` |
| Align stacked views in depth | `VStackLayout().depthAlignment(.front) { }` |
| Rotate and have neighbours make room | `.rotation3DLayout(_:axis:)` |
| Put several views in one 3D space | `SpatialContainer(alignment:) { }` |
| Overlay within another view's 3D bounds | `.spatialOverlay(alignment:) { }` |
| Fit a model to available width, height and depth | `.scaledToFit3D()` |

```swift
struct RocketCard: View {
    var body: some View {
        VStackLayout().depthAlignment(.front) {
            Model3D(named: "Rocket") { model in
                model.resizable().scaledToFit3D()
            } placeholder: {
                ProgressView()
            }
            Text("Rocket")
        }
    }
}
```

- Stacks align children at the **back** in depth by default. A 2D card stacked with a 3D model ends up behind the model's front face, where it is hidden. `depthAlignment(.front)` fixes this. The modifier belongs to `Layout` values (`VStackLayout`, `HStackLayout`), not to `VStack` and `HStack` views.
- `rotation3DEffect`, `scaleEffect` and `offset` are visual effects that leave layout alone, so a rotated view can overlap its neighbours or poke out of the volume. `rotation3DLayout` changes the frame the layout system sees.
- Avoid giving text depth or floating it above its background. It becomes hard to read and can cause eye strain.

## 6. `Model3D` or `RealityView`

| Use `Model3D` when | Use `RealityView` when |
|---|---|
| Showing one model as part of a layout | Building a scene from several entities |
| The model needs no custom behaviour | You need components, systems, physics or gestures on parts |
| You want it to size like an image | You need attachments, anchors or ARKit data |

`Model3DAsset` preloads a model and exposes its animations, so a `Model3D` can play them. The two are often mixed in one app.

## 7. Moving things by hand: `manipulable`

```swift
struct Globe: View {
    var body: some View {
        Model3D(named: "Globe")
            .manipulable(operations: [.primaryRotation, .scale], inertia: .high)
    }
}
```

Operations are `.translate`, `.scale`, `.primaryRotation` and `.secondaryRotation`; inertia is `.none`, `.low`, `.medium` or `.high`. A manipulable SwiftUI view returns to where it started when the person lets go. To keep the new pose, bind it: `.manipulable(transform: $transform)`. For entities in a `RealityView`, use `ManipulationComponent` (see [realitykit.md](realitykit.md)).

## 8. Drag and drop between views

To transfer data, make the payload `Transferable`. The `draggable(_:containerNamespace:)` overload takes an identifiable item with a sendable ID. Pass the namespace of the associated drag container. Use `.draggable(item)` if the source needs no explicit namespace.

```swift
struct ExhibitRow<Item: Identifiable & Transferable>: View where Item.ID: Sendable {
    let item: Item
    let title: String
    let container: Namespace.ID

    var body: some View {
        Text(title).draggable(item, containerNamespace: container)
    }
}
```

For changing a model's pose inside the same scene, use manipulation or a targeted gesture. A drag payload conveys data to a drop destination.
