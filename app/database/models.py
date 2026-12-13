from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    JSON
)
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from app.database import Base


class Log(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)

    line_id = Column(Integer, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=True)
    severity = Column(String(20), nullable=False)
    service = Column(String(100), nullable=True)
    message = Column(Text, nullable=False)

    raw_data = Column(JSON, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    incident_links = relationship(
        "IncidentLog",
        back_populates="log",
        cascade="all, delete-orphan"
    )


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        String(30),
        unique=True,
        nullable=False,
        index=True
    )

    service = Column(String(100), nullable=True)
    severity = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)

    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=False)

    occurrence_count = Column(Integer, nullable=False)
    error_group = Column(Text, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    log_links = relationship(
        "IncidentLog",
        back_populates="incident",
        cascade="all, delete-orphan"
    )


class IncidentLog(Base):
    __tablename__ = "incident_logs"

    id = Column(Integer, primary_key=True, index=True)

    incident_id = Column(
        Integer,
        ForeignKey("incidents.id", ondelete="CASCADE"),
        nullable=False
    )

    log_id = Column(
        Integer,
        ForeignKey("logs.id", ondelete="CASCADE"),
        nullable=False
    )

    incident = relationship(
        "Incident",
        back_populates="log_links"
    )

    log = relationship(
        "Log",
        back_populates="incident_links"
    )


class RunbookChunk(Base):
    __tablename__ = "runbook_chunks"

    id = Column(Integer, primary_key=True, index=True)

    source_title = Column(String(255), nullable=False)
    section = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)

    embedding = Column(Vector(768), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )