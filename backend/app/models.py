from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False)
    full_name = Column(String(120), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="clerk")  # admin | clerk
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    remarks = relationship("ClerkRemark", back_populates="user")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    sla_hours = Column(Integer, default=48)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    petitions = relationship("Petition", back_populates="assigned_department")


class Petition(Base):
    __tablename__ = "petitions"

    id = Column(Integer, primary_key=True, index=True)
    petition_code = Column(String(32), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    citizen_name = Column(String(120), nullable=True)
    description = Column(Text, nullable=False)
    original_language = Column(String(32), nullable=False, default="English")
    translated_text = Column(Text, nullable=True)
    location = Column(String(160), nullable=True, index=True)
    latitude = Column(Float, nullable=True, index=True)
    longitude = Column(Float, nullable=True, index=True)
    master_ticket_id = Column(Integer, ForeignKey("petitions.id", ondelete="SET NULL"), nullable=True, index=True)
    total_count = Column(Integer, nullable=False, default=1)
    submitted_at = Column(DateTime(timezone=True), default=utcnow, index=True)

    status = Column(String(32), nullable=False, default="Submitted", index=True)
    # Submitted, Under Review, Assigned, In Progress, Resolved, Rejected

    assigned_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True, index=True)
    urgency_level = Column(String(16), nullable=False, default="MEDIUM", index=True)
    duplicate_status = Column(String(32), nullable=False, default="Unique", index=True)
    # Unique, Potential Duplicate, Confirmed Duplicate, Recurring Issue

    source_filename = Column(String(255), nullable=True)
    is_synthetic = Column(Boolean, default=False, index=True)
    dataset_split = Column(String(16), default="live", index=True)  # live | train | eval
    ground_truth_department = Column(String(100), nullable=True)
    ground_truth_urgency = Column(String(16), nullable=True)
    ground_truth_duplicate_group = Column(String(64), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    assigned_department = relationship("Department", back_populates="petitions")
    classification = relationship(
        "PetitionClassification",
        back_populates="petition",
        uselist=False,
        cascade="all, delete-orphan",
    )
    duplicate_matches = relationship(
        "DuplicateMatch",
        foreign_keys="DuplicateMatch.petition_id",
        back_populates="petition",
        cascade="all, delete-orphan",
    )
    assignments = relationship(
        "PetitionAssignment",
        back_populates="petition",
        cascade="all, delete-orphan",
    )
    status_history = relationship(
        "StatusHistory",
        back_populates="petition",
        cascade="all, delete-orphan",
    )
    remarks = relationship(
        "ClerkRemark",
        back_populates="petition",
        cascade="all, delete-orphan",
    )
    master_ticket = relationship(
        "Petition",
        foreign_keys=[master_ticket_id],
        remote_side=[id],
        back_populates="grouped_petitions",
    )
    grouped_petitions = relationship(
        "Petition",
        foreign_keys=[master_ticket_id],
        back_populates="master_ticket",
    )


class PetitionClassification(Base):
    __tablename__ = "petition_classifications"

    id = Column(Integer, primary_key=True, index=True)
    petition_id = Column(Integer, ForeignKey("petitions.id", ondelete="CASCADE"), unique=True, nullable=False)
    detected_language = Column(String(32), nullable=False)
    language_confidence = Column(Float, default=1.0)
    normalized_text = Column(Text, nullable=True)
    translated_text = Column(Text, nullable=True)
    predicted_department = Column(String(100), nullable=False)
    department_confidence = Column(Float, nullable=False)
    predicted_urgency = Column(String(16), nullable=False)
    urgency_confidence = Column(Float, nullable=False)
    urgency_explanation = Column(Text, nullable=False)
    summary = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=False)
    ai_mode = Column(String(120), nullable=False)
    model_details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    petition = relationship("Petition", back_populates="classification")


class DuplicateMatch(Base):
    __tablename__ = "duplicate_matches"

    id = Column(Integer, primary_key=True, index=True)
    petition_id = Column(Integer, ForeignKey("petitions.id", ondelete="CASCADE"), nullable=False, index=True)
    matched_petition_id = Column(Integer, ForeignKey("petitions.id", ondelete="CASCADE"), nullable=False, index=True)
    similarity_score = Column(Float, nullable=False)
    match_type = Column(String(32), nullable=False)  # exact | similar | same_location | recurring
    reason = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="pending_review")  # pending_review | confirmed | rejected
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    petition = relationship("Petition", foreign_keys=[petition_id], back_populates="duplicate_matches")
    matched_petition = relationship("Petition", foreign_keys=[matched_petition_id])


class PetitionAssignment(Base):
    __tablename__ = "petition_assignments"

    id = Column(Integer, primary_key=True, index=True)
    petition_id = Column(Integer, ForeignKey("petitions.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    assigned_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    notes = Column(Text, nullable=True)
    assigned_at = Column(DateTime(timezone=True), default=utcnow)

    petition = relationship("Petition", back_populates="assignments")
    department = relationship("Department")


class StatusHistory(Base):
    __tablename__ = "status_history"

    id = Column(Integer, primary_key=True, index=True)
    petition_id = Column(Integer, ForeignKey("petitions.id", ondelete="CASCADE"), nullable=False, index=True)
    old_status = Column(String(32), nullable=True)
    new_status = Column(String(32), nullable=False)
    changed_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reason = Column(Text, nullable=True)
    changed_at = Column(DateTime(timezone=True), default=utcnow)

    petition = relationship("Petition", back_populates="status_history")


class ClerkRemark(Base):
    __tablename__ = "clerk_remarks"

    id = Column(Integer, primary_key=True, index=True)
    petition_id = Column(Integer, ForeignKey("petitions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action_type = Column(String(48), nullable=False, default="remark")
    remark = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    petition = relationship("Petition", back_populates="remarks")
    user = relationship("User", back_populates="remarks")


class AIEvaluationResult(Base):
    __tablename__ = "ai_evaluation_results"

    id = Column(Integer, primary_key=True, index=True)
    run_at = Column(DateTime(timezone=True), default=utcnow)
    ai_mode = Column(String(120), nullable=False)
    dataset_size = Column(Integer, nullable=False)
    department_accuracy = Column(Float, nullable=False)
    urgency_accuracy = Column(Float, nullable=False)
    precision_macro = Column(Float, nullable=False)
    recall_macro = Column(Float, nullable=False)
    f1_macro = Column(Float, nullable=False)
    duplicate_precision = Column(Float, nullable=False)
    duplicate_recall = Column(Float, nullable=False)
    metrics_json = Column(JSON, nullable=False)
    error_analysis_json = Column(JSON, nullable=False)
