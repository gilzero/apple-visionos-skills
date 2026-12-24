import ARKit
import RealityKit
import SwiftUI

struct WorkshopSpace: View {
    @State private var tool: Entity?
    @State private var heightLabel = ""
    @State private var isPinching = false
    private let arSession = ARKitSession()
    private let hands = HandTrackingProvider()
    private let world = WorldTrackingProvider()
    private let tracking = SpatialTrackingSession()

    var body: some View {
        VStack {
            Model3D(named: "Wrench")
            Text("Wrench \(heightLabel)")
                .padding()
                .glassBackgroundEffect()
        }
        RealityView { content in
            guard let entity = try? await Entity(named: "Wrench") else { return }
            entity.components.set(InputTargetComponent())
            entity.components.set(CollisionComponent(shapes: [.generateBox(size: [0.2, 0.05, 0.05])]))
            content.add(entity)
            tool = entity
        } update: { _ in
            guard let tool else { return }
            heightLabel = String(format: "%.2f m", tool.observable.position.y)
            tool.position.y = max(tool.observable.position.y, 0.8)
        }
        .gesture(
            DragGesture()
                .targetedToAnyEntity()
                .onChanged { value in
                    value.entity.position = value.convert(value.location3D, from: .local, to: .scene)
                }
        )
        .task {
            _ = await tracking.run(SpatialTrackingSession.Configuration(tracking: [.world, .hand]))
            try? await arSession.run([hands, world])
            for await update in hands.anchorUpdates {
                guard let skeleton = update.anchor.handSkeleton else { continue }
                let thumb = skeleton.joint(.thumbTip)
                let index = skeleton.joint(.indexFingerTip)
                guard thumb.isTracked, index.isTracked else {
                    isPinching = false
                    continue
                }
                let gap = simd_distance(thumb.anchorFromJointTransform.columns.3, index.anchorFromJointTransform.columns.3)
                isPinching = gap < 0.02
            }
        }
    }
}
