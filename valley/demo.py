from random import Random

from sqlalchemy import select

from .models import Attendance, Campus, Student, db

MONTHS = {'2025-08': ('Aug', 'Ago'), '2025-09': ('Sep', 'Sep'),
          '2025-10': ('Oct', 'Oct'), '2025-11': ('Nov', 'Nov'),
          '2025-12': ('Dec', 'Dic'), '2026-01': ('Jan', 'Ene')}

RESOURCES = [
    ('food', 'Valley Family Pantry', 'Despensa Familiar del Valle',
     'Weekly groceries and meal planning for households.', 'Alimentos semanales y planificación de comidas para hogares.',
     'Weekly pickup', 'Recogida semanal'),
    ('transport', 'Campus Ride Support', 'Apoyo de Transporte Escolar',
     'Help with school transportation planning and bus route questions.', 'Ayuda para planificar el transporte escolar y consultar rutas de autobús.',
     'By appointment', 'Con cita'),
    ('learning', 'After-School Learning Lab', 'Taller de Aprendizaje Extraescolar',
     'Small-group tutoring and homework support for grades 6–12.', 'Tutoría en grupos pequeños y ayuda con tareas para grados 6 a 12.',
     'Weekday afternoons', 'Tardes entre semana'),
    ('wellness', 'Family Wellness Center', 'Centro de Bienestar Familiar',
     'Guidance on youth counseling and family wellness services.', 'Orientación sobre consejería juvenil y bienestar familiar.',
     'By appointment', 'Con cita'),
    ('food', 'Weekend Meal Kits', 'Paquetes de Alimentos de Fin de Semana',
     'Take-home meal kits for families during weekends and school breaks.', 'Paquetes de alimentos para fines de semana y vacaciones escolares.',
     'Friday pickup', 'Recogida los viernes'),
    ('learning', 'Family Technology Desk', 'Mesa de Ayuda Tecnológica Familiar',
     'Help using school portals and finding internet access.', 'Ayuda con portales escolares y acceso a internet.',
     'Weekday assistance', 'Atención entre semana'),
]


def initialize():
    db.create_all()
    if db.session.scalar(select(Campus.id).limit(1)) is not None:
        return
    rng = Random(480)
    for campus_id, name, size, risk in [
        (1, 'Arroyo Vista Elementary', 390, .10),
        (2, 'Palma Ridge Middle', 420, .17),
        (3, 'Resaca Trail High', 512, .23),
        (4, 'Laguna Verde Academy', 146, .13),
    ]:
        db.session.add(Campus(id=campus_id, name=name))
        db.session.flush()
        for n in range(1, size + 1):
            grade_start, grades = {1: (1, 5), 2: (6, 3), 3: (9, 4), 4: (6, 7)}[campus_id]
            student_id = campus_id * 1000 + n
            student = Student(id=student_id, campus_id=campus_id, grade=grade_start + n % grades)
            db.session.add(student)
            high_risk = rng.random() < risk
            for (month, _), days, adjustment in zip(MONTHS.items(), (16, 20, 22, 17, 15, 19), (0, 0, 1, 0, 1, 0)):
                missed = rng.choice((1, 2, 3, 4)) + adjustment if high_risk else rng.choice((0, 0, 1, 1, 2))
                db.session.add(Attendance(student=student, month=month, enrolled=days, missed=missed))
    db.session.commit()
