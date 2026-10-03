# IPO Bulletin Publisher — Native iOS App

This folder contains the complete native iOS SwiftUI app for controlling the IPO Bulletin publishing engine from an iPhone or iPad.

## Features
- **Live Output Gauge**: Displays today's output count towards the 15-post target.
- **Window Monitor**: Real-time indicator for the 07:00–23:00 IST schedule.
- **On-Demand Dispatch**: 1-tap button to trigger cloud publication anytime from anywhere.
- **Custom Topic Override**: Optional field to specify exact IPO or stock coverage.
- **Haptic Feedback**: Native tactile haptics on dispatch.

## How to Build in Xcode
1. Open Xcode on macOS.
2. Select **Create New Project** -> **iOS App** -> Interface: **SwiftUI**, Language: **Swift**.
3. Name the project `IPOBulletinPublisher`.
4. Copy `IPOBulletinPublisherApp.swift` and `ContentView.swift` into the Xcode project.
5. In Xcode, connect your iPhone via USB / Wi-Fi, select your device, and click **Run** (Cmd + R) to install it directly on your iPhone.
6. Open the app on your phone, tap the Settings gear icon in the top right corner, and enter your **Secret Mobile API Key** (found in your WordPress Admin under `IPO Publisher`).

---
*(Note: If you don't have a Mac or Xcode, you don't need to compile this! You can simply use the Progressive Web App version by visiting `https://ipobulletin.com/?ipob_app=1` on iPhone Safari and tapping **Share -> Add to Home Screen**).*
