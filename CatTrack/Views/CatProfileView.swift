import SwiftUI
import SwiftData

struct CatProfileView: View {
    @Query private var cats: [Cat]

    var body: some View {
        NavigationStack {
            if let cat = cats.first {
                Form {
                    Section("Профиль") {
                        TextField("Имя", text: stringBinding(cat, \._name))
                        TextField("Порода", text: optionalBinding(cat, \.breed))
                        TextField("Заметки", text: optionalBinding(cat, \.notes), axis: .vertical)
                    }

                    Section("Здоровье") {
                        TextField("Аллергии", text: optionalBinding(cat, \.allergies), axis: .vertical)
                        TextField("Ветеринар", text: optionalBinding(cat, \.vetName))
                    }
                }
                .navigationTitle("Кот")
            } else {
                EmptyStateView(title: "Кота еще нет", message: "Добавьте профиль, чтобы начать дневник.")
                    .navigationTitle("Кот")
            }
        }
    }

    private func stringBinding(_ cat: Cat, _ keyPath: ReferenceWritableKeyPath<Cat, String>) -> Binding<String> {
        Binding(
            get: { cat[keyPath: keyPath] },
            set: { cat[keyPath: keyPath] = $0 }
        )
    }

    private func optionalBinding(_ cat: Cat, _ keyPath: ReferenceWritableKeyPath<Cat, String?>) -> Binding<String> {
        Binding(
            get: { cat[keyPath: keyPath] ?? "" },
            set: { cat[keyPath: keyPath] = $0.isEmpty ? nil : $0 }
        )
    }
}
