import SwiftUI

struct LocalizationLabView: View {
    @EnvironmentObject private var appSettings: AppSettings

    var body: some View {
        NavigationStack {
            VStack(spacing: 20) {
                Text(appSettings.language.rawValue.uppercased())
                    .font(.system(size: 44, weight: .bold, design: .rounded))
                    .monospacedDigit()

                Picker(localized("Language"), selection: $appSettings.language) {
                    ForEach(AppLanguage.allCases) { language in
                        Text(language.displayName).tag(language)
                    }
                }
                .pickerStyle(.segmented)

                RoundedRectangle(cornerRadius: 20, style: .continuous)
                    .fill(color(for: appSettings.language).opacity(0.25))
                    .frame(height: 120)
                    .overlay(
                        Text(label(for: appSettings.language))
                            .font(.title2.bold())
                    )

                Button(localized("Change language")) {
                    appSettings.language = nextLanguage()
                }

                Text(localized("If this changes, SwiftUI is repainting correctly."))
                    .multilineTextAlignment(.center)
                    .foregroundStyle(.secondary)

                GroupBox(label: Text(localized("Current language"))) {
                    VStack(alignment: .leading, spacing: 8) {
                        Text(appSettings.language.displayName)
                        Text(appSettings.language.locale.identifier)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                }
            }
            .padding()
            .navigationTitle(localized("Language"))
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button(localized("Done")) {
                        // sheet handles dismissal
                    }
                }
            }
        }
        .id(appSettings.reloadToken)
    }

    private func nextLanguage() -> AppLanguage {
        switch appSettings.language {
        case .system: return .en
        case .en: return .ru
        case .ru: return .fr
        case .fr: return .system
        }
    }

    private func label(for language: AppLanguage) -> String {
        switch language {
        case .system: return "SYSTEM"
        case .ru: return "РУССКИЙ"
        case .en: return "ENGLISH"
        case .fr: return "FRANÇAIS"
        }
    }

    private func color(for language: AppLanguage) -> Color {
        switch language {
        case .system: return .gray
        case .ru: return .red
        case .en: return .blue
        case .fr: return .green
        }
    }
}
