import SwiftUI
import SwiftData

struct HomeView: View {
    @EnvironmentObject private var languageStore: LanguageStore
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
                            name: currentCat?.name ?? localized("Кот"),
                            subtitle: currentCat == nil ? localized("Добавьте профиль во вкладке Кот") : localized("Милый дневник на каждый день"),
                            photoData: currentCat?.photoData
                        )

                        VStack(alignment: .leading, spacing: 12) {
                            Text(localized("Сегодня"))
                                .font(.headline)
                            LazyVGrid(columns: [GridItem(.flexible(), spacing: 10), GridItem(.flexible(), spacing: 10)], spacing: 10) {
                                StatusChip(title: localized("Ел"), isDone: didLogToday(.food))
                                StatusChip(title: localized("Пил"), isDone: didLogToday(.water))
                                StatusChip(title: localized("Туалет"), isDone: didLogToday(.litter))
                                StatusChip(title: localized("Лекарство"), isDone: didLogToday(.medicine))
                            }
                        }

                        VStack(alignment: .leading, spacing: 12) {
                            Text(localized("Быстрые действия"))
                                .font(.headline)
                            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                                QuickActionButton(title: localized("Ел"), systemImage: "fork.knife") {
                                    addQuickEntry(type: .food)
                                }
                                QuickActionButton(title: localized("Пил"), systemImage: "drop") {
                                    addQuickEntry(type: .water)
                                }
                                QuickActionButton(title: localized("Туалет"), systemImage: "tray.fill") {
                                    addQuickEntry(type: .litter)
                                }
                                QuickActionButton(title: localized("Лекарство"), systemImage: "pills.fill") {
                                    addQuickEntry(type: .medicine)
                                }
                            }
                        }

                        VStack(alignment: .leading, spacing: 12) {
                            Text(localized("Последние записи"))
                                .font(.headline)
                            if entries.isEmpty {
                                EmptyStateView(title: localized("Пока записей нет"), message: localized("Добавьте первую запись, и тут появится история кота."))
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
                                                    .foregroundStyle(.red)
                                            }
                                            .buttonStyle(.plain)
                                        }
                                        .frame(maxWidth: .infinity, alignment: .leading)
                                        .padding()
                                        .background(Color.gray.opacity(0.08), in: RoundedRectangle(cornerRadius: 18, style: .continuous))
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
                        Button(localized("Новая запись")) {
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
                        EmptyStateView(title: localized("Кота нет"), message: localized("Сначала создайте профиль во вкладке Кот."))
                    }
                }
            }
            .tabItem { Label(localized("Главная"), systemImage: "house") }

            DiaryView()
                .tabItem { Label(localized("Дневник"), systemImage: "list.bullet") }

            RemindersView()
                .tabItem { Label(localized("Напоминания"), systemImage: "bell") }

            CatProfileView()
                .tabItem { Label(localized("Кот"), systemImage: "cat") }

            ReportsView()
                .tabItem { Label(localized("Отчеты"), systemImage: "chart.line.uptrend.xyaxis") }
        }
        .id(languageStore.language.rawValue)
        .environment(\.locale, languageStore.language.locale)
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
