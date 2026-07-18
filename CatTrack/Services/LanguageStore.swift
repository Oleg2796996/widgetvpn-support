import Foundation

@MainActor
final class AppSettings: ObservableObject {
    static let shared = AppSettings()

    @Published var language: AppLanguage {
        didSet {
            UserDefaults.standard.set(language.rawValue, forKey: Self.storageKey)
            LocalizationManager.shared.apply(language: language)
            reloadToken = UUID()
        }
    }

    @Published private(set) var reloadToken = UUID()

    private static let storageKey = "appLanguage"

    private init() {
        let raw = UserDefaults.standard.string(forKey: Self.storageKey) ?? AppLanguage.system.rawValue
        language = AppLanguage(rawValue: raw) ?? .system
        LocalizationManager.shared.apply(language: language)
    }
}

typealias LanguageStore = AppSettings
