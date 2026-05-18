import SwiftUI

struct HomeView: View {
    var body: some View {
        TabView {
            NavigationStack {
                ScrollView {
                    VStack(alignment: .leading, spacing: 16) {
                        CatCard(name: "Кот", subtitle: "Дневник здоровья и привычек")

                        VStack(alignment: .leading, spacing: 12) {
                            Text("Сегодня")
                                .font(.headline)
                            HStack(spacing: 10) {
                                StatusChip(title: "Ел", isDone: true)
                                StatusChip(title: "Пил", isDone: true)
                                StatusChip(title: "Туалет", isDone: false)
                                StatusChip(title: "Лекарство", isDone: false)
                            }
                        }

                        VStack(alignment: .leading, spacing: 12) {
                            Text("Быстрые действия")
                                .font(.headline)
                            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 12) {
                                QuickActionButton(title: "Ел", systemImage: "fork.knife")
                                QuickActionButton(title: "Пил", systemImage: "drop")
                                QuickActionButton(title: "Туалет", systemImage: "trash")
                                QuickActionButton(title: "Фото", systemImage: "camera")
                            }
                        }

                        VStack(alignment: .leading, spacing: 12) {
                            Text("Последние записи")
                                .font(.headline)
                            EmptyStateView(title: "Пока записей нет", message: "Добавьте первую запись, чтобы начать дневник.")
                        }
                    }
                    .padding()
                }
                .navigationTitle("CatTrack")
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
}
