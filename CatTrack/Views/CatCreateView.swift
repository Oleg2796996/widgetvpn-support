import SwiftUI
import SwiftData

struct CatCreateView: View {
    @EnvironmentObject private var languageStore: LanguageStore
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext

    @State private var name = "Кот"

    var body: some View {
        NavigationStack {
            Form {
                Section(localized("Создание кота")) {
                    TextField(localized("Имя"), text: $name)
                }
            }
            .navigationTitle(localized("Новый кот"))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(localized("Отмена")) { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(localized("Создать")) {
                        let cat = Cat(name: name.isEmpty ? "Кот" : name)
                        modelContext.insert(cat)
                        try? modelContext.save()
                        dismiss()
                    }
                }
            }
        }
        .id(languageStore.language.rawValue)
    }
}
