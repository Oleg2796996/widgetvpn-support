import SwiftUI
import SwiftData

struct AddEntryView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext

    let catId: UUID
    @State private var selectedType: EntryType = .food
    @State private var note = ""
    @State private var title = ""

    var body: some View {
        Form {
            Picker("Тип", selection: $selectedType) {
                ForEach(EntryType.allCases, id: \.self) { type in
                    Text(type.title).tag(type)
                }
            }

            Section("Что записать") {
                TextField("Кратко", text: $title)
                TextField("Что случилось?", text: $note, axis: .vertical)
            }

            Section {
                Button("Сохранить") {
                    let entryTitle = title.isEmpty ? selectedType.title : title
                    let entry = DiaryEntry(catId: catId, type: selectedType, title: entryTitle, details: note.isEmpty ? nil : note)
                    modelContext.insert(entry)
                    dismiss()
                }
                .fontWeight(.semibold)
            }
        }
        .toolbar {
            ToolbarItem(placement: .topBarLeading) {
                Button("Отмена") { dismiss() }
            }
        }
        .navigationTitle("Новая запись")
    }
}
