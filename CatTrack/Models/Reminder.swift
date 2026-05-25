import Foundation
import SwiftData
import SwiftUI

@Model
final class Reminder {
    var id: UUID
    var catId: UUID
    var title: String
    var date: Date
    var repeats: Bool
    var repeatIntervalRaw: String?
    var isDone: Bool

    var repeatInterval: RepeatInterval? {
        get { RepeatInterval(rawValue: repeatIntervalRaw ?? "") }
        set { repeatIntervalRaw = newValue?.rawValue }
    }

    init(catId: UUID, title: String, date: Date, repeats: Bool = false, repeatInterval: RepeatInterval? = nil) {
        self.id = UUID()
        self.catId = catId
        self.title = title
        self.date = date
        self.repeats = repeats
        self.repeatIntervalRaw = repeatInterval?.rawValue
        self.isDone = false
    }
}

enum RepeatInterval: String, CaseIterable, Identifiable {
    case daily
    case weekly
    case monthly
    case yearly

    var id: String { rawValue }

    var title: String {
        switch self {
        case .daily: return "Every day"
        case .weekly: return "Weekly"
        case .monthly: return "Monthly"
        case .yearly: return "Yearly"
        }
    }
}
