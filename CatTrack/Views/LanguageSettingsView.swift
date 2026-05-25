import SwiftUI

struct LanguageSettingsView: View {
    @EnvironmentObject private var appSettings: AppSettings
    @Environment(\.dismiss) private var dismiss
    @State private var draftLanguage: AppLanguage
    @State private var originalLanguage: AppLanguage
    @State private var selfCheckStatus: String = ""
    @State private var isRunningSelfCheck = false

    init() {
        let language = AppSettings.shared.language
        _draftLanguage = State(initialValue: language)
        _originalLanguage = State(initialValue: language)
    }

    var body: some View {
        NavigationStack {
            Form {
                Section(header: Text(localized("Language")), footer: Text(localized("Language changes apply immediately."))) {
                    Picker(localized("Language"), selection: $draftLanguage) {
                        ForEach(AppLanguage.allCases) { language in
                            Text(localized(language.displayName)).tag(language)
                        }
                    }
                    .pickerStyle(.inline)
                    .onChange(of: draftLanguage) { _, newValue in
                        appSettings.language = newValue
                        runSelfCheck()
                    }
                }

                Section(header: Text(localized("Current language"))) {
                    Text(localized(appSettings.language.displayName))
                    Text(selfCheckStatus)
                        .foregroundStyle(selfCheckStatus.hasPrefix("PASS") ? .green : .red)

                    Button(localized("Run self-check")) {
                        Task { await runFullSelfCheck() }
                    }
                    .disabled(isRunningSelfCheck)
                }
            }
            .navigationTitle(localized("Language"))
            .onAppear {
                originalLanguage = appSettings.language
                draftLanguage = appSettings.language
                runSelfCheck()
            }
            .id(appSettings.reloadToken)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(localized("Cancel")) {
                        appSettings.language = originalLanguage
                        dismiss()
                    }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(localized("OK")) {
                        dismiss()
                    }
                }
            }
        }
    }

    private func runSelfCheck() {
        selfCheckStatus = LocalizationSelfCheck.verify(language: appSettings.language).description
        print("[CatTrack] \(selfCheckStatus)")
    }

    @MainActor
    private func runFullSelfCheck() async {
        isRunningSelfCheck = true
        defer { isRunningSelfCheck = false }

        let original = appSettings.language
        var outputs: [String] = []

        for language in AppLanguage.allCases {
            appSettings.language = language
            draftLanguage = language
            try? await Task.sleep(nanoseconds: 150_000_000)
            outputs.append(LocalizationSelfCheck.verify(language: language).description)
        }

        appSettings.language = original
        draftLanguage = original
        selfCheckStatus = outputs.joined(separator: "\n")
        print("[CatTrack] self-check run:\n\(selfCheckStatus)")
    }
}
