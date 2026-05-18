import SwiftUI
import SwiftData

struct CatProfileView: View {
    @Query private var cats: [Cat]
    @Environment(\.modelContext) private var modelContext

    var body: some View {
        NavigationStack {
            Group {
                if let cat = cats.first {
                    CatProfileEditor(cat: cat)
                } else {
                    EmptyStateView(title: "Кота еще нет", message: "Добавьте профиль, чтобы начать дневник.")
                }
            }
            .navigationTitle("Кот")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Новый") {
                        modelContext.insert(Cat(name: "Кот"))
                    }
                }
            }
        }
    }
}

private struct CatProfileEditor: View {
    @Bindable var cat: Cat

    var body: some View {
        Form {
            Section("Профиль") {
                TextField("Имя", text: $cat.name)
                TextField("Порода", text: binding(for: \.
breed))
                DatePicker("Дата рождения", selection: binding(for: \.birthDate, default: .now), displayedComponents: .date)
                if let weight = cat.weight {
                    TextField("Вес", value: binding(for: \.weight, default: weight), format: .number)
                } else {
                    TextField("Вес", value: binding(for: \.weight, default: 0), format: .number)
                }
            }

            Section("Здоровье") {
                TextField("Аллергии", text: binding(for: \.allergies))
                TextField("Ветеринар", text: binding(for: \.vetName))
                TextField("Заметки", text: binding(for: \.notes), axis: .vertical)
            }
        }
    }

    private func binding(for keyPath: ReferenceWritableKeyPath<Cat, String?>) -> Binding<String> {
        Binding(
            get: { cat[keyPath: keyPath] ?? "" },
            set: { cat[keyPath: keyPath] = $0.isEmpty ? nil : $0 }
        )
    }

    private func binding(for keyPath: ReferenceWritableKeyPath<Cat, Double?>, default defaultValue: Double) -> Binding<Double> {
        Binding(
            get: { cat[keyPath: keyPath] ?? defaultValue },
            set: { cat[keyPath: keyPath] = $0 }
        )
    }

    private func binding(for keyPath: ReferenceWritableKeyPath<Cat, Date?>, default defaultValue: Date) -> Binding<Date> {
        Binding(
            get: { cat[keyPath: keyPath] ?? defaultValue },
            set: { cat[keyPath: keyPath] = $0 }
        )
    }
}
