# Valley Student Connect for iPhone

Native SwiftUI demonstration for iOS 17 or later. It runs locally, uses fictional
information, and stores the sample ticket and timeline on the device. The app
demonstrates the portal-access case from the web project.

## Run on a Mac

1. Open `ValleyStudentConnect.xcodeproj` in Xcode.
2. Choose an installed iOS 17+ iPhone simulator, then press Run.
3. For a physical iPhone, select your Apple development team under Signing &
   Capabilities, connect the phone, and select it as the Run destination. If the
   bundle identifier is unavailable to your team, choose a unique identifier.

## Walkthrough

1. In **Family**, submit the sample ticket and open it.
2. Return to the queue and switch to **School Staff**. Open that ticket.
3. Compare the two fictional student IDs and confirm the match. Start review.
4. Verify the simulated attendance summary and resolve the ticket.
5. Switch back to Family. Reopen the ticket and show the public resolution.
   Relaunch the app to demonstrate persistence. Use **Reset** to start over.

Role switching demonstrates the presentation and workflow under a local demo
role. It does not authenticate a school account. The native demo is separate
from the Flask service and does not sync records with it.
