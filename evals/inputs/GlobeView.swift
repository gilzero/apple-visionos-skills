import SwiftUI
import RealityKit

struct GlobeView: View {
    @State private var selected = false
    @State private var globe: Entity?

    var body: some View {
        RealityView { content in
            let globe = try! await Entity(named: "Globe")
            globe.position = [0, 0, 0]
            content.add(globe)
            self.globe = globe
        } update: { content in
            if let globe {
                globe.scale = selected ? [1.2, 1.2, 1.2] : [1, 1, 1]
            }
        }
        .gesture(
            TapGesture()
                .targetedToAnyEntity()
                .onEnded { value in
                    selected.toggle()
                }
        )
        .overlay(alignment: .bottom) {
            Text(selected ? "Selected" : "Tap the globe")
                .padding()
                .glassEffect()
        }
    }
}
