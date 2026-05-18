import SwiftUI

struct ReportsView: View {
    var body: some View {
        NavigationStack {
            EmptyStateView(title: "Отчетов еще мало", message: "Как только появятся записи, здесь будут графики и PDF.")
                .navigationTitle("Отчеты")
        }
    }
}
