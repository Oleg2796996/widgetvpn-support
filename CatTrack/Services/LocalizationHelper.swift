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

func localized(_ key: String) -> String {
    LocalizationManager.shared.localizedString(for: key)
}
