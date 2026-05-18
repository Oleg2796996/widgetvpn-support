import SwiftUI

struct DiaryView: View {
    var body: some View {
        NavigationStack {
            EmptyStateView(title: "Пока тут тихо", message: "Добавьте первую запись, чтобы появился дневник.")
                .navigationTitle("Дневник")
        }
    }
}
