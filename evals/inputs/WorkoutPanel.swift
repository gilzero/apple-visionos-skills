import SwiftUI
import ARKit

struct WorkoutPanel: View {
    @State private var isPreviewing = false
    @State private var reps = 0
    private let session = ARKitSession()
    private let hands = HandTrackingProvider()

    var body: some View {
        VStack(spacing: 4) {
            Text("Reps: \(reps)")
                .font(.system(size: 10, weight: .thin))

            HStack(spacing: 4) {
                ForEach(["play.fill", "pause.fill", "forward.fill", "stop.fill"], id: \.self) { symbol in
                    Button(action: {}) {
                        Image(systemName: symbol)
                            .frame(width: 28, height: 28)
                    }
                    .buttonStyle(.plain)
                }
            }

            Image("exercise-thumbnail")
                .resizable()
                .frame(width: UIScreen.main.bounds.width * 0.4, height: 200)
                .onHover { hovering in
                    if hovering { startPreview() }
                }
        }
        .padding()
        .glassEffect()
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Color.black)
        .task {
            try? await session.run([hands])
            for await update in hands.anchorUpdates {
                if update.anchor.handSkeleton?.joint(.indexFingerTip).isTracked == true {
                    reps += 1
                }
            }
        }
    }

    private func startPreview() {
        isPreviewing = true
    }
}
