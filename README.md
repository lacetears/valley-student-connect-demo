# Valley Student Connect

[Open the live demo](https://valley-student-connect.onrender.com/) · [Two-minute walkthrough](#try-the-demonstration) · [Native iPhone project](ios/)

The free host can take a minute to wake up after inactivity. On iPhone, open the demo in Safari and choose Share → Add to Home Screen to launch it in standalone mode. The demo needs a connection to the server.

![Attendance overview showing summary metrics, an attendance trend, and a campus comparison](docs/attendance-dashboard.png)

Valley Student Connect is an independent demonstration of student attendance reporting and family support for the Rio Grande Valley. It has no affiliation with McAllen ISD. The four campuses, 1,468 students, attendance records, resources, and support requests are fictional. The resource directory is illustrative and contains no contact details.

## Run locally

Python 3.12 is the tested version. From the project root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
flask --app wsgi init-db
flask --app wsgi run
```

On Windows, activate the environment with `.venv\Scripts\activate` in Command Prompt. Open the address printed by Flask. Initialization can be rerun on the same database. Run it once before starting application workers and after updates that introduce tables. The initializer adds the status-event table to older databases. Earlier transitions without a recorded timestamp are marked in the timeline when applicable. In local mode, the app generates an ephemeral signing key unless you set `VSC_SECRET_KEY`. Restarting with a new key resets browser access to any previous demo workspace.

## Try the demonstration

Select **Try the demo** from the dashboard to follow a guided campus and portal access ticket. Open **View timeline** on a support request to see when it was submitted, reviewed, or resolved.

1. Open the **Overview** and filter by campus or month. Expand **Monthly values** for a table of the chart data.
2. Choose **Family** in **Demo access**. Search **Family resources** by category or keyword and submit a **Support request** for an assigned fictional student.
3. Switch to **School staff** in the same browser. For the scripted **Portal access** ticket, confirm the student assignment before review, then verify the simulated family view before resolving. Staff see the assignment check in the timeline, while families see the public resolution. The exercise records simulated checks and uses fictional students.
4. Return to **Family** to see the status. Switch to **Administrator** to download the filtered chronic report as CSV.
5. Use **Español** to switch the interface to Spanish. Report, resource, and queue filters are retained when switching languages.

| Permission | Guest | Family | School staff | Administrator |
| --- | --- | --- | --- | --- |
| View aggregate dashboard and resource directory | Yes | Yes | Yes | Yes |
| View the current workspace's support requests | | Yes | Yes | Yes |
| Submit requests for assigned demo students | | Yes | | |
| Advance request status | | | Yes | Yes |
| Read individual chronic attendance records | | | Yes | Yes |
| Download filtered report | | | | Yes |

Demo access simulates roles through signed Flask sessions. Every visitor can choose any demo role. The workspace token in the browser session scopes support requests, and switching roles preserves that token so a visitor can exercise both sides of the workflow. Independent browser sessions start with separate sample queues. Treat this as a demonstration of permissions and session isolation. It is unsuitable for school records or real family messages.

## How attendance is calculated

Attendance is total attended days divided by total enrolled days. A student is counted as chronically absent when missed days are at least 10% of enrolled days within the selected filter scope. The app compares whole numbers with `missed * 10 >= enrolled`, so the threshold is applied before any display rounding. The monthly trend includes months up to the selected month. The summary cards, campus comparison, and chronic report reflect the selected month only, or the entire dataset when no month is selected. This is an illustrative measure, and reporting requirements and attendance calendars vary.

## Architecture

```mermaid
flowchart LR
    B["Browser · HTML, CSS, JavaScript"] -->|HTTP requests| F["Flask · Routes and permissions"]
    F -->|HTML and CSV responses| B
    F -->|Queries and transactions| S["SQLAlchemy · Models"]
    S --> D[("SQLite · Attendance and requests")]
```

- `wsgi.py` creates the Flask app used by both the CLI and Gunicorn.
- `valley/__init__.py` holds HTTP routes, request validation, session handling, and role checks.
- `valley/models.py` defines tables and database constraints.
- `valley/demo.py` generates deterministic attendance and defines the bilingual directory.
- `valley/analytics.py` groups attendance rows and calculates dashboard measures.
- `valley/templates/` renders server-side HTML. `valley/static/` supplies theme, layout, and the optional canvas chart.
- `tests/` covers logic and integration through the Flask test client.

See [ROADMAP.md](ROADMAP.md) for the development plan and [PHASES.md](PHASES.md) for implementation notes.

## Tests and GitHub

```sh
python -m unittest discover -s tests -v
```

The GitHub Actions workflow runs this suite on pushes and pull requests. The repository ignores the SQLite database, Python caches, virtual environment, and local environment files. Recreate the demo data from source after cloning.

## Public demonstration deployment

The included `render.yaml` defines a free, single-instance Render Blueprint. In Render, choose **New → Blueprint** and select the GitHub repository. Render generates the signing key automatically. The free instance can sleep between visits, and demo requests on its ephemeral filesystem can reset between runs. The seed command restores the synthetic attendance dataset at startup.

### Manual hosting

Use a Linux Python hosting service that supports Gunicorn and a writable application directory or persistent volume. Configure one service instance. SQLite is appropriate for this demonstration's small workload. To keep the demo queue between deploys, set `VSC_DATABASE_URI` to a persistent local path such as `sqlite:////var/data/valley-demo.sqlite` and give the process write permission to its parent directory.

| Hosting setting | Value |
| --- | --- |
| Runtime | Python 3.12 |
| Install command | `python -m pip install -r requirements.txt` |
| Initialization command | `flask --app wsgi init-db` |
| Start command | The `web` process in `Procfile` |
| Health check | `/health` |
| Environment | `VSC_ENV=production` and a stable random `VSC_SECRET_KEY` |
| Transport | HTTPS at the hosting service or reverse proxy |

Generate a key with `python -c "import secrets; print(secrets.token_hex(32))"` and place it in the host's secret configuration. Initialize the database after the storage mount is available. For platforms without a separate release command, run initialization and then start Gunicorn in a single start command. Production mode requires the key and sets the Secure cookie flag. Keep Flask debug mode off. For open internet access, configure edge rate limits and a storage quota or periodic demo reset to bound anonymous writes. To reset the demo, stop the service, remove the demo SQLite database and any sidecars, and reinitialize it. This clears demo requests. After deploy, repeat the demonstration walkthrough over HTTPS.

The app uses no third-party scripts, trackers, uploads, or free-text intake. Search inputs are used for filtering and are outside the database. Configure the hosting service's access logs and retention separately. For production school use, identity, authorization boundaries, audit history, data retention, and accessibility would need a separate design and review.
