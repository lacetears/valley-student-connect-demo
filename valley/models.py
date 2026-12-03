from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, UniqueConstraint

db = SQLAlchemy()


class Campus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)


class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    campus_id = db.Column(db.ForeignKey('campus.id'), nullable=False, index=True)
    grade = db.Column(db.Integer, nullable=False)
    campus = db.relationship(Campus)


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.ForeignKey('student.id'), nullable=False)
    student = db.relationship(Student)
    month = db.Column(db.String(7), nullable=False)
    enrolled = db.Column(db.Integer, nullable=False)
    missed = db.Column(db.Integer, nullable=False)
    __table_args__ = (
        UniqueConstraint('student_id', 'month'),
        CheckConstraint('missed >= 0 AND missed <= enrolled AND enrolled > 0'),
    )


class SupportRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    workspace = db.Column(db.String(64), nullable=False, index=True)
    student_id = db.Column(db.ForeignKey('student.id'), nullable=False)
    category = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='open')
    created = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    student = db.relationship(Student)
    events = db.relationship('RequestStatusEvent', back_populates='request', order_by='RequestStatusEvent.id')
    __table_args__ = (
        CheckConstraint("status IN ('open', 'review', 'resolved')"),
    )


class RequestStatusEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.ForeignKey('support_request.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    recorded_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    request = db.relationship(SupportRequest, back_populates='events')
    __table_args__ = (
        UniqueConstraint('request_id', 'status'),
        CheckConstraint("status IN ('review', 'resolved')"),
    )
