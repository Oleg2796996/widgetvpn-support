import SwiftUI
import SwiftData

struct DiaryView: View {
    @Query(sort: [SortDescriptor(\DiaryEntry.date, order: .reverse)]) private var entries: [DiaryEntry]

    var body: some View {
        NavigationStack {
            Group {
                if entries.isEmpty {
                    EmptyStateView(title: "Пока тут тихо", message: "Добавьте первую запись, чтобы появился дневник.")
                } else {
                    List(entries) { entry in
                        VStack(alignment: .leading, spacing: 6) {
                            Text(entry.title)
                                .font(.headline)
                            Text(entry.type.title)
                                .font(.subheadline)
                                .foregroundStyle(.secondary)
                            if let details = entry.details, !details.isEmpty {
                                Text(details)
                                    .font(.footnote)
                                    .foregroundStyle(.secondary)
                            }
                        }
                        .padding(.vertical, 6)
                    }
                    .listStyle(.plain)
                }
            }
            .navigationTitle("Дневник")
        }
    }
}
