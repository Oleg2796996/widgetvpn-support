import SwiftUI

struct OnboardingView: View {
    var body: some View {
        VStack(spacing: 16) {
            Image(systemName: "cat.fill")
                .font(.system(size: 56))
                .foregroundStyle(.green)
            Text("Расскажи про кота")
                .font(.title2.weight(.semibold))
            Text("Имя, возраст, вес и всё важное — в одном месте.")
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
        }
        .padding()
    }
}
