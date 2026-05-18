import SwiftUI

struct CatProfileView: View {
    var body: some View {
        NavigationStack {
            Form {
                Section("Профиль") {
                    Text("Имя кота")
                    Text("Возраст")
                    Text("Вес")
                }
            }
            .navigationTitle("Кот")
        }
    }
}
