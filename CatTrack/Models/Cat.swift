import Foundation
import SwiftData

@Model
final class Cat {
    var id: UUID
    var name: String
    var breed: String?
    var birthDate: Date?
    var weight: Double?
    var notes: String?
    var allergies: String?
    var vetName: String?

    init(name: String, breed: String? = nil) {
        self.id = UUID()
        self.name = name
        self.breed = breed
    }
}
