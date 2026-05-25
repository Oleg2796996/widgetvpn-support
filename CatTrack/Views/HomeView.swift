import SwiftUI
import SwiftData

struct HomeView: View {
    @EnvironmentObject private var appSettings: AppSettings
    @Environment(\.modelContext) private var modelContext
    @Query private var cats: [Cat]
    @Query(sort: [SortDescriptor(\DiaryEntry.date, order: .reverse)]) private var entries: [DiaryEntry]
    @State private var showAddEntry = false
    @State private var showLanguageSettings = false

    var body: some View {
        TabView {
            NavigationStack {
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                            CatCard(
                                name: currentCat?.name ?? localized("Cat"),
                                subtitle: currentCat == nil ? localized("Add a profile in the Cat tab") : localized("A cute diary for every day"),
                                photoData: currentCat?.photoData
                            )

                            VStack(alignment: .leading, spacing: 12) {
                                Text(localized("Today"))
                                    .font(.headline)

                                LazyVGrid(columns: [GridItem(.flexible(), spacing: 10), GridItem(.flexible(), spacing: 10)], spacing: 10) {
                                    StatusChip(title: localized("Ate"), isDone: didLogToday(.food))
                                    StatusChip(title: localized("Drank"), isDone: didLogToday(.water))
                                    StatusChip(title: localized("Litter"), isDone: didLogToday(.litter))
                                    StatusChip(title: localized("Medicine"), isDone: didLogToday(.medicine))
                                }
                            }

                            VStack(alignment: .leading, spacing: 12) {
                                Text(localized("Quick actions"))
                                    .font(.headline)

                                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                                    QuickActionButton(title: localized("Ate"), systemImage: "fork.knife") { addQuickEntry(type: .food) }
                                    QuickActionButton(title: localized("Drank"), systemImage: "drop") { addQuickEntry(type: .water) }
                                    QuickActionButton(title: localized("Litter"), systemImage: "tray.fill") { addQuickEntry(type: .litter) }
                                    QuickActionButton(title: localized("Medicine"), systemImage: "pills.fill") { addQuickEntry(type: .medicine) }
                                }
                            }

                            VStack(alignment: .leading, spacing: 12) {
                                Text(localized("Recent entries"))
                                    .font(.headline)

                                if entries.isEmpty {
                                    EmptyStateView(
                                        title: localized("No entries yet"),
                                        message: localized("Add your first entry and your cat's story will appear here.")
                                    )
                                } else {
                                    VStack(spacing: 10) {
                                        ForEach(entries.prefix(3)) { entry in
                                            HStack(alignment: .top, spacing: 12) {
                                                if let data = entry.photoData, let image = UIImage(data: data) {
                                                    Image(uiImage: image)
                                                        .resizable()
                                                        .scaledToFill()
                                                        .frame(width: 52, height: 52)
                                                        .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
                                                }

                                                VStack(alignment: .leading, spacing: 4) {
                                                    Text(entry.title)
                                                        .font(.headline)
                                                    Text(entry.type.title)
                                                        .font(.subheadline)
                                                        .foregroundStyle(.secondary)
                                                    Text(entry.date.formatted(date: .abbreviated, time: .shortened))
                                                        .font(.caption)
                                                        .foregroundStyle(.secondary)
                                                }

                                                Spacer()

                                                Button {
                                                    modelContext.delete(entry)
                                                } label: {
                                                    Image(systemName: "trash")
                                                        .foregroundStyle(.blue)
                                                }
                                                .buttonStyle(.plain)
                                            }
                                            .frame(maxWidth: .infinity, alignment: .leading)
                                            .padding()
                                            .background(Color.red.opacity(0.08), in: RoundedRectangle(cornerRadius: 18, style: .continuous))
                                        }
                                    }
                                }
                            }
                    }
                    .padding()
                }
                .navigationTitle(localized("CatTrack"))
                .toolbar {
                        ToolbarItem(placement: .topBarLeading) {
                            Button {
                                showLanguageSettings = true
                            } label: {
                                Image(systemName: "globe")
                            }
                        }

                        ToolbarItem {
                            Button(localized("New entry")) {
                                showAddEntry = true
                            }
                        }
                }
                .sheet(isPresented: $showLanguageSettings) {
                    LanguageSettingsView()
                }
                .sheet(isPresented: $showAddEntry) {
                    if let currentCat {
                        NavigationStack {
                            AddEntryView(catId: currentCat.id)
                        }
                    } else {
                        EmptyStateView(
                            title: localized("No cat"),
                            message: localized("Сначала создайте профиль во вкладке Кот.")
                        )
                    }
                }
            }
            .tabItem { Label(localized("Home"), systemImage: "house") }

            DiaryView()
                .tabItem { Label(localized("Diary"), systemImage: "list.bullet") }

            RemindersView()
                .tabItem { Label(localized("Reminders"), systemImage: "bell") }

            CatProfileView()
                .tabItem { Label(localized("Cat"), systemImage: "cat") }

            ReportsView()
                .tabItem { Label(localized("Reports"), systemImage: "chart.line.uptrend.xyaxis") }
        }
        .environment(\.locale, appSettings.language.locale)
        .id(appSettings.reloadToken)
    }

    private var currentCat: Cat? { cats.first }

    private func didLogToday(_ type: EntryType) -> Bool {
        let calendar = Calendar.current
        return entries.contains { entry in
            entry.type == type && calendar.isDateInToday(entry.date)
        }
    }

    private func addQuickEntry(type: EntryType) {
        guard let cat = currentCat else { return }
        modelContext.insert(DiaryEntry(catId: cat.id, type: type, title: type.title, date: .now))
    }
}
