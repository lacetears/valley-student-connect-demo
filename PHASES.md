# Phase walkthrough for computer science students

## 1. Flask, relational data, and demo access

The app factory configures Flask and registers routes. SQLAlchemy models turn Python classes into tables, and the seed command uses a fixed random seed to create consistent attendance records. Foreign keys connect attendance to students and students to campuses. A relationship tells the ORM how to order inserts, and one transaction commits the dataset.

A browser holds a signed session cookie. Flask checks its signature before using the stored demo role and workspace token. POST forms carry a CSRF token that the server compares against the session token. Compare validation, authorization, and CSRF protection in the demo-role route. Each solves a different problem.

## 2. Analytics and reports

The dashboard counts students, aggregates enrolled and missed days, and groups results by campus and month. The chronic report first groups attendance by student and then compares aggregated counts. The HTML and CSV routes share the report query so identical filters yield identical rows. Read `student_totals` to see joins, grouping, and the difference between a weighted overall rate and an average of rates.

The chart takes data from a real HTML table and progressively enhances it with canvas. The table still works with JavaScript disabled, and users can expand it to read exact values.

## 3. Family support

The resource directory supports search across translated entries and filters by category. The intake route uses predefined demo student IDs and categories. Separate browsers receive independent workspaces. A family can submit a request, staff can review it and resolve it, and the family can see each update.

Study the status update as a state machine. An SQL update requires the row to match the current workspace and previous status in the same statement. If two users try the same transition, only the first succeeds. POST-redirect-GET lets users reload the result page without resubmitting the form.

## 4. Verification and release

The Flask test client exercises routing, CSRF, role permissions, filter calculations, bilingual content, CSV, and workflow isolation against an in-memory SQLite test database. GitHub Actions runs the same command. A WSGI server runs the production process and the health route confirms database access. Compare configuration for a local server, tests, and HTTPS deployment. Separating these environments keeps tests independent and secrets out of source control.

## Portfolio follow-up

The guided demo links to a filtered dashboard and reuses the role-switch route to open the family or staff support view. Request history is an example of a one-to-many relationship. Each request has a submission time and can have multiple status events. A single transaction commits the status change and its event, so an unsuccessful or stale update leaves the timeline intact. A separate table lets the initialization command add the feature to existing SQLite files. Earlier transitions with unknown times are labeled in the interface.
