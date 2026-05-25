import Foundation
import SwiftData
import SwiftUI

enum EntryType: String, Codable, CaseIterable {
    case food, water, litter, medicine, photo, symptom, mood, note, weight

    var title: String {
        switch self {
        case .food: return "Ate"
        case .water: return "Drank"
        case .litter: return "Litter"
        case .medicine: return "Medicine"
        case .photo: return "Photo"
        case .symptom: return "Symptom"
        case .mood: return "Mood"
        case .note: return "Note"
        case .weight: return "Weight"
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
    var photoData: Data?

    init(catId: UUID, type: EntryType, title: String, date: Date = .now, details: String? = nil, value: String? = nil, photoData: Data? = nil) {
        self.id = UUID()
        self.catId = catId
        self.date = date
        self.typeRaw = type.rawValue
        self.title = title
        self.details = details
        self.value = value
        self.photoData = photoData
    }

    var type: EntryType {
        get { EntryType(rawValue: typeRaw) ?? .note }
        set { typeRaw = newValue.rawValue }
    }
}
