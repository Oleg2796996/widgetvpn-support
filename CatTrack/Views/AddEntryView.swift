import SwiftUI
import SwiftData

struct AddEntryView: View {
    @EnvironmentObject private var languageStore: LanguageStore
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext

    let catId: UUID
    let entryToEdit: DiaryEntry?

    @State private var selectedType: EntryType = .food
    @State private var entryDate = Date.now
    @State private var note = ""
    @State private var title = ""
    @State private var value = ""

    init(catId: UUID, entryToEdit: DiaryEntry? = nil) {
        self.catId = catId
        self.entryToEdit = entryToEdit
        _selectedType = State(initialValue: entryToEdit?.type ?? .food)
        _entryDate = State(initialValue: entryToEdit?.date ?? .now)
        _note = State(initialValue: entryToEdit?.details ?? "")
        _title = State(initialValue: entryToEdit?.title ?? "")
        _value = State(initialValue: entryToEdit?.value ?? "")
    }

    var body: some View {
        Form {
            Section(localized("Тип")) {
                Picker(localized("Тип"), selection: $selectedType) {
                    ForEach(selectableTypes, id: \.self) { type in
                        Text(type.title).tag(type)
                    }
                }
                .pickerStyle(.segmented)
            }

            Section(localized("Что записать")) {
                TextField(localized("Кратко"), text: $title)
                    .foregroundStyle(.primary)
                    .textInputAutocapitalization(.sentences)
                    .autocorrectionDisabled(false)

                DatePicker(localized("Дата и время"), selection: $entryDate, displayedComponents: [.date, .hourAndMinute])

                if selectedType == .weight {
                    TextField(localized("Вес"), text: $value)
                        .keyboardType(.decimalPad)
                        .foregroundStyle(.primary)
                } else {
                    TextField(localized("Что случилось?"), text: $note, axis: .vertical)
                        .foregroundStyle(.primary)
                }
            }

            Section {
                Button(localized(entryToEdit == nil ? "Сохранить" : "Обновить")) {
                    let entryTitle = title.isEmpty ? selectedType.title : title

                    if let entryToEdit {
                        entryToEdit.type = selectedType
                        entryToEdit.date = entryDate
                        entryToEdit.title = entryTitle
                        entryToEdit.details = note.isEmpty ? nil : note
                        entryToEdit.value = value.isEmpty ? nil : value
                    } else {
                        let entry = DiaryEntry(
                            catId: catId,
                            type: selectedType,
                            title: entryTitle,
                            date: entryDate,
                            details: note.isEmpty ? nil : note,
                            value: value.isEmpty ? nil : value
                        )
                        modelContext.insert(entry)
                    }

                    dismiss()
                }
                .buttonStyle(.borderedProminent)
                .fontWeight(.semibold)
            }
        }
        .navigationTitle(localized(entryToEdit == nil ? "Новая запись" : "Редактировать запись"))
        .toolbar {
            ToolbarItem {
                Button(localized("Отмена")) { dismiss() }
            }
        }
        .id(languageStore.language.rawValue)
    }

    private var selectableTypes: [EntryType] {
        [.food, .water, .litter, .medicine, .weight]
    }
}
