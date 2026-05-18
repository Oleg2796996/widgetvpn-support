import SwiftUI

struct StatusChip: View {
    let title: String
    let isDone: Bool

    var body: some View {
        Text(title)
            .font(.footnote.weight(.medium))
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(isDone ? Color.green.opacity(0.16) : Color.gray.opacity(0.12), in: Capsule())
            .foregroundStyle(isDone ? .green : .secondary)
    }
}
