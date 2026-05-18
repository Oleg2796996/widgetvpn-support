import Foundation
import SwiftData

enum EntryType: String, Codable, CaseIterable {
    case food, water, litter, medicine, photo, symptom, mood, note

    var title: String {
        switch self {
        case .food: return "Ел"
        case .water: return "Пил"
        case .litter: return "Туалет"
        case .medicine: return "Лекарство"
        case .photo: return "Фото"
        case .symptom: return "Симптом"
        case .mood: return "Настроение"
        case .note: return "Заметка"
        }
    }
}

@Model
final class DiaryEntry {
    var id: UUID
    var catId: UUID
    var date: Date
    var typeRaw: String
    var title: String
    var details: String?
    var value: String?

    init(catId: UUID, type: EntryType, title: String, details: String? = nil, value: String? = nil) {
        self.id = UUID()
        self.catId = catId
        self.date = .now
        self.typeRaw = type.rawValue
        self.title = title
        self.details = details
        self.value = value
    }

    var type: EntryType {
        get { EntryType(rawValue: typeRaw) ?? .note }
        set { typeRaw = newValue.rawValue }
    }
}
