import SwiftUI
import SwiftData

struct HomeView: View {
    @Environment(\.modelContext) private var modelContext
    @Query private var cats: [Cat]
    @Query(sort: [SortDescriptor(\DiaryEntry.date, order: .reverse)]) private var entries: [DiaryEntry]
    @State private var showAddEntry = false

    var body: some View {
        TabView {
            NavigationStack {
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        CatCard(
                            name: currentCat?.name ?? "Кот",
                            subtitle: "Милый дневник на каждый день"
                        )

                        VStack(alignment: .leading, spacing: 12) {
                            Text("Быстрые действия")
                                .font(.headline)
                            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 12) {
                                QuickActionButton(title: "Ел", systemImage: "fork.knife") {
                                    addQuickEntry(type: .food)
                                }
                                QuickActionButton(title: "Пил", systemImage: "drop") {
                                    addQuickEntry(type: .water)
                                }
                                QuickActionButton(title: "Туалет", systemImage: "trash") {
                                    addQuickEntry(type: .litter)
                                }
                                QuickActionButton(title: "Фото", systemImage: "camera") {
                                    addQuickEntry(type: .photo)
                                }
                            }
                        }

                        VStack(alignment: .leading, spacing: 12) {
                            Text("Последние записи")
                                .font(.headline)
                            if entries.isEmpty {
                                EmptyStateView(title: "Пока записей нет", message: "Добавьте первую запись, и тут появится история кота.")
                            } else {
                                VStack(spacing: 10) {
                                    ForEach(entries.prefix(3)) { entry in
                                        VStack(alignment: .leading, spacing: 4) {
                                            Text(entry.title)
                                                .font(.headline)
                                            Text(entry.type.title)
                                                .font(.subheadline)
                                                .foregroundStyle(.secondary)
                                        }
                                        .frame(maxWidth: .infinity, alignment: .leading)
                                        .padding()
                                        .background(Color(.secondarySystemBackground), in: RoundedRectangle(cornerRadius: 18, style: .continuous))
                                    }
                                }
                            }
                        }
                    }
                    .padding()
                }
                .navigationTitle("CatTrack")
                .toolbar {
                    ToolbarItem(placement: .topBarTrailing) {
                        Button("Записать") {
                            showAddEntry = true
                        }
                    }
                }
                .sheet(isPresented: $showAddEntry) {
                    if let currentCat {
                        NavigationStack {
                            AddEntryView(catId: currentCat.id)
                        }
                    } else {
                        EmptyStateView(title: "Кота нет", message: "Сначала создайте профиль.")
                    }
                }
                .task {
                    seedCatIfNeeded()
                }
            }
            .tabItem { Label("Главная", systemImage: "house") }

            DiaryView()
                .tabItem { Label("Дневник", systemImage: "list.bullet") }

            RemindersView()
                .tabItem { Label("Напоминания", systemImage: "bell") }

            CatProfileView()
                .tabItem { Label("Кот", systemImage: "cat") }

            ReportsView()
                .tabItem { Label("Отчеты", systemImage: "chart.line.uptrend.xyaxis") }
        }
    }

    private var currentCat: Cat? {
        cats.first
    }

    private func seedCatIfNeeded() {
        guard cats.isEmpty else { return }
        modelContext.insert(Cat(name: "Кот"))
    }

    private func addQuickEntry(type: EntryType) {
        guard let cat = currentCat else { return }
        modelContext.insert(DiaryEntry(catId: cat.id, type: type, title: type.title))
    }
}
