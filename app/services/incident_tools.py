from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.models import Incident, IncidentLog, Log


TOOL_NAME = "get_incident_metrics"


class IncidentMetricsToolArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    incident_id: str = Field(
        min_length=12,
        max_length=12,
        pattern=r"^INC-[A-F0-9]{8}$"
    )


class ToolRequestRejected(ValueError):
    pass


def validate_tool_request(
    tool_name: str,
    raw_arguments: dict,
    expected_incident_id: str
) -> IncidentMetricsToolArgs:
    if tool_name != TOOL_NAME:
        raise ToolRequestRejected("Requested tool is not allowlisted")

    try:
        arguments = IncidentMetricsToolArgs.model_validate(raw_arguments)
    except ValidationError as error:
        raise ToolRequestRejected(
            "Tool arguments failed validation"
        ) from error

    if arguments.incident_id != expected_incident_id:
        raise ToolRequestRejected(
            "Tool incident_id does not match the requested incident"
        )

    return arguments


def get_incident_metrics(db: Session, incident_id: str) -> dict:
    # This function performs fixed, read-only SQLAlchemy queries only.
    incident = (
        db.query(Incident)
        .filter(Incident.incident_id == incident_id)
        .first()
    )

    if incident is None:
        return {"found": False, "incident_id": incident_id}

    aggregate = (
        db.query(
            func.count(Log.id),
            func.min(Log.timestamp),
            func.max(Log.timestamp)
        )
        .join(IncidentLog, IncidentLog.log_id == Log.id)
        .filter(IncidentLog.incident_id == incident.id)
        .one()
    )

    linked_log_count = int(aggregate[0] or 0)
    first_timestamp = aggregate[1]
    last_timestamp = aggregate[2]

    examples = (
        db.query(Log)
        .join(IncidentLog, IncidentLog.log_id == Log.id)
        .filter(IncidentLog.incident_id == incident.id)
        .order_by(Log.timestamp.asc(), Log.id.asc())
        .limit(5)
        .all()
    )

    return {
        "found": True,
        "incident_id": incident.incident_id,
        "service": incident.service,
        "severity": incident.severity,
        "message": incident.message,
        "stored_occurrence_count": incident.occurrence_count,
        "linked_log_count": linked_log_count,
        "event_time_range": {
            "start": (
                first_timestamp.isoformat()
                if first_timestamp else incident.start_time.isoformat()
            ),
            "end": (
                last_timestamp.isoformat()
                if last_timestamp else incident.end_time.isoformat()
            )
        },
        "error_examples": [
            {
                "log_id": log.id,
                "line_id": log.line_id,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                "severity": log.severity,
                "message": log.message[:500]
            }
            for log in examples
        ]
    }


def execute_approved_tool(
    tool_name: str,
    raw_arguments: dict,
    db: Session,
    expected_incident_id: str
) -> dict:
    arguments = validate_tool_request(
        tool_name,
        raw_arguments,
        expected_incident_id
    )

    return get_incident_metrics(db, arguments.incident_id)
