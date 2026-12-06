import csv
import io
import re
import unittest

from sqlalchemy import func, select

from valley import create_app
from valley.demo import initialize
from valley.models import Attendance, RequestStatusEvent, SupportRequest, db


class DemoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite://'})
        with cls.app.app_context():
            initialize()

    def setUp(self):
        self.client = self.app.test_client()

    def token(self, client):
        client.get('/demo-access')
        with client.session_transaction() as state:
            return state['csrf']

    def post(self, client, path, **fields):
        return client.post(path, data={'csrf': self.token(client), **fields})

    def select_role(self, role, client=None):
        client = client or self.client
        self.assertEqual(self.post(client, '/demo-access', role=role).status_code, 302)

    def test_dashboard_and_database(self):
        with self.app.app_context():
            initialize()
            totals = db.session.execute(select(func.sum(Attendance.enrolled), func.sum(Attendance.missed))).one()
            self.assertEqual(db.session.scalar(select(func.count(Attendance.id))), 1468 * 6)
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn('1,468', response.text)
        self.assertIn(f'{100 * (totals[0] - totals[1]) / totals[0]:.1f}%', response.text)
        self.assertIn('frame-ancestors', response.headers['Content-Security-Policy'])
        filtered = self.client.get('/?campus=2&month=2025-10').text
        self.assertIn('420', filtered)
        self.assertEqual(filtered.count('data-rate='), 3)
        self.assertNotIn('Arroyo Vista Elementary</strong>', filtered)

    def test_chronic_report_permissions_filters_and_export(self):
        self.assertEqual(self.client.get('/attendance').status_code, 403)
        self.select_role('family')
        self.assertEqual(self.client.get('/attendance').status_code, 403)
        self.select_role('staff')
        self.assertEqual(self.client.get('/attendance.csv').status_code, 403)
        self.assertIn('No records match', self.client.get('/attendance?q=invalid').text)
        self.select_role('admin')
        filters = '?campus=1&month=2025-09'
        report = self.client.get('/attendance' + filters)
        export = self.client.get('/attendance.csv' + filters)
        self.assertEqual(export.mimetype, 'text/csv')
        rows = list(csv.DictReader(io.StringIO(export.text)))
        self.assertTrue(rows)
        self.assertTrue(any(row['Absence rate (%)'] == '10.0' for row in rows))
        self.assertTrue(all(row['Campus'] == 'Arroyo Vista Elementary' and
                            int(row['Enrolled days']) == 20 and int(row['Missed days']) >= 2
                            for row in rows))
        self.assertEqual(rows[0]['Demo ID'], re.search(r'VSC-\d+', report.text.replace('placeholder="VSC-3001"', '')).group())
        narrowed = self.client.get('/attendance.csv' + filters + '&q=' + rows[0]['Demo ID'])
        self.assertEqual(len(list(csv.DictReader(io.StringIO(narrowed.text)))), 1)

    def test_language_and_resources(self):
        self.assertIn('Valley Family Pantry', self.client.get('/resources?category=food&q=groceries').text)
        response = self.post(self.client, '/language', lang='es', page='resources',
                             category='food', q='groceries')
        page = self.client.get(response.location).text
        self.assertIn('<html lang="es">', page)
        self.assertIn('Despensa Familiar del Valle', page)
        self.assertNotIn('Mesa de Ayuda', page)
        self.assertIn('Ningún recurso', self.client.get('/resources?q=invalid').text)
        self.assertIn('Página no disponible', self.client.get('/missing').text)

    def test_guided_demo(self):
        self.assertIn('href="/demo"', self.client.get('/').text)
        guide = self.client.get('/demo').text
        self.assertIn('campus=2&amp;month=2025-10', guide)
        self.assertIn('Continue as family', guide)
        switched = self.post(self.client, '/demo-access', role='family', next='support')
        self.assertEqual(switched.location, '/support')
        self.assertIn('Switch to school staff', self.client.get('/support').text)
        language = self.post(self.client, '/language', lang='es', page='guide')
        self.assertEqual(language.location, '/demo')
        self.assertIn('Continuar como familia', self.client.get(language.location).text)

    def test_csrf_and_invalid_input(self):
        self.assertEqual(self.client.post('/demo-access', data={'role': 'admin'}).status_code, 400)
        self.assertEqual(self.post(self.client, '/demo-access', role='invalid').status_code, 400)
        self.select_role('family')
        self.assertEqual(self.post(self.client, '/support', student=4310, category='food').status_code, 400)
        self.assertEqual(self.post(self.client, '/support', student=1001, category='bad').status_code, 400)

    def test_support_workflow_and_isolation(self):
        self.assertEqual(self.client.get('/support').status_code, 403)
        self.select_role('family')
        self.assertEqual(self.post(self.client, '/support', student=1001, category='wellness').status_code, 302)
        with self.client.session_transaction() as state:
            workspace = state['workspace']
        with self.app.app_context():
            item = db.session.scalar(select(SupportRequest).where(
                SupportRequest.workspace == workspace, SupportRequest.category == 'wellness'))
            request_id = item.id
        path = f'/support/{request_id}/advance'
        self.assertIn('Family wellness', self.client.get('/support?q=VSC-1001&status=open').text)
        self.assertEqual(self.post(self.client, path, status='open').status_code, 403)
        other = self.app.test_client()
        self.select_role('staff', other)
        self.assertNotIn('Family wellness', other.get('/support').text)
        self.assertEqual(self.post(other, path, status='open').status_code, 409)
        self.select_role('staff')
        self.assertEqual(self.post(self.client, '/support', student=1001, category='wellness').status_code, 403)
        self.assertEqual(self.post(self.client, path, status='open').status_code, 302)
        self.assertEqual(self.post(self.client, path, status='open').status_code, 409)
        self.assertEqual(self.post(self.client, path, status='review').status_code, 302)
        self.select_role('family')
        history = self.client.get('/support?status=resolved').text
        self.assertIn('Family wellness', history)
        self.assertIn(f'Status history for request #{request_id}', history)
        with self.app.app_context():
            events = db.session.scalars(select(RequestStatusEvent).where(
                RequestStatusEvent.request_id == request_id).order_by(RequestStatusEvent.id)).all()
            self.assertEqual([event.status for event in events], ['review', 'resolved'])
            self.assertLessEqual(events[0].recorded_at, events[1].recorded_at)
        self.select_role('guest')
        self.assertEqual(self.client.get('/support').status_code, 403)

    def test_portal_ticket_requires_checks_and_hides_internal_note_from_family(self):
        self.select_role('family')
        self.assertEqual(self.post(self.client, '/support', student=2001, category='portal_access').status_code, 302)
        with self.client.session_transaction() as state:
            workspace = state['workspace']
        with self.app.app_context():
            ticket = db.session.scalar(select(SupportRequest).where(
                SupportRequest.workspace == workspace, SupportRequest.category == 'portal_access'))
            ticket_id = ticket.id
        path = f'/support/{ticket_id}/advance'
        self.assertEqual(self.post(self.client, path, status='open', verification='assignment_checked').status_code, 403)
        self.select_role('staff')
        self.assertEqual(self.post(self.client, path, status='open').status_code, 400)
        self.assertEqual(self.post(self.client, path, status='open', verification='assignment_checked').status_code, 302)
        self.assertEqual(self.post(self.client, path, status='review', verification='assignment_checked').status_code, 400)
        self.assertIn('Internal check: confirmed', self.client.get('/support').text)
        self.assertEqual(self.post(self.client, path, status='review', verification='family_view_verified').status_code, 302)
        self.select_role('family')
        result = self.client.get(f'/support?q=%23{ticket_id}&status=resolved').text
        self.assertIn('Resolution: verified', result)
        self.assertNotIn('Internal check: confirmed', result)
