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
                TextField("Порода", text: stringBinding(for: \.breed))
                DatePicker("Дата рождения", selection: dateBinding(for: \.birthDate), displayedComponents: .date)
                TextField("Вес", value: doubleBinding(for: \.weight), format: .number)
            }

            Section("Здоровье") {
                TextField("Аллергии", text: stringBinding(for: \.allergies), axis: .vertical)
                TextField("Ветеринар", text: stringBinding(for: \.vetName))
                TextField("Заметки", text: stringBinding(for: \.notes), axis: .vertical)
            }
        }
    }

    private func stringBinding(for keyPath: ReferenceWritableKeyPath<Cat, String?>) -> Binding<String> {
        Binding(
            get: { cat[keyPath: keyPath] ?? "" },
            set: { cat[keyPath: keyPath] = $0.isEmpty ? nil : $0 }
        )
    }

    private func doubleBinding(for keyPath: ReferenceWritableKeyPath<Cat, Double?>) -> Binding<Double> {
        Binding(
            get: { cat[keyPath: keyPath] ?? 0 },
            set: { cat[keyPath: keyPath] = $0 == 0 ? nil : $0 }
        )
    }

    private func dateBinding(for keyPath: ReferenceWritableKeyPath<Cat, Date?>) -> Binding<Date> {
        Binding(
            get: { cat[keyPath: keyPath] ?? .now },
            set: { cat[keyPath: keyPath] = $0 }
        )
    }
}
