# Development roadmap

| Phase | Scope | Acceptance checks |
| --- | --- | --- |
| 1. Foundation | Flask factory, SQLite schema, deterministic demo data, role sessions, bilingual shell | Repeat initialization, role guards, CSRF, cookie configuration |
| 2. Attendance | Dashboard, monthly and campus aggregates, chronic report and CSV | Compare totals with seeded records, check 10% boundary and filters |
| 3. Family support | Searchable bilingual resources, request intake and staff review | Verify family ownership, valid status changes and persistence |
| 4. Release | Responsive/accessibility review, regression suite, GitHub CI, deployment documentation | Run tests and verify production WSGI entry point |

Scope is a synthetic, independent demonstration. Public hosting uses a Python WSGI service with a writable SQLite path. Real district deployment would require separate requirements, identity integration, and privacy review.

A follow-up portfolio release adds an English and Spanish guided scenario, timestamped request timelines, an attendance dashboard screenshot, and an architecture diagram. Verify that new transitions appear once, stale or unauthorized actions leave history intact, and earlier SQLite data remains readable.
