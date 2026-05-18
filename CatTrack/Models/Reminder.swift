import Foundation
import SwiftData

@Model
final class Reminder {
    var id: UUID
    var catId: UUID
    var title: String
    var date: Date
    var repeats: Bool
    var isDone: Bool

    init(catId: UUID, title: String, date: Date, repeats: Bool = false) {
        self.id = UUID()
        self.catId = catId
        self.title = title
        self.date = date
        self.repeats = repeats
        self.isDone = false
    }
}
