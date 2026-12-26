# Scenes on visionOS

Sources include [Presenting windows and spaces](https://developer.apple.com/documentation/visionos/presenting-windows-and-spaces), [WWDC25 on windows and volumes](https://developer.apple.com/videos/play/wwdc2025/290/) and the [immersive experiences guidelines](https://developer.apple.com/design/human-interface-guidelines/immersive-experiences).

## 1. Configure the target

For simultaneous scenes, including a window with an immersive space, set `UIApplicationSupportsMultipleScenes` to Boolean `true` inside `UIApplicationSceneManifest`. Check the **built** Info.plist, including generated settings. When `@Environment(\.supportsMultipleWindows)` is false, SwiftUI ignores attempts to open another window and logs an error.

The default launch scene depends on declaration order, the preferred role and launch behaviour. Check `UIApplicationPreferredDefaultSceneSessionRole` in the same dictionary when the app opens in the wrong container.

| Launch as | Role value |
|---|---|
| Window | `UIWindowSceneSessionRoleApplication` |
| Volume | `UIWindowSceneSessionRoleVolumetricApplication` |
| Immersive space | `UISceneSessionRoleImmersiveSpaceApplication` |

## 2. Open and close scenes

This example uses one main window, a requested volume and a mixed space. The volume expects a model named Plant in the app bundle. Both entry and exit remain available in the main window.

```swift
import SwiftUI
import RealityKit

@main
struct GardenApp: App {
    @State private var inGarden = false

    var body: some SwiftUI.Scene {
        Window("Garden", id: "main") {
            GardenControls(inGarden: $inGarden)
        }
        .defaultSize(width: 900, height: 600)

        WindowGroup(id: "plant") {
            Model3D(named: "Plant")
        }
        .windowStyle(.volumetric)
        .defaultSize(width: 0.5, height: 0.5, depth: 0.5, in: .meters)
        .restorationBehavior(.disabled)
        .defaultLaunchBehavior(.suppressed)

        ImmersiveSpace(id: "garden") {
            GardenReturnControl()
                .onDisappear { inGarden = false }
        }
        .immersionStyle(selection: .constant(.mixed), in: .mixed)
    }
}

struct GardenReturnControl: View {
    @Environment(\.openWindow) private var openWindow

    var body: some View {
        Button("Show garden controls") { openWindow(id: "main") }
            .padding()
            .glassBackgroundEffect()
    }
}

struct GardenControls: View {
    @Environment(\.openWindow) private var openWindow
    @Environment(\.openImmersiveSpace) private var openSpace
    @Environment(\.dismissImmersiveSpace) private var dismissSpace
    @Binding var inGarden: Bool
    @State private var transitioning = false
    @State private var failed = false

    var body: some View {
        VStack {
            Button("Show plant") { openWindow(id: "plant") }
            Button(inGarden ? "Leave garden" : "Enter garden") {
                transitioning = true
                failed = false
                Task {
                    defer { transitioning = false }
                    if inGarden {
                        await dismissSpace()
                        inGarden = false
                        return
                    }
                    switch await openSpace(id: "garden") {
                    case .opened: inGarden = true
                    case .userCancelled: break
                    case .error: failed = true
                    @unknown default: failed = true
                    }
                }
            }
            .disabled(transitioning)
            if failed { Text("Couldn’t open the garden. Try again.") }
        }
    }
}
```

- Only one immersive space can be open. Await dismissal before opening another. Observe disappearance for exits through the Digital Crown or system UI. A visionOS app cannot programmatically dismiss its only remaining scene. If the main window has closed, reopen it before dismissing the space. Here the in-space control restores the main window and its Leave button.
- `Window` gives a single instance. `WindowGroup` can open multiple copies. Use a stable identity or guard repeated requests when duplication is unwanted. `dismissWindow` closes matching windows and `pushWindow` replaces the current window for a subtask.

## 3. Restoration and placement

Windows and volumes can be restored, including positions locked to a room. Immersive spaces are never restored. For transient palettes and login windows, disable restoration **and** suppress automatic launch. A restorable document or persistent secondary window may need only launch suppression.

```swift
struct InspectorScene: SwiftUI.Scene {
    var body: some SwiftUI.Scene {
        Window("Tools", id: "tools") { Text("Tools") }
            .restorationBehavior(.disabled)
            .defaultLaunchBehavior(.suppressed)
            .defaultWindowPlacement { _, context in
                if let main = context.windows.first(where: { $0.id == "main" }) {
                    return WindowPlacement(.trailing(main))
                }
                return WindowPlacement(.utilityPanel)
            }
            .windowResizability(.contentSize)
    }
}
```

- `.defaultLaunchBehavior` takes `.automatic`, `.presented` or `.suppressed`. It applies when there is no saved state. In UIKit, use `windowScene.destructionConditions = [.systemDisconnection]` to opt out of restoration.
- Use points for windows, which scale with distance by default, and physical units for volumes. A volume can opt in to distance scaling with `.defaultWorldScaling(.dynamic)`.
- Positions: `.leading`, `.trailing`, `.above`, `.below` and `.replacing` each take a `WindowProxy`; `.utilityPanel` places the window near the person's hands.
- The system ignores `defaultWindowPlacement` for the first window of an app, which always appears where the person is looking. Later windows appear in front of an existing one with a small offset unless you say otherwise.
- `defaultSize` is a request. The system clamps it to the range `windowResizability` allows, and restoration brings back the last size and position.
- `.windowResizability(.contentSize)` with `frame(minWidth:maxWidth:...)` on the content sets the resizable range. The default for most scenes is `.contentMinSize`: a minimum and no maximum.
- An app cannot set a window's position after it appears. Where a window sits belongs to the person. Size can still change through the content's frame under `.contentSize`, or in UIKit through `requestGeometryUpdate` with `UIWindowScene.GeometryPreferences.Vision`.

## 4. Volumes

| Need | API |
|---|---|
| Keep content level when the volume is tilted | `.volumeWorldAlignment(.gravityAligned)` on the scene |
| React to which side the person views from | `.onVolumeViewpointChange { old, new in }` |
| Limit the sides worth viewing from | `.supportedVolumeViewpoints(.front)` |
| Hide the baseplate glow | `.volumeBaseplateVisibility(.hidden)` |
| Draw decoration outside the bounds | `.preferredWindowClippingMargins(_:_:)` |
| Know whether it is snapped to a surface | `@Environment(\.surfaceSnappingInfo)` |

Every row is a view modifier on the volume's content unless it says otherwise.

- **Clipping margins** are a request. Read what was granted from `@Environment(\.windowClippingMargins)`. Content in the margin gets no input and the system can clip it at any time, so use it for decoration such as foliage or particles.
- **Surface snapping**: windows snap their back to vertical surfaces, volumes snap their base to horizontal ones. `surfaceSnappingInfo.isSnapped` is always available. `classification` needs `UIWantsDetailedSurfaceInfo` set to `YES` and `NSWorldSensingUsageDescription` in `Info.plist`, plus the person's permission.
- **Presentations** (menus, popovers, sheets, alerts, confirmation dialogs) can come from volumes, volume ornaments and `RealityView` attachments. `.presentationBreakthroughEffect(_:)` takes `.automatic`, `.subtle`, `.prominent` or `.none` and controls how the presentation shows through 3D content in front of it. Only popovers can turn it off entirely.

## 5. Immersive spaces

| Style | What the person sees | Movement boundary |
|---|---|---|
| `.mixed` | Your content in their room | None; nearby content fades near real objects |
| `.progressive` | A portal they widen with the Digital Crown, default range 120 to 360 degrees | About 1.5 m from where their head started |
| `.full` | Your environment only | About 1.5 m |

Past the boundary the system fades your content and shows passthrough. If people need to walk around, use `.mixed`.

For a portrait portal, initialise the selection to the same progressive style the scene allows.

```swift
struct TheatreScene: SwiftUI.Scene {
    static let portal: ProgressiveImmersionStyle = .progressive(
        0.2...1.0, initialAmount: 0.5, aspectRatio: .portrait
    )
    @State private var style: any ImmersionStyle = TheatreScene.portal

    var body: some SwiftUI.Scene {
        ImmersiveSpace(id: "theatre") { Text("Theatre") }
            .immersionStyle(selection: $style, in: Self.portal)
            .upperLimbVisibility(.visible)
    }
}
```

- `.progressive(aspectRatio: .portrait)` suits vertical content and high-motion scenes, because stable surroundings at the sides reduce discomfort.
- `.immersiveEnvironmentBehavior(.coexist)` lets a `.mixed` space stay open beside a system environment. The system may not honour it.
- `.onWorldRecenter { }` runs after the person recentres with the Digital Crown. Reposition world-placed content there.
- `.upperLimbVisibility(.hidden)` hides the person's hands; do this only when you draw virtual hands, and fade those out if hand tracking stops.
- `.preferredSurroundingsEffect(.systemDark)` dims passthrough around your content.

## 6. UIKit apps

Use the scene life cycle. To host SwiftUI volumes and immersive spaces in UIKit, conform to `UIHostingSceneDelegate` with a static `rootScene` and activate it with `UISceneSessionActivationRequest(hostingDelegateClass:id:)`.
