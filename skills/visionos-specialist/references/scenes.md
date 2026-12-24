# Scenes: windows, volumes and immersive spaces

Signatures checked against the visionOS 27.3 SDK. Behaviour from Apple's "Positioning and sizing windows" article, WWDC25 session 290 and the visionOS 26 and 27 release notes.

## Contents

1. A complete app with all three scene types
2. Opening and closing scenes
3. The launch scene and Info.plist
4. Restoration and launch behaviour (visionOS 26)
5. Size, placement and resizing
6. Volumes
7. Immersive spaces
8. UIKit apps
9. Known issues

## 1. A complete app with all three scene types

```swift
@main
struct GardenApp: App {
    @State private var immersionStyle: any ImmersionStyle = .mixed

    var body: some Scene {
        WindowGroup(id: "main") {
            ContentView()
        }
        .defaultSize(width: 900, height: 600)

        WindowGroup(id: "plant") {
            PlantVolume()
        }
        .windowStyle(.volumetric)
        .defaultSize(width: 0.5, height: 0.5, depth: 0.5, in: .meters)
        .defaultLaunchBehavior(.suppressed)

        ImmersiveSpace(id: "garden") {
            GardenSpace()
        }
        .immersionStyle(selection: $immersionStyle, in: .mixed, .progressive, .full)
    }
}
```

In a file that imports both SwiftUI and RealityKit, write `some SwiftUI.Scene`, because RealityKit also has a type named `Scene` and the bare name is ambiguous.

A window sizes in points and scales with distance. A volume sizes in metres and keeps its physical size, so give `defaultSize` a unit for volumes. A volume sized in points comes out a different physical size than intended.

## 2. Opening and closing scenes

```swift
@Environment(\.openWindow) private var openWindow
@Environment(\.dismissWindow) private var dismissWindow
@Environment(\.openImmersiveSpace) private var openImmersiveSpace
@Environment(\.dismissImmersiveSpace) private var dismissImmersiveSpace

func enterGarden() async {
    switch await openImmersiveSpace(id: "garden") {
    case .opened:
        isImmersed = true
    case .userCancelled, .error:
        isImmersed = false
    @unknown default:
        isImmersed = false
    }
}
```

- Opening an immersive space is asynchronous and can fail or be cancelled, so always switch on the result. Code that sets `isImmersed = true` before awaiting ends up out of step with what is on screen.
- Only one immersive space can be open at a time. Dismiss the current one before opening another.
- `pushWindow` (visionOS 2) opens a window in place of the current one and brings the original back when the new one closes. Use it for a focused sub-task.
- Give people a visible control to enter and leave immersion. Apple's guidance is not to rely on the Digital Crown or system controls as the only way out.

## 3. The launch scene and Info.plist

The first scene in the `App` body is the default launch scene. The scene the system launches must match `UIApplicationPreferredDefaultSceneSessionRole` under `UIApplicationSceneManifest` in `Info.plist`:

| Launch as | Role value |
|---|---|
| Window | `UIWindowSceneSessionRoleApplication` |
| Volume | `UIWindowSceneSessionRoleVolumetricApplication` |
| Immersive space | `UISceneSessionRoleImmersiveSpaceApplication` |

If the role is the window role, a volume chosen as the launch scene is ignored. This mismatch is the usual reason an app launches into the wrong scene. Apple recommends launching in a window or volume, not straight into `.progressive` or `.full`.

## 4. Restoration and launch behaviour (visionOS 26)

From visionOS 26 the system restores an app's windows and volumes by default, and people can lock them to a room. Immersive spaces are never restored.

```swift
WindowGroup(id: "tools") { ToolPalette() }
    .restorationBehavior(.disabled)
    .defaultLaunchBehavior(.suppressed)

Window("Welcome", id: "welcome") { WelcomeView() }
    .restorationBehavior(.disabled)
    .defaultLaunchBehavior(isFirstLaunch ? .presented : .automatic)
```

- `.restorationBehavior(.disabled)` opts a scene out. Use it for welcome and login screens, and for tool windows that only make sense beside another scene. `restorationBehavior` exists from visionOS 2; the `.disabled` case is new in 26.
- `.defaultLaunchBehavior` takes `.automatic`, `.presented` or `.suppressed` and is new to visionOS in 26. It applies only when there is no saved state, because restored scenes win. That is why the two modifiers are usually paired.
- Apple recommends `.suppressed` on secondary scenes, so a person is never left with only a palette on relaunch.
- The UIKit equivalent of opting out is `windowScene.destructionConditions = [.systemDisconnection]`.

## 5. Size, placement and resizing

```swift
WindowGroup(id: "inspector") { InspectorView() }
    .defaultWindowPlacement { content, context in
        if let main = context.windows.first(where: { $0.id == "main" }) {
            return WindowPlacement(.trailing(main))
        }
        return WindowPlacement(.utilityPanel)
    }
    .windowResizability(.contentSize)
```

- Positions: `.leading`, `.trailing`, `.above`, `.below` and `.replacing` each take a `WindowProxy`; `.utilityPanel` places the window near the person's hands.
- The system ignores `defaultWindowPlacement` for the first window of an app, which always appears where the person is looking. Later windows appear in front of an existing one with a small offset unless you say otherwise.
- `defaultSize` is a request. The system clamps it to the range `windowResizability` allows, and restoration brings back the last size and position.
- `.windowResizability(.contentSize)` with `frame(minWidth:maxWidth:...)` on the content sets the resizable range. The default for most scenes is `.contentMinSize`: a minimum and no maximum.
- An app cannot set a window's position after it appears. Where a window sits belongs to the person. Size can still change through the content's frame under `.contentSize`, or in UIKit through `requestGeometryUpdate` with `UIWindowScene.GeometryPreferences.Vision`.
- Volumes can opt in to distance scaling with `.defaultWorldScaling(.dynamic)` (visionOS 2).

## 6. Volumes

| Need | API | From |
|---|---|---|
| Keep content level when the volume is tilted | `.volumeWorldAlignment(.gravityAligned)` on the scene | 2.0 |
| React to which side the person views from | `.onVolumeViewpointChange { old, new in }` | 2.0 |
| Limit the sides worth viewing from | `.supportedVolumeViewpoints(.front)` | 2.0 |
| Hide the baseplate glow | `.volumeBaseplateVisibility(.hidden)` | 2.0 |
| Draw decoration outside the bounds | `.preferredWindowClippingMargins(_:_:)` | 26.0 |
| Know whether it is snapped to a surface | `@Environment(\.surfaceSnappingInfo)` | 26.0 |

Every row is a view modifier on the volume's content unless it says otherwise.

Notes for the visionOS 26 additions:

- **Clipping margins** are a request. Read what was granted from `@Environment(\.windowClippingMargins)`. Content in the margin gets no input and the system can clip it at any time, so use it for decoration such as foliage or particles.
- **Surface snapping**: windows snap their back to vertical surfaces, volumes snap their base to horizontal ones. `surfaceSnappingInfo.isSnapped` is always available. `classification` needs `UIWantsDetailedSurfaceInfo` set to `YES` and `NSWorldSensingUsageDescription` in `Info.plist`, plus the person's permission.
- **Presentations** (menus, popovers, sheets, alerts, confirmation dialogs) can come from volumes, volume ornaments and `RealityView` attachments from visionOS 26. `.presentationBreakthroughEffect(_:)` takes `.automatic`, `.subtle`, `.prominent` or `.none` and controls how the presentation shows through 3D content in front of it. Only popovers can turn it off entirely.

## 7. Immersive spaces

| Style | What the person sees | Movement boundary |
|---|---|---|
| `.mixed` | Your content in their room | None; nearby content fades near real objects |
| `.progressive` | A portal they widen with the Digital Crown, default range 120 to 360 degrees | About 1.5 m from where their head started |
| `.full` | Your environment only | About 1.5 m |

Past the boundary the system fades your content and shows passthrough. If people need to walk around, use `.mixed`.

```swift
ImmersiveSpace(id: "theatre") { TheatreSpace() }
    .immersionStyle(selection: $style, in: .progressive(0.2...1.0, initialAmount: 0.5, aspectRatio: .portrait))
    .immersiveEnvironmentBehavior(.coexist)
    .upperLimbVisibility(.visible)
    .persistentSystemOverlays(.hidden)
```

- `.progressive(aspectRatio: .portrait)` (26) suits vertical content and high-motion scenes, because stable surroundings at the sides reduce discomfort.
- `.immersiveEnvironmentBehavior(.coexist)` (26) lets a `.mixed` space stay open beside a system environment. The system may not honour it.
- `.onWorldRecenter { }` (26) runs after the person recentres with the Digital Crown. Reposition world-placed content there.
- `.upperLimbVisibility(.hidden)` hides the person's hands; do this only when you draw virtual hands, and fade those out if hand tracking stops.
- `.preferredSurroundingsEffect(.systemDark)` dims passthrough around your content.
- `RemoteImmersiveSpace` (26) is declared in a macOS app and renders a Metal `CompositorLayer` on the headset. It is a Mac-side API.

## 8. UIKit apps

- Apps built with the visionOS 27 SDK must use the scene-based life cycle. An app-delegate-only app fails to launch.
- From visionOS 26 a UIKit app can add SwiftUI volumes and immersive spaces: write a class conforming to `UIHostingSceneDelegate` with a static `rootScene`, then activate it with `UISceneSessionActivationRequest(hostingDelegateClass:id:)`.

## 9. Known issues

- Calling `openWindow` twice in a row with the same id and value opens two windows (visionOS 26 release notes). Guard with your own state.
- The reference page for `defaultSize` still says a volume's size cannot change after creation; resizable volumes have existed since visionOS 2. Trust the SDK and the behaviour.
