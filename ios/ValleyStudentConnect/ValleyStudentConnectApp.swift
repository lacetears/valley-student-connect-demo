import SwiftUI

@main
struct ValleyStudentConnectApp: App {
    var body: some Scene {
        WindowGroup {
            SupportWorkspaceView()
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
