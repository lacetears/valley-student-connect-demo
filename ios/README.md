# Valley Student Connect for iPhone

iPhone app for iOS 17 or later. It opens the full live Valley Student Connect portal
in WebKit, including attendance, family resources, demo role switching, support requests,
language switching, and CSV export. An Internet connection is required for the portal.
The optional **Offline practice** action runs the fictional ticket exercise in SwiftUI
and saves that exercise on the device. Offline tickets do not sync to the website.

## Run on a Mac

1. Open `ValleyStudentConnect.xcodeproj` in Xcode.
2. Choose an installed iOS 17+ iPhone simulator, then press Run.
3. For a physical iPhone, select your Apple development team under Signing &
   Capabilities, connect the phone, and select it as the Run destination. If the
   bundle identifier is unavailable to your team, choose a unique identifier.

## Walkthrough

The main screen starts on the full attendance dashboard. Use **Try the demo** to
follow the hosted workflow, or try the role switches and resources directly. From
the navigation menu, choose **Offline practice** for the separate SwiftUI exercise.

1. In **Family**, submit the sample ticket and open it.
2. Return to the queue and switch to **School Staff**. Open that ticket.
3. Compare the two fictional student IDs and confirm the match. Start review.
4. Verify the simulated attendance summary and resolve the ticket.
5. Switch back to Family. Reopen the ticket and show the public resolution.
   Relaunch the app to demonstrate persistence. Use **Reset** to start over.

Role switching demonstrates the presentation and workflow under a local demo
role. It does not authenticate a school account. The live portal uses the hosted Flask service and its demo sessions.
