from sqlalchemy import func, select

from .models import Attendance, Campus, Student, db


def student_totals(campus=None, month=None):
    enrolled = func.sum(Attendance.enrolled).label('enrolled')
    missed = func.sum(Attendance.missed).label('missed')
    query = (select(Student.id, Student.grade, Campus.name, enrolled, missed)
             .join(Campus, Student.campus_id == Campus.id)
             .join(Attendance, Attendance.student_id == Student.id)
             .group_by(Student.id, Student.grade, Campus.name))
    if campus:
        query = query.where(Student.campus_id == campus)
    if month:
        query = query.where(Attendance.month == month)
    return query


def attendance_rate(enrolled, missed):
    return 100 * (enrolled - missed) / enrolled if enrolled else None


def dashboard(campus, month):
    students = db.session.execute(student_totals(campus, month)).all()
    enrolled = sum(row.enrolled for row in students)
    missed = sum(row.missed for row in students)
    chronic = sum(row.missed * 10 >= row.enrolled for row in students)

    trend = (select(Attendance.month, func.sum(Attendance.enrolled), func.sum(Attendance.missed))
             .join(Student).group_by(Attendance.month).order_by(Attendance.month))
    if campus:
        trend = trend.where(Student.campus_id == campus)
    if month:
        trend = trend.where(Attendance.month <= month)

    campus_stats = {}
    for row in students:
        count, campus_enrolled, campus_missed = campus_stats.get(row.name, (0, 0, 0))
        campus_stats[row.name] = (count + 1, campus_enrolled + row.enrolled, campus_missed + row.missed)
    ranked = sorted(((name, count, attendance_rate(days, absences))
                     for name, (count, days, absences) in campus_stats.items()), key=lambda row: -row[2])
    return (
        len(students), attendance_rate(enrolled, missed), chronic,
        [(key, attendance_rate(days, absences)) for key, days, absences in db.session.execute(trend)],
        ranked,
    )
