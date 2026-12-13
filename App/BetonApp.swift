import SwiftUI
import WebKit

@main
struct BetonApp: App {
    var body: some Scene {
        WindowGroup {
            GameView()
                .ignoresSafeArea()
                .background(Color(red: 0.043, green: 0.043, blue: 0.043))
                .preferredColorScheme(.dark)
        }
    }
}

/// Celá hra je jeden HTML soubor (web/index.html) přibalený přímo v aplikaci — funguje i bez internetu.
struct GameView: UIViewRepresentable {
    func makeUIView(context: Context) -> WKWebView {
        let cfg = WKWebViewConfiguration()
        cfg.allowsInlineMediaPlayback = true
        cfg.mediaTypesRequiringUserActionForPlayback = []
        cfg.websiteDataStore = .default()          // ukládání kreditu, nastavení a skóre

        let web = WKWebView(frame: .zero, configuration: cfg)
        let bg = UIColor(red: 0.043, green: 0.043, blue: 0.043, alpha: 1)
        web.isOpaque = false
        web.backgroundColor = bg
        web.scrollView.backgroundColor = bg
        web.scrollView.bounces = false
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.allowsBackForwardNavigationGestures = false
        if #available(iOS 16.4, *) { web.isInspectable = true }

        if let url = Bundle.main.url(forResource: "index", withExtension: "html", subdirectory: "web") {
            web.loadFileURL(url, allowingReadAccessTo: url.deletingLastPathComponent())
        }
        return web
    }

    func updateUIView(_ uiView: WKWebView, context: Context) {}
}
