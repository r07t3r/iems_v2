"""
Database Models
SQLAlchemy models following the canonical schema from Concurrent Plan
"""
import enum
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, Date, Time,
    Text, JSON, Enum, ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import uuid


Base = declarative_base()


# Enums
class UserRole(enum.Enum):
    SUPERADMIN = 'superadmin'
    PROPRIETOR = 'proprietor'
    TEACHER = 'teacher'
    GUARDIAN = 'guardian'
    STUDENT = 'student'


class AttendanceStatus(enum.Enum):
    PRESENT = 'present'
    ABSENT = 'absent'
    LATE = 'late'
    EXCUSED = 'excused'


class StudentStatus(enum.Enum):
    ACTIVE = 'active'
    INACTIVE = 'inactive'
    GRADUATED = 'graduated'
    WITHDRAWN = 'withdrawn'


# Mixin for common audit fields
class AuditMixin:
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)


# Models
class User(Base, AuditMixin):
    __tablename__ = 'users'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    disabled = Column(Boolean, default=False, nullable=False)
    last_login = Column(DateTime, nullable=True)
    metadata = Column(JSON, default={}, nullable=True)
    email_verified = Column(Boolean, default=False, nullable=False)
    
    # Relationships
    schools = relationship('School', back_populates='proprietor', foreign_keys='School.proprietor_user_id')
    teacher_profile = relationship('Teacher', back_populates='user', uselist=False)
    audit_logs = relationship('AuditLog', back_populates='user')
    
    __table_args__ = (
        Index('idx_users_email', 'email'),
        Index('idx_users_role', 'role'),
    )


class School(Base, AuditMixin):
    __tablename__ = 'schools'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    address = Column(Text, nullable=True)
    proprietor_user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    config = Column(JSON, default={}, nullable=True)
    
    # Relationships
    proprietor = relationship('User', back_populates='schools', foreign_keys=[proprietor_user_id])
    students = relationship('Student', back_populates='school')
    teachers = relationship('Teacher', back_populates='school')
    classes = relationship('Class', back_populates='school')
    events = relationship('Event', back_populates='school')
    
    __table_args__ = (
        Index('idx_schools_proprietor', 'proprietor_user_id'),
    )


class Student(Base, AuditMixin):
    __tablename__ = 'students'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=True)
    school_id = Column(UUID(as_uuid=True), ForeignKey('schools.id'), nullable=False)
    admission_no = Column(String(50), nullable=False)
    dob = Column(Date, nullable=True)
    guardian_info = Column(JSON, default={}, nullable=True)
    health_info = Column(JSON, default={}, nullable=True)
    grade_level = Column(String(50), nullable=True)
    status = Column(Enum(StudentStatus), default=StudentStatus.ACTIVE, nullable=False)
    
    # Relationships
    school = relationship('School', back_populates='students')
    class_enrollments = relationship('ClassEnrollment', back_populates='student')
    attendance_records = relationship('Attendance', back_populates='student')
    grades = relationship('Grade', back_populates='student')
    
    __table_args__ = (
        UniqueConstraint('school_id', 'admission_no', name='uq_school_admission_no'),
        Index('idx_students_school', 'school_id'),
        Index('idx_students_status', 'status'),
    )


class Teacher(Base, AuditMixin):
    __tablename__ = 'teachers'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    school_id = Column(UUID(as_uuid=True), ForeignKey('schools.id'), nullable=False)
    qualifications = Column(Text, nullable=True)
    subjects = Column(JSON, default=[], nullable=True)
    employment_date = Column(Date, nullable=True)
    
    # Relationships
    user = relationship('User', back_populates='teacher_profile')
    school = relationship('School', back_populates='teachers')
    timetable_entries = relationship('Timetable', back_populates='teacher')
    marked_attendance = relationship('Attendance', back_populates='marked_by_teacher')
    grades_entered = relationship('Grade', back_populates='teacher')
    
    __table_args__ = (
        Index('idx_teachers_school', 'school_id'),
        Index('idx_teachers_user', 'user_id'),
    )


class Class(Base, AuditMixin):
    __tablename__ = 'classes'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey('schools.id'), nullable=False)
    name = Column(String(100), nullable=False)
    code = Column(String(20), nullable=False)
    year = Column(Integer, nullable=False)
    term = Column(String(20), nullable=False)
    
    # Relationships
    school = relationship('School', back_populates='classes')
    enrollments = relationship('ClassEnrollment', back_populates='class_')
    timetable_entries = relationship('Timetable', back_populates='class_')
    attendance_records = relationship('Attendance', back_populates='class_')
    grades = relationship('Grade', back_populates='class_')
    
    __table_args__ = (
        UniqueConstraint('school_id', 'code', 'year', 'term', name='uq_class_code_year_term'),
        Index('idx_classes_school', 'school_id'),
    )


class ClassEnrollment(Base, AuditMixin):
    __tablename__ = 'class_enrollments'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id = Column(UUID(as_uuid=True), ForeignKey('classes.id'), nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey('students.id'), nullable=False)
    enrolled_on = Column(Date, default=datetime.utcnow, nullable=False)
    
    # Relationships
    class_ = relationship('Class', back_populates='enrollments')
    student = relationship('Student', back_populates='class_enrollments')
    
    __table_args__ = (
        UniqueConstraint('class_id', 'student_id', name='uq_class_student'),
        Index('idx_enrollments_class', 'class_id'),
        Index('idx_enrollments_student', 'student_id'),
    )


class Timetable(Base, AuditMixin):
    __tablename__ = 'timetables'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id = Column(UUID(as_uuid=True), ForeignKey('classes.id'), nullable=False)
    weekday = Column(Integer, nullable=False)  # 0=Monday, 6=Sunday
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey('teachers.id'), nullable=True)
    subject = Column(String(100), nullable=False)
    
    # Relationships
    class_ = relationship('Class', back_populates='timetable_entries')
    teacher = relationship('Teacher', back_populates='timetable_entries')
    
    __table_args__ = (
        Index('idx_timetable_class', 'class_id'),
        Index('idx_timetable_teacher', 'teacher_id'),
    )


class Attendance(Base, AuditMixin):
    __tablename__ = 'attendance'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey('students.id'), nullable=False)
    class_id = Column(UUID(as_uuid=True), ForeignKey('classes.id'), nullable=False)
    date = Column(Date, nullable=False)
    status = Column(Enum(AttendanceStatus), nullable=False)
    marked_by = Column(UUID(as_uuid=True), ForeignKey('teachers.id'), nullable=False)
    notes = Column(Text, nullable=True)
    
    # Relationships
    student = relationship('Student', back_populates='attendance_records')
    class_ = relationship('Class', back_populates='attendance_records')
    marked_by_teacher = relationship('Teacher', back_populates='marked_attendance')
    
    __table_args__ = (
        UniqueConstraint('student_id', 'class_id', 'date', name='uq_attendance_student_class_date'),
        Index('idx_attendance_student', 'student_id'),
        Index('idx_attendance_class_date', 'class_id', 'date'),
        Index('idx_attendance_date', 'date'),
    )


class Grade(Base, AuditMixin):
    __tablename__ = 'grades'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey('students.id'), nullable=False)
    class_id = Column(UUID(as_uuid=True), ForeignKey('classes.id'), nullable=False)
    assessment_type = Column(String(50), nullable=False)  # exam, quiz, assignment
    subject = Column(String(100), nullable=False)
    score = Column(Integer, nullable=False)
    max_score = Column(Integer, nullable=False)
    term = Column(String(20), nullable=False)
    teacher_id = Column(UUID(as_uuid=True), ForeignKey('teachers.id'), nullable=False)
    remarks = Column(Text, nullable=True)
    
    # Relationships
    student = relationship('Student', back_populates='grades')
    class_ = relationship('Class', back_populates='grades')
    teacher = relationship('Teacher', back_populates='grades_entered')
    
    __table_args__ = (
        Index('idx_grades_student', 'student_id'),
        Index('idx_grades_class', 'class_id'),
        Index('idx_grades_term', 'term'),
    )


class Message(Base, AuditMixin):
    __tablename__ = 'messages'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sender_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    recipient_id = Column(UUID(as_uuid=True), nullable=True)  # Null for group messages
    recipient_type = Column(String(20), nullable=False)  # user, group, class
    content = Column(Text, nullable=False)
    metadata = Column(JSON, default={}, nullable=True)
    read = Column(Boolean, default=False, nullable=False)
    delivered_at = Column(DateTime, nullable=True)
    
    __table_args__ = (
        Index('idx_messages_sender', 'sender_id'),
        Index('idx_messages_recipient', 'recipient_id'),
        Index('idx_messages_created', 'created_at'),
    )


class Event(Base, AuditMixin):
    __tablename__ = 'events'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    school_id = Column(UUID(as_uuid=True), ForeignKey('schools.id'), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)
    visibility = Column(String(20), default='school', nullable=False)  # public, class, school
    metadata = Column(JSON, default={}, nullable=True)
    
    # Relationships
    school = relationship('School', back_populates='events')
    
    __table_args__ = (
        Index('idx_events_school', 'school_id'),
        Index('idx_events_dates', 'start_datetime', 'end_datetime'),
    )


class AuditLog(Base):
    __tablename__ = 'audit_logs'
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(50), nullable=False)
    resource_id = Column(UUID(as_uuid=True), nullable=True)
    details = Column(JSON, default={}, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship('User', back_populates='audit_logs')
    
    __table_args__ = (
        Index('idx_audit_user', 'user_id'),
        Index('idx_audit_resource', 'resource_type', 'resource_id'),
        Index('idx_audit_timestamp', 'timestamp'),
    )