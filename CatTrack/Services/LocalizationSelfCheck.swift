import Foundation

struct LocalizationSelfCheckResult: CustomStringConvertible {
    let language: AppLanguage
    let passed: Bool
    let failures: [String]

    var description: String {
        if passed {
            return "PASS: \(language.rawValue)"
        } else {
            return "FAIL: \(language.rawValue) — \(failures.joined(separator: "; "))"
        }
    }
}

@MainActor
enum LocalizationSelfCheck {
    static func verify(language: AppLanguage) -> LocalizationSelfCheckResult {
        let expectations: [String: String]
        switch language {
        case .system:
            expectations = [
                "Hello": "Hello",
                "Language": "Language",
                "Change language": "Change language"
            ]
        case .en:
            expectations = [
                "Hello": "Hello",
                "Language": "Language",
                "Change language": "Change language"
            ]
        case .ru:
            expectations = [
                "Hello": "Привет",
                "Language": "Язык",
                "Change language": "Сменить язык",
                "Home": "Главная",
                "No cat": "Кота нет"
            ]
        case .fr:
            expectations = [
                "Hello": "Bonjour",
                "Language": "Langue",
                "Change language": "Changer la langue",
                "Home": "Accueil",
                "No cat": "Pas de chat"
            ]
        }

        let failures = expectations.compactMap { key, expected in
            let actual = localized(key, language: language)
            return actual == expected ? nil : "\(key)=\(actual) != \(expected)"
        }

        return LocalizationSelfCheckResult(language: language, passed: failures.isEmpty, failures: failures)
    }
}
