import Foundation
import SwiftUI

enum AppLanguage: String, CaseIterable, Identifiable {
    case system
    case ru
    case en
    case fr

    var id: String { rawValue }

    var locale: Locale {
        switch self {
        case .system: return .autoupdatingCurrent
        case .ru: return Locale(identifier: "ru")
        case .en: return Locale(identifier: "en")
        case .fr: return Locale(identifier: "fr")
        }
    }

    var displayName: String {
        switch self {
        case .system: return "System"
        case .ru: return "Russian"
        case .en: return "English"
        case .fr: return "French"
        }
    }
}
