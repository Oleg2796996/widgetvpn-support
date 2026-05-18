import SwiftUI

struct AddEntryView: View {
    @State private var selectedType: EntryType = .food
    @State private var note = ""

    var body: some View {
        Form {
            Picker("Тип", selection: $selectedType) {
                ForEach(EntryType.allCases, id: \.self) { type in
                    Text(type.title).tag(type)
                }
            }
            Section("Заметка") {
                TextField("Что случилось?", text: $note, axis: .vertical)
            }
        }
        .navigationTitle("Новая запись")
    }
}
