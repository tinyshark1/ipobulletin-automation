import SwiftUI

struct PublisherStatus: Codable {
    let success: Bool
    let todayCount: Int
    let target: Int
    let inWindow: Bool
    let istTime: String
    let latestPost: LatestPost?

    enum CodingKeys: String, CodingKey {
        case success
        case todayCount = "today_count"
        case target
        case inWindow = "in_window"
        case istTime = "ist_time"
        case latestPost = "latest_post"
    }
}

struct LatestPost: Codable {
    let id: Int
    let title: String
    let url: String
    let timeIst: String
    let dateIst: String

    enum CodingKeys: String, CodingKey {
        case id, title, url
        case timeIst = "time_ist"
        case dateIst = "date_ist"
    }
}

struct TriggerResponse: Codable {
    let success: Bool
    let message: String?
    let topic: String?
}

@MainActor
class PublisherViewModel: ObservableObject {
    @Published var status: PublisherStatus?
    @Published var isLoading: Bool = false
    @Published var isDispatching: Bool = false
    @Published var alertMessage: String?
    @Published var showAlert: Bool = false
    @Published var customTopic: String = ""

    @AppStorage("server_url") var serverURL: String = "https://ipobulletin.com"
    @AppStorage("api_key") var apiKey: String = ""

    func fetchStatus() async {
        guard let url = URL(string: "\(serverURL)/wp-json/ipob-publisher/v1/status") else { return }
        isLoading = true
        defer { isLoading = false }
        do {
            let (data, _) = try await URLSession.shared.data(from: url)
            self.status = try JSONDecoder().decode(PublisherStatus.self, from: data)
        } catch {
            print("Error fetching status: \(error)")
        }
    }

    func triggerPublish() async {
        guard !apiKey.isEmpty else {
            alertMessage = "Please set your Secret API Key in Settings."
            showAlert = true
            return
        }
        guard let url = URL(string: "\(serverURL)/wp-json/ipob-publisher/v1/trigger") else { return }

        isDispatching = true
        let impactMed = UIImpactFeedbackGenerator(style: .medium)
        impactMed.impactOccurred()

        defer { isDispatching = false }

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        // ipob-publisher 1.3.0 reads the key only from the Authorization header (never the body or URL).
        request.setValue("Bearer \(apiKey)", forHTTPHeaderField: "Authorization")

        let body: [String: String] = [
            "topic": customTopic.trimmingCharacters(in: .whitespacesAndNewlines)
        ]
        request.httpBody = try? JSONSerialization.data(withJSONObject: body)

        do {
            let (data, _) = try await URLSession.shared.data(for: request)
            let res = try JSONDecoder().decode(TriggerResponse.self, from: data)
            let notif = UINotificationFeedbackGenerator()
            if res.success {
                notif.notificationOccurred(.success)
                alertMessage = "🚀 Publish run dispatched! Vertex AI is writing the article. Live on site in ~2 mins."
                customTopic = ""
            } else {
                notif.notificationOccurred(.error)
                alertMessage = "⚠️ Failed: \(res.message ?? "Unknown error")"
            }
            showAlert = true
            await fetchStatus()
        } catch {
            alertMessage = "Network error: \(error.localizedDescription)"
            showAlert = true
        }
    }
}

struct ContentView: View {
    @StateObject private var vm = PublisherViewModel()
    @State private var showSettings = false

    var body: some View {
        NavigationStack {
            ZStack {
                Color(red: 9/255, green: 13/255, blue: 22/255)
                    .ignoresSafeArea()

                ScrollView {
                    VStack(spacing: 20) {
                        // Header Status Pill
                        HStack {
                            Label(
                                (vm.status?.inWindow ?? true) ? "WINDOW ACTIVE (07:00–23:00 IST)" : "NIGHT REST",
                                systemImage: (vm.status?.inWindow ?? true) ? "bolt.circle.fill" : "moon.stars.fill"
                            )
                            .font(.caption.bold())
                            .foregroundColor((vm.status?.inWindow ?? true) ? .green : .secondary)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 6)
                            .background(
                                Capsule()
                                    .fill((vm.status?.inWindow ?? true) ? Color.green.opacity(0.15) : Color.white.opacity(0.1))
                            )

                            Spacer()

                            Button {
                                Task { await vm.fetchStatus() }
                            } label: {
                                Image(systemName: "arrow.clockwise")
                                    .font(.subheadline)
                                    .foregroundColor(.cyan)
                                    .rotationEffect(.degrees(vm.isLoading ? 360 : 0))
                                    .animation(vm.isLoading ? .linear(duration: 1).repeatForever(autoreverses: false) : .default, value: vm.isLoading)
                            }
                        }
                        .padding(.horizontal)

                        // Progress Gauge Card
                        VStack(alignment: .leading, spacing: 12) {
                            Text("TODAY'S OUTPUT (IST)")
                                .font(.caption.bold())
                                .foregroundColor(.secondary)

                            HStack(alignment: .firstTextBaseline) {
                                Text("\(vm.status?.todayCount ?? 0)")
                                    .font(.system(size: 48, weight: .black, design: .rounded))
                                    .foregroundColor(.white)

                                Text("/ \(vm.status?.target ?? 15) posts")
                                    .font(.title3.weight(.medium))
                                    .foregroundColor(.secondary)

                                Spacer()

                                let pct = Double(vm.status?.todayCount ?? 0) / Double(max(1, vm.status?.target ?? 15))
                                Text("\(Int(pct * 100))%")
                                    .font(.headline.bold())
                                    .foregroundColor(.cyan)
                            }

                            GeometryReader { geo in
                                let pct = min(1.0, Double(vm.status?.todayCount ?? 0) / Double(max(1, vm.status?.target ?? 15)))
                                ZStack(alignment: .leading) {
                                    RoundedRectangle(cornerRadius: 6)
                                        .fill(Color.white.opacity(0.1))
                                        .frame(height: 10)

                                    RoundedRectangle(cornerRadius: 6)
                                        .fill(LinearGradient(colors: [.blue, .cyan], startPoint: .leading, endPoint: .trailing))
                                        .frame(width: geo.size.width * CGFloat(pct), height: 10)
                                }
                            }
                            .frame(height: 10)
                        }
                        .padding()
                        .background(RoundedRectangle(cornerRadius: 20).fill(Color(red: 17/255, green: 24/255, blue: 39/255)))
                        .padding(.horizontal)

                        // Action Card
                        VStack(alignment: .leading, spacing: 14) {
                            Text("ON-DEMAND PUBLISH")
                                .font(.caption.bold())
                                .foregroundColor(.secondary)

                            TextField("Optional: Custom Topic / IPO...", text: $vm.customTopic)
                                .textFieldStyle(.plain)
                                .padding()
                                .background(RoundedRectangle(cornerRadius: 12).fill(Color.white.opacity(0.06)))
                                .foregroundColor(.white)

                            Button {
                                Task { await vm.triggerPublish() }
                            } label: {
                                HStack(spacing: 8) {
                                    if vm.isDispatching {
                                        ProgressView().tint(.white)
                                        Text("Dispatching Cloud Engine...")
                                    } else {
                                        Image(systemName: "paperplane.fill")
                                        Text("Publish Post Now")
                                    }
                                }
                                .font(.headline.bold())
                                .frame(maxWidth: .infinity)
                                .padding()
                                .background(
                                    LinearGradient(colors: [.blue, Color(red: 2/255, green: 132/255, blue: 199/255)], startPoint: .leading, endPoint: .trailing)
                                )
                                .foregroundColor(.white)
                                .clipShape(RoundedRectangle(cornerRadius: 16))
                                .shadow(color: .blue.opacity(0.4), radius: 8, y: 4)
                            }
                            .disabled(vm.isDispatching)
                        }
                        .padding()
                        .background(RoundedRectangle(cornerRadius: 20).fill(Color(red: 17/255, green: 24/255, blue: 39/255)))
                        .padding(.horizontal)

                        // Latest Post Card
                        if let latest = vm.status?.latestPost {
                            VStack(alignment: .leading, spacing: 8) {
                                Text("LATEST POST")
                                    .font(.caption.bold())
                                    .foregroundColor(.secondary)

                                Text(latest.title)
                                    .font(.subheadline.weight(.semibold))
                                    .foregroundColor(.white)
                                    .lineLimit(2)

                                HStack {
                                    Text(latest.timeIst + " IST")
                                        .font(.caption2)
                                        .foregroundColor(.secondary)
                                    Spacer()
                                    if let url = URL(string: latest.url) {
                                        Link("View Live ↗", destination: url)
                                            .font(.caption.bold())
                                            .foregroundColor(.cyan)
                                    }
                                }
                            }
                            .padding()
                            .background(RoundedRectangle(cornerRadius: 16).fill(Color(red: 17/255, green: 24/255, blue: 39/255)))
                            .padding(.horizontal)
                        }
                    }
                    .padding(.vertical)
                }
            }
            .navigationTitle("IPO Publisher")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button {
                        showSettings = true
                    } label: {
                        Image(systemName: "gearshape")
                            .foregroundColor(.cyan)
                    }
                }
            }
            .sheet(isPresented: $showSettings) {
                SettingsView(vm: vm)
            }
            .alert("Publisher", isPresented: $vm.showAlert) {
                Button("OK", role: .cancel) {}
            } message: {
                Text(vm.alertMessage ?? "")
            }
            .task {
                await vm.fetchStatus()
            }
        }
    }
}

struct SettingsView: View {
    @ObservedObject var vm: PublisherViewModel
    @Environment(\.dismiss) var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section(header: Text("Connection")) {
                    TextField("Server URL", text: $vm.serverURL)
                        .autocapitalization(.none)
                        .disableAutocorrection(true)

                    SecureField("Secret Mobile API Key", text: $vm.apiKey)
                }

                Section(footer: Text("Find your Secret Mobile API Key inside WP Admin → IPO Publisher.")) {
                    EmptyView()
                }
            }
            .navigationTitle("Settings")
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
    }
}
