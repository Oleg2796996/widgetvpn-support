import SwiftUI

struct RootLocalizedHost<Content: View>: View {
    let content: () -> Content

    var body: some View {
        content()
    }
}
