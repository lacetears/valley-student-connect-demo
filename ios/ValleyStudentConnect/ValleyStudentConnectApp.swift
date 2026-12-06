import SwiftUI
import WebKit

@main
struct ValleyStudentConnectApp: App {
    var body: some Scene {
        WindowGroup {
            PortalView()
                .tint(Color(red: 0.20, green: 0.32, blue: 0.70))
        }
    }
}

enum DemoRole: String, CaseIterable, Hashable {
    case family = "Family"
    case staff = "School Staff"
}

enum TicketStatus: String, Codable {
    case open = "Open"
    case reviewing = "In Review"
    case resolved = "Resolved"

    var symbol: String {
        switch self {
        case .open: return "envelope"
        case .reviewing: return "checklist"
        case .resolved: return "checkmark.circle.fill"
        }
    }

    var color: Color {
        switch self {
        case .open: return .orange
        case .reviewing: return .blue
        case .resolved: return .green
        }
    }
}

struct TicketEvent: Codable, Identifiable {
    let id: UUID
    let status: TicketStatus
    let date: Date

    init(status: TicketStatus, date: Date = .now) {
        id = UUID()
        self.status = status
        self.date = date
    }
}

struct SupportTicket: Codable, Identifiable {
    var id = UUID()
    var events = [TicketEvent(status: .open)]

    var status: TicketStatus { events.last?.status ?? .open }

    mutating func advance(as role: DemoRole, confirmed: Bool) {
        guard role == .staff && confirmed else { return }
        switch status {
        case .open: events.append(TicketEvent(status: .reviewing))
        case .reviewing: events.append(TicketEvent(status: .resolved))
        case .resolved: return
        }
    }
}

struct SupportWorkspaceView: View {
    @AppStorage("valley.demo.tickets.v1") private var ticketData = Data()
    @State private var role: DemoRole = .family
    @State private var showReset = false
    @State private var storageError = false

    private var tickets: [SupportTicket] {
        (try? JSONDecoder().decode([SupportTicket].self, from: ticketData)) ?? []
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    VStack(alignment: .leading, spacing: 8) {
                        Text("Valley Student Connect").font(.largeTitle.bold())
                        Text("Family support portal").font(.headline)
                        Text("Practice troubleshooting a portal access ticket using a fictional student.")
                            .foregroundStyle(.secondary)
                    }
                    .padding(.vertical, 8)
                    Picker("Demo role", selection: $role) {
                        ForEach(DemoRole.allCases, id: \.self) { item in
                            Text(item.rawValue).tag(item)
                        }
                    }
                    .pickerStyle(.segmented)
                } footer: {
                    Text("Independent demo. Switch roles to walk through both sides of the case.")
                }

                Section("Support tickets") {
                    if tickets.isEmpty {
                        Text(role == .family
                             ? "Create the sample ticket to start."
                             : "Switch to Family to submit the sample ticket.")
                        .foregroundStyle(.secondary)
                    }
                    ForEach(tickets) { ticket in
                        NavigationLink {
                            if let current = tickets.first(where: { $0.id == ticket.id }) {
                                TicketDetailView(ticket: current, role: role) { confirmed in
                                    advance(ticket.id, confirmed: confirmed)
                                }
                            }
                        } label: {
                            VStack(alignment: .leading, spacing: 5) {
                                Text("Missing attendance in portal").font(.headline)
                                Label(ticket.status.rawValue, systemImage: ticket.status.symbol)
                                    .font(.caption)
                                    .foregroundStyle(ticket.status.color)
                            }
                        }
                    }
                    if role == .family && tickets.isEmpty {
                        Button("Submit sample access ticket") { save([SupportTicket()]) }
                            .buttonStyle(.borderedProminent)
                    }
                }
            }
            .navigationTitle("Support workspace")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                if !tickets.isEmpty {
                    ToolbarItem(placement: .topBarTrailing) {
                        Button("Reset", role: .destructive) { showReset = true }
                    }
                }
            }
            .alert("Reset this demo?", isPresented: $showReset) {
                Button("Reset", role: .destructive) { save([]); role = .family }
                Button("Cancel", role: .cancel) {}
            } message: {
                Text("This clears the sample ticket and its history on this device.")
            }
            .alert("The ticket could not be saved.", isPresented: $storageError) {
                Button("OK", role: .cancel) {}
            }
        }
    }

    private func advance(_ id: UUID, confirmed: Bool) {
        var updated = tickets
        guard let index = updated.firstIndex(where: { $0.id == id }) else { return }
        updated[index].advance(as: role, confirmed: confirmed)
        save(updated)
    }

    private func save(_ updated: [SupportTicket]) {
        do {
            ticketData = try JSONEncoder().encode(updated)
        } catch {
            storageError = true
        }
    }
}

struct TicketDetailView: View {
    let ticket: SupportTicket
    let role: DemoRole
    let onAdvance: (Bool) -> Void
    @State private var confirmed = false

    var body: some View {
        List {
            Section("Family report") {
                Text("I can sign in, but I cannot see the attendance for my student.")
                LabeledContent("Demo student", value: "VSC-2001")
                LabeledContent("Status", value: ticket.status.rawValue)
            }

            if role == .staff && ticket.status != .resolved {
                Section("Staff verification") {
                    if ticket.status == .open {
                        Text("Compare the student ID reported by the family with the assigned ID in this sample.")
                        LabeledContent("Family-reported ID", value: "VSC-2001")
                        LabeledContent("Assigned ID", value: "VSC-2001")
                        Toggle("The IDs match", isOn: $confirmed)
                    } else {
                        Text("The simulated family view shows 17 attended days out of 19 for VSC-2001.")
                        Toggle("I verified the sample attendance view", isOn: $confirmed)
                    }
                    Button(ticket.status == .open ? "Start review" : "Resolve ticket") {
                        onAdvance(confirmed)
                        confirmed = false
                    }
                    .disabled(!confirmed)
                }
            }

            Section("Ticket history") {
                ForEach(ticket.events) { event in
                    VStack(alignment: .leading, spacing: 5) {
                        Label(event.status.rawValue, systemImage: event.status.symbol)
                            .font(.headline)
                        Text(event.date.formatted(date: .abbreviated, time: .shortened))
                            .font(.caption)
                            .foregroundStyle(.secondary)
                        if role == .staff && event.status == .reviewing {
                            Text("Internal check: confirmed the fictional student assignment.")
                        }
                        if event.status == .resolved {
                            Text("Resolution: attendance was visible in the simulated family view.")
                        }
                    }
                    .padding(.vertical, 4)
                }
            }
        }
        .navigationTitle("Portal access")
        .navigationBarTitleDisplayMode(.inline)
    }
}

struct PortalExport: Identifiable {
    let url: URL
    var id: URL { url }
}

struct PortalView: View {
    @StateObject private var portal = PortalSession()
    @State private var showOffline = false

    var body: some View {
        NavigationStack {
            PortalWebView(session: portal)
                .overlay {
                    if let problem = portal.problem {
                        ContentUnavailableView {
                            Label("Portal unavailable", systemImage: "wifi.exclamationmark")
                        } description: {
                            Text(problem)
                        } actions: {
                            Button("Try again") { portal.retry() }.buttonStyle(.borderedProminent)
                            Button("Open offline practice") { showOffline = true }
                        }
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                        .background(.background)
                    } else if !portal.hasLoaded {
                        VStack(spacing: 16) {
                            ProgressView().accessibilityLabel("Loading portal")
                            Text("Opening Valley Student Connect").font(.headline)
                            Text("The demo server may take a moment to start.")
                                .foregroundStyle(.secondary)
                                .multilineTextAlignment(.center)
                            Button("Open offline practice") { showOffline = true }
                                .buttonStyle(.bordered)
                        }
                        .padding(24)
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                        .background(.background)
                    }
                }
                .onAppear { portal.startIfNeeded() }
                .task(id: portal.loading) {
                    guard portal.loading else { return }
                    try? await Task.sleep(for: .seconds(30))
                    guard !Task.isCancelled else { return }
                    portal.timeoutIfLoading()
                }
                .safeAreaInset(edge: .top, spacing: 0) {
                    if portal.loading {
                        ProgressView().progressViewStyle(.linear).accessibilityLabel("Loading portal")
                    }
                }
                .navigationTitle("Valley Student Connect")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .topBarLeading) {
                        Button {
                            portal.webView.goBack()
                        } label: {
                            Image(systemName: "chevron.backward")
                        }
                        .accessibilityLabel("Back")
                        .disabled(!portal.canGoBack)
                    }
                    ToolbarItem(placement: .topBarTrailing) {
                        Menu("Portal actions", systemImage: "ellipsis.circle") {
                            Button("Dashboard", systemImage: "house") { portal.openHome() }
                            Button("Reload", systemImage: "arrow.clockwise") { portal.retry() }
                            Button("Offline practice", systemImage: "checklist") { showOffline = true }
                        }
                    }
                }
                .sheet(isPresented: $showOffline) {
                    SupportWorkspaceView()
                }
                .sheet(item: $portal.export) { file in
                    VStack(spacing: 16) {
                        Text("Attendance report").font(.title2.bold())
                        ShareLink(item: file.url) {
                            Label("Share CSV", systemImage: "square.and.arrow.up")
                        }
                        .buttonStyle(.borderedProminent)
                        Button("Done") { portal.export = nil }
                    }
                    .padding(24)
                    .presentationDetents([.medium])
                }
                .alert("Download failed", isPresented: $portal.downloadFailed) {
                    Button("OK", role: .cancel) {}
                } message: {
                    Text("Try exporting the report again from the portal.")
                }
        }
    }
}

struct PortalWebView: UIViewRepresentable {
    @ObservedObject var session: PortalSession

    func makeUIView(context: Context) -> WKWebView { session.webView }
    func updateUIView(_ view: WKWebView, context: Context) {}
}

final class PortalSession: NSObject, ObservableObject, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    private static let host = "valley-student-connect.onrender.com"
    private static let home = URL(string: "https://valley-student-connect.onrender.com/")!
    let webView: WKWebView
    @Published private(set) var loading = false
    @Published private(set) var hasLoaded = false
    private var hasStarted = false
    @Published private(set) var canGoBack = false
    @Published private(set) var problem: String?
    @Published var export: PortalExport?
    @Published var downloadFailed = false
    private var exportPaths: [ObjectIdentifier: URL] = [:]
    private var lastPage = PortalSession.home

    override init() {
        let config = WKWebViewConfiguration()
        config.websiteDataStore = .default()
        webView = WKWebView(frame: .zero, configuration: config)
        super.init()
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.allowsBackForwardNavigationGestures = true
    }

    func startIfNeeded() {
        guard !hasStarted else { return }
        hasStarted = true
        openHome()
    }

    func timeoutIfLoading() {
        guard loading else { return }
        webView.stopLoading()
        loading = false
        problem = "The live portal took too long to respond. Retry or open offline practice."
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        webView.stopLoading()
        hasLoaded = false
        loading = false
        problem = "The portal view stopped. Try again to reopen it."
    }

    func openHome() { load(Self.home) }
    func retry() { load(lastPage) }

    private func load(_ url: URL) {
        problem = nil
        loading = true
        webView.load(URLRequest(url: url, timeoutInterval: 30))
    }

    func webView(_ view: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url, url.scheme == "https" else {
            decisionHandler(.cancel)
            return
        }
        guard url.host == Self.host else {
            if action.navigationType == .linkActivated { UIApplication.shared.open(url) }
            decisionHandler(.cancel)
            return
        }
        if action.shouldPerformDownload {
            decisionHandler(.download)
        } else {
            decisionHandler(.allow)
        }
    }

    func webView(_ view: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        if let url = action.request.url, url.scheme == "https" {
            if url.host == Self.host { view.load(action.request) }
            else if action.navigationType == .linkActivated { UIApplication.shared.open(url) }
        }
        return nil
    }

    func webView(_ view: WKWebView, decidePolicyFor response: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        let http = response.response as? HTTPURLResponse
        if response.isForMainFrame, let code = http?.statusCode, (500...599).contains(code) {
            loading = false
            problem = "The demo server returned an error. It may be starting up. Try again in a moment."
            decisionHandler(.cancel)
        } else if response.response.url?.host == Self.host,
                  http?.value(forHTTPHeaderField: "Content-Disposition")?.lowercased().hasPrefix("attachment") == true {
            loading = false
            decisionHandler(.download)
        } else {
            decisionHandler(.allow)
        }
    }

    func webView(_ view: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        loading = true
    }

    func webView(_ view: WKWebView, didFinish navigation: WKNavigation!) {
        loading = false
        hasLoaded = true
        problem = nil
        canGoBack = view.canGoBack
        if let url = view.url, url.host == Self.host { lastPage = url }
    }

    func webView(_ view: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        showNavigationFailure(error)
    }

    func webView(_ view: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        showNavigationFailure(error)
    }

    private func showNavigationFailure(_ error: Error) {
        let failure = error as NSError
        if failure.domain == NSURLErrorDomain && failure.code == NSURLErrorCancelled { return }
        if failure.domain == "WebKitErrorDomain" && failure.code == 102 { return }
        loading = false
        canGoBack = webView.canGoBack
        problem = "Check your connection and try reloading the live portal."
    }

    func webView(_ view: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ view: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        loading = false
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse,
                  suggestedFilename: String, completionHandler: @escaping (URL?) -> Void) {
        guard response.url?.host == Self.host, response.mimeType == "text/csv" else {
            downloadFailed = true
            completionHandler(nil)
            return
        }
        let path = FileManager.default.temporaryDirectory
            .appendingPathComponent("attendance-\(UUID().uuidString).csv")
        exportPaths[ObjectIdentifier(download)] = path
        completionHandler(path)
    }

    func downloadDidFinish(_ download: WKDownload) {
        if let path = exportPaths.removeValue(forKey: ObjectIdentifier(download)) {
            export = PortalExport(url: path)
        }
    }

    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        if let path = exportPaths.removeValue(forKey: ObjectIdentifier(download)) {
            try? FileManager.default.removeItem(at: path)
        }
        downloadFailed = true
    }
}
