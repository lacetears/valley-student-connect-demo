import csv
import hmac
import io
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from flask import (Flask, Response, abort, flash, redirect, render_template,
                   request, session, url_for)
from sqlalchemy import event, select, update
from sqlalchemy.orm import selectinload

from .analytics import dashboard, student_totals
from .demo import MONTHS, RESOURCES, initialize
from .models import Campus, RequestStatusEvent, Student, SupportRequest, db

ROLES = ('family', 'staff', 'admin')
CATEGORIES = ('food', 'transport', 'learning', 'wellness', 'portal_access')
PORTAL_CHECKS = {'open': 'assignment_checked', 'review': 'family_view_verified'}
STEPS = {'open': 'review', 'review': 'resolved'}
DEMO_STUDENTS = (1001, 2001, 3001)


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    production = os.environ.get('VSC_ENV') == 'production'
    secret = os.environ.get('VSC_SECRET_KEY')
    if production and (not secret or len(secret) < 32):
        raise RuntimeError('Set VSC_SECRET_KEY to a random value of at least 32 characters.')
    app.config.from_mapping(
        SECRET_KEY=secret or secrets.token_hex(32),
        SQLALCHEMY_DATABASE_URI=os.environ.get('VSC_DATABASE_URI', 'sqlite:///demo.sqlite'),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=production,
        MAX_CONTENT_LENGTH=8192,
        MAX_FORM_MEMORY_SIZE=8192,
    )
    if config:
        app.config.update(config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    with app.app_context():
        if db.engine.dialect.name == 'sqlite':
            @event.listens_for(db.engine, 'connect')
            def sqlite_settings(connection, _):
                connection.execute('PRAGMA foreign_keys=ON')
                connection.execute('PRAGMA busy_timeout=5000')

    @app.cli.command('init-db')
    def init_db():
        initialize()

    @app.before_request
    def protect_forms():
        if request.method == 'POST':
            expected = session.get('csrf', '')
            supplied = request.form.get('csrf', '')
            if not expected or not hmac.compare_digest(expected.encode(), supplied.encode()):
                abort(400)

    @app.after_request
    def security_headers(response):
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "frame-ancestors 'none'; form-action 'self'"
        )
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'no-store'
        return response

    def translate(en, es):
        return es if session.get('lang') == 'es' else en

    @app.context_processor
    def template_context():
        return dict(t=translate, lang=session.get('lang', 'en'), role=session.get('role'),
                    roles=ROLES, csrf=session.setdefault('csrf', secrets.token_urlsafe(32)),
                    categories=CATEGORIES, steps=STEPS)

    @app.post('/language')
    def language():
        value = request.form.get('lang')
        if value not in ('en', 'es'):
            abort(400)
        session['lang'] = value
        destination = request.form.get('page')
        args = {key: request.form[key] for key in ('campus', 'month', 'q', 'category', 'status', 'next')
                if key in request.form}
        return redirect(url_for(destination, **args) if destination in
                        ('home', 'guide', 'report', 'resources', 'support', 'accounts') else url_for('home'))

    @app.get('/demo')
    def guide():
        return render_template('guide.html')

    @app.get('/demo-access')
    def accounts():
        destination = request.args.get('next', '')
        return render_template('accounts.html', destination=destination)

    @app.post('/demo-access')
    def change_role():
        role = request.form.get('role')
        if role not in (*ROLES, 'guest'):
            abort(400)
        session['csrf'] = secrets.token_urlsafe(32)
        if role == 'guest':
            session.pop('role', None)
            return redirect(url_for('home'))
        if 'workspace' not in session:
            workspace = secrets.token_urlsafe(24)
            now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
            for days, (student, category, status) in enumerate(
                    zip(DEMO_STUDENTS, CATEGORIES, ('open', 'review', 'resolved')), start=1):
                item = SupportRequest(workspace=workspace, student_id=student, category=category,
                                      status=status, created=now - timedelta(days=days))
                if status in ('review', 'resolved'):
                    item.events.append(RequestStatusEvent(status='review', recorded_at=item.created + timedelta(days=1)))
                if status == 'resolved':
                    item.events.append(RequestStatusEvent(status='resolved', recorded_at=item.created + timedelta(days=2)))
                db.session.add(item)
            db.session.commit()
            session['workspace'] = workspace
        session['role'] = role
        destination = request.form.get('next')
        if destination == 'support' or (destination == 'report' and role in ('staff', 'admin')):
            return redirect(url_for(destination))
        return redirect(url_for('home'))

    def require_role(*allowed):
        if session.get('role') not in allowed:
            abort(403)

    def filters():
        campuses = db.session.scalars(select(Campus).order_by(Campus.id)).all()
        campus = request.args.get('campus', type=int)
        month = request.args.get('month')
        return (campus if campus in {item.id for item in campuses} else None,
                month if month in MONTHS else None, campuses)

    @app.get('/')
    def home():
        campus, month, campuses = filters()
        count, rate, chronic, trend, ranked = dashboard(campus, month)
        return render_template('dashboard.html', campus=campus, month=month,
                               campuses=campuses, months=MONTHS, count=count,
                               rate=rate, chronic=chronic, trend=trend, ranked=ranked)

    def chronic_rows():
        campus, month, campuses = filters()
        query = request.args.get('q', '').strip()[:80]
        totals = student_totals(campus, month).subquery()
        report = (select(totals).where(totals.c.missed * 10 >= totals.c.enrolled)
                  .order_by((totals.c.missed * 1.0 / totals.c.enrolled).desc(), totals.c.id))
        rows = [row for row in db.session.execute(report)
                if query.casefold() in f'VSC-{row.id} {row.name}'.casefold()]
        return rows, query, campus, month, campuses

    @app.get('/attendance')
    def report():
        require_role('staff', 'admin')
        rows, q, campus, month, campuses = chronic_rows()
        return render_template('report.html', rows=rows, q=q, campus=campus,
                               month=month, campuses=campuses, months=MONTHS)

    @app.get('/attendance.csv')
    def export():
        require_role('admin')
        rows, *_ = chronic_rows()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(translate(('Demo ID', 'Campus', 'Grade', 'Enrolled days', 'Missed days', 'Absence rate (%)'),
                                  ('ID de demostración', 'Plantel', 'Grado', 'Días inscritos', 'Días ausentes', 'Tasa de ausencia (%)')))
        for row in rows:
            writer.writerow((f'VSC-{row.id}', row.name, row.grade, row.enrolled, row.missed,
                             f'{100 * row.missed / row.enrolled:.1f}'))
        return Response(output.getvalue(), mimetype='text/csv',
                        headers={'Content-Disposition': 'attachment; filename="chronic-attendance.csv"'})

    @app.get('/resources')
    def resources():
        q = request.args.get('q', '').strip()[:80]
        category = request.args.get('category', '')
        items = [item for item in RESOURCES if (not category or item[0] == category)
                 and q.casefold() in ' '.join(item[1:]).casefold()]
        return render_template('resources.html', items=items, q=q, category=category)

    @app.get('/support')
    def support():
        require_role(*ROLES)
        status = request.args.get('status', '')
        q = request.args.get('q', '').strip()[:80]
        query = (select(SupportRequest).options(selectinload(SupportRequest.events))
                 .where(SupportRequest.workspace == session['workspace'])
                 .order_by(SupportRequest.id.desc()))
        if role_is_family := session['role'] == 'family':
            query = query.where(SupportRequest.student_id.in_(DEMO_STUDENTS))
        if status in ('open', 'review', 'resolved'):
            query = query.where(SupportRequest.status == status)
        rows = [row for row in db.session.scalars(query)
                if q.casefold() in f'#{row.id} VSC-{row.student_id} {row.student.campus.name}'.casefold()]
        return render_template('support.html', rows=rows, status=status, q=q,
                               students=DEMO_STUDENTS if role_is_family else ())

    @app.post('/support')
    def create_request():
        require_role('family')
        student = request.form.get('student', type=int)
        category = request.form.get('category')
        if student not in DEMO_STUDENTS or category not in CATEGORIES:
            abort(400)
        db.session.add(SupportRequest(workspace=session['workspace'], student_id=student, category=category))
        db.session.commit()
        flash(translate('Support request submitted.', 'Solicitud de apoyo enviada.'))
        return redirect(url_for('support'))

    @app.post('/support/<int:request_id>/advance')
    def advance_request(request_id):
        require_role('staff', 'admin')
        previous = request.form.get('status')
        if previous not in STEPS:
            abort(400)
        new_status = STEPS[previous]
        conditions = (
            SupportRequest.id == request_id, SupportRequest.workspace == session['workspace'],
            SupportRequest.status == previous,
        )
        category = db.session.scalar(select(SupportRequest.category).where(*conditions))
        if category is None:
            abort(409)
        if category == 'portal_access' and request.form.get('verification') != PORTAL_CHECKS[previous]:
            abort(400)
        row = db.session.execute(update(SupportRequest).where(*conditions).values(status=new_status))
        if row.rowcount != 1:
            abort(409)
        db.session.add(RequestStatusEvent(request_id=request_id, status=new_status))
        db.session.commit()
        flash(translate('Request status updated.', 'Estado de la solicitud actualizado.'))
        return redirect(url_for('support'))

    @app.get('/health')
    def health():
        db.session.execute(select(Campus.id).limit(1))
        return {'status': 'ok'}

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(409)
    @app.errorhandler(413)
    def friendly_error(error):
        messages = {
            400: ('This form is invalid or expired. Reopen the page and try again.', 'El formulario no es válido o caducó. Vuelve a abrir la página e inténtalo otra vez.'),
            403: ('Choose a demo role with access to this page.', 'Elige un rol de demostración con acceso a esta página.'),
            404: ('This page could not be found.', 'No se encontró esta página.'),
            409: ('The request changed or is unavailable. Open the queue and try again.', 'La solicitud cambió o no está disponible. Abre la lista e inténtalo otra vez.'),
            413: ('The form is too large.', 'El formulario es demasiado grande.'),
        }
        return render_template('error.html', code=error.code, message=translate(*messages[error.code])), error.code

    return app
