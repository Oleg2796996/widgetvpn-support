import SwiftUI
import SwiftData

struct AddReminderView: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var modelContext

    let catId: UUID
    let reminderToEdit: Reminder?

    @State private var title = ""
    @State private var date = Date.now
    @State private var repeats = false
    @State private var repeatInterval: RepeatInterval = .daily

    init(catId: UUID, reminderToEdit: Reminder? = nil) {
        self.catId = catId
        self.reminderToEdit = reminderToEdit
        _title = State(initialValue: reminderToEdit?.title ?? "")
        _date = State(initialValue: reminderToEdit?.date ?? .now)
        _repeats = State(initialValue: reminderToEdit?.repeats ?? false)
        _repeatInterval = State(initialValue: reminderToEdit?.repeatInterval ?? .daily)
    }

    var body: some View {
        Form {
            Section(localized("Reminder")) {
                TextField(localized("Title"), text: $title)
                DatePicker(localized("Date"), selection: $date, displayedComponents: [.date, .hourAndMinute])
                Toggle(localized("Repeat"), isOn: $repeats)
            }

            if repeats {
                Section(localized("Repeat period")) {
                    Picker(localized("Period"), selection: $repeatInterval) {
                        ForEach(RepeatInterval.allCases) { interval in
                            Text(localized(interval.localizationKey)).tag(interval)
                        }
                    }
                    .pickerStyle(.menu)
                }
            }

            Section {
                Button(localized(reminderToEdit == nil ? "Save" : "Update")) {
                    let selectedInterval = repeats ? repeatInterval : nil

                    let reminderTitle = title.isEmpty ? "Reminder" : title

                    if let reminderToEdit {
                        reminderToEdit.title = reminderTitle
                        reminderToEdit.date = date
                        reminderToEdit.repeats = repeats
                        reminderToEdit.repeatInterval = selectedInterval
                        ReminderManager.shared.schedule(reminderToEdit)
                    } else {
                        let reminder = Reminder(
                            catId: catId,
                            title: reminderTitle,
                            date: date,
                            repeats: repeats,
                            repeatInterval: selectedInterval
                        )
                        modelContext.insert(reminder)
                        ReminderManager.shared.schedule(reminder)
                    }
                    dismiss()
                }
                .fontWeight(.semibold)
            }
        }
        .navigationTitle(localized(reminderToEdit == nil ? "New reminder" : "Edit reminder"))
        .toolbar {
            ToolbarItem {
                Button(localized("Cancel")) { dismiss() }
            }
        }
    }
}