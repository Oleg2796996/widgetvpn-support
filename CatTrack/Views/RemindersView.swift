import SwiftUI

struct RemindersView: View {
    var body: some View {
        NavigationStack {
            EmptyStateView(title: "Напоминаний пока нет", message: "Добавьте кормление, лекарство или прививку.")
                .navigationTitle("Напоминания")
        }
    }
}
