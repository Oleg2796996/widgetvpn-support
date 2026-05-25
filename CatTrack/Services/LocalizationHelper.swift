import Foundation

@MainActor
final class LocalizationManager {
    static let shared = LocalizationManager()
    private(set) var bundle: Bundle = .main

    func apply(language: AppLanguage) {
        guard language != .system else {
            bundle = .main
            return
        }

        if let url = bundleURL(for: language), let bundle = Bundle(path: url.path) {
            self.bundle = bundle
        } else if let url = bundleURL(for: language), let bundle = Bundle(url: url) {
            self.bundle = bundle
        } else {
            bundle = .main
        }
    }

    func localizedString(for key: String) -> String {
        bundle.localizedString(forKey: key, value: key, table: nil)
    }

    private func bundleURL(for language: AppLanguage) -> URL? {
        let fileManager = FileManager.default
        let candidates: [URL?] = [
            Bundle.main.resourceURL?.appendingPathComponent("Localization/\(language.rawValue).lproj"),
            Bundle.main.resourceURL?.appendingPathComponent("\(language.rawValue).lproj"),
            Bundle.main.url(forResource: language.rawValue, withExtension: "lproj", subdirectory: "Localization"),
            Bundle.main.url(forResource: language.rawValue, withExtension: "lproj")
        ]

        for url in candidates.compactMap({ $0 }) where fileManager.fileExists(atPath: url.path) {
            return url
        }

        if let resourceURL = Bundle.main.resourceURL,
           let enumerator = fileManager.enumerator(at: resourceURL, includingPropertiesForKeys: [.isDirectoryKey], options: [.skipsHiddenFiles]) {
            for case let url as URL in enumerator where url.lastPathComponent == "\(language.rawValue).lproj" {
                return url
            }
        }

        return nil
    }
}

private let localizationKeyAliases: [String: String] = [
    " кг": " kg",
    "%.1f кг": "%.1f kg",
    "Аллергии": "Allergies",
    "Английский": "English",
    "Будут удалены все записи и напоминания. Это действие нельзя отменить.": "All entries and reminders will be deleted. This action can't be undone.",
    "Быстрые действия": "Quick actions",
    "Вес": "Weight",
    "Ветеринар": "Vet",
    "Вместо": "Instead",
    "Главная": "Home",
    "Готово": "Done",
    "Дата": "Date",
    "Дата и время": "Date and time",
    "Дата рождения": "Birth date",
    "Дневник": "Diary",
    "Добавить напоминание": "Add reminder",
    "Добавить фото": "Add photo",
    "Добавьте записи веса, и здесь появится график.": "Add weight entries and the chart will appear here.",
    "Добавьте кормление, лекарство или прививку.": "Add feeding, medicine, or a vaccine.",
    "Добавьте первую запись, и тут появится история кота.": "Add your first entry and your cat's story will appear here.",
    "Добавьте первую запись, чтобы появился дневник.": "Add your first entry to start the diary.",
    "Добавьте профиль во вкладке Кот": "Add a profile in the Cat tab",
    "Добавьте профиль, чтобы начать дневник.": "Add a profile to start the diary.",
    "Еда, вода, туалет, лекарства и фото": "Food, water, litter, medicine, and photos",
    "Ел": "Ate",
    "Заметка": "Note",
    "Заметки": "Notes",
    "Записать": "Log",
    "Записей": "Entries",
    "Записывайте в один тап": "Log with one tap",
    "Здоровье": "Health",
    "Изменить фото": "Change photo",
    "Имя": "Name",
    "Имя, возраст, вес и всё важное — в одном месте.": "Name, age, weight, and everything important in one place.",
    "Имя, возраст, вес и фото": "Name, age, weight, and a photo",
    "Имя, возраст, вес и фото — всё важное в одном месте.": "Name, age, weight, and a photo — everything important in one place.",
    "История": "History",
    "Каждый день": "Every day",
    "Как только появятся записи, здесь будут графики и PDF.": "Once you add entries, charts and PDF exports will appear here.",
    "Кот": "Cat",
    "Кота еще нет": "No cat yet",
    "Кота нет": "No cat",
    "Котов": "Cats",
    "Кратко": "Short title",
    "Лекарство": "Medicine",
    "Милый дневник на каждый день": "A cute diary for every day",
    "Название": "Title",
    "Напоминание": "Reminder",
    "Напоминаний": "Reminders",
    "Напоминаний пока нет": "No reminders yet",
    "Напоминания": "Reminders",
    "Напоминания привязываются к профилю кота": "Reminders are tied to the cat profile",
    "Напоминания привязываются к профилю кота.": "Reminders are tied to the cat profile.",
    "Напоминания, симптомы и история": "Reminders, symptoms, and history",
    "Настроение": "Mood",
    "Начать": "Start",
    "Не готово": "Not done",
    "Не забывайте важное": "Don't forget what's important",
    "Новая запись": "New entry",
    "Новое напоминание": "New reminder",
    "Новый": "New",
    "Новый кот": "New cat",
    "ОК": "OK",
    "Обновить": "Update",
    "Отмена": "Cancel",
    "Отчетов еще мало": "Not enough reports yet",
    "Отчеты": "Reports",
    "Период": "Period",
    "Период повторения": "Repeat period",
    "Пил": "Drank",
    "Повторять": "Repeat",
    "Пока записей нет": "No entries yet",
    "Пока напоминаний нет": "No reminders yet",
    "Пока тут тихо": "It's quiet here",
    "Порода": "Breed",
    "Последние записи": "Recent entries",
    "Последний вес": "Last weight",
    "Профиль": "Profile",
    "Раз в год": "Yearly",
    "Раз в месяц": "Monthly",
    "Раз в неделю": "Weekly",
    "Расскажите о коте": "Tell us about your cat",
    "Редактировать": "Edit",
    "Редактировать запись": "Edit entry",
    "Редактировать напоминание": "Edit reminder",
    "Русский": "Russian",
    "Сегодня": "Today",
    "Симптом": "Symptom",
    "Системный": "System",
    "Смена языка применяется после нажатия ОК.": "Language changes after tapping OK.",
    "Сначала создайте кота": "Create a cat first",
    "Сначала создайте профиль": "Create a profile first",
    "Создание кота": "Cat setup",
    "Создать": "Create",
    "Сохранить": "Save",
    "Тип": "Type",
    "Туалет": "Litter",
    "Удалить": "Delete",
    "Удалить кота": "Delete cat",
    "Удалить кота?": "Delete cat?",
    "Удалить фото": "Delete photo",
    "Фото": "Photo",
    "Французский": "French",
    "Что записать": "What to log",
    "Что случилось?": "What happened?",
    "Язык": "Language",
    "Язык кота": "Cat language",
]

func localized(_ key: String) -> String {
    let normalizedKey = localizationKeyAliases[key] ?? key
    return LocalizationManager.shared.localizedString(for: normalizedKey)
}
