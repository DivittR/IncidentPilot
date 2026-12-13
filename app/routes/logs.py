from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Query,
    Depends
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.database.models import Log, Incident, IncidentLog
from app.schemas import UploadResponse

from app.services.log_service import (
    parse_log_content,
    group_similar_errors
)


MAX_FILE_SIZE = 1 * 1024 * 1024

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_logs(
    file: UploadFile = File(...),
    log_type: str = Query("application"),
    db: Session = Depends(get_db)
):
    if log_type not in ["application", "apache"]:
        raise HTTPException(
            status_code=400,
            detail="log_type must be application or apache"
        )

    if not file.filename or not file.filename.lower().endswith(
        (".log", ".txt")
    ):
        raise HTTPException(
            status_code=400,
            detail="Only .log and .txt files are allowed"
        )

    content = await file.read(MAX_FILE_SIZE + 1)
    await file.close()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size cannot exceed 1 MB"
        )

    try:
        text_content = content.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File must contain valid UTF-8 text"
        )

    result = parse_log_content(text_content, log_type)

    parsed_records = result["parsed_records"]
    invalid_lines = result["invalid_lines"]

    incidents = group_similar_errors(parsed_records)

    persisted_logs = []

    try:
        # Save all parsed log records.
        for record in parsed_records:
            parsed_timestamp = None

            if record.get("timestamp"):
                parsed_timestamp = datetime.fromisoformat(record["timestamp"])

                if parsed_timestamp.tzinfo is None:
                    parsed_timestamp = parsed_timestamp.replace(tzinfo=timezone.utc)
                else:
                    parsed_timestamp = parsed_timestamp.astimezone(timezone.utc)

            log_entry = Log(
                line_id=record["line_id"],
                timestamp=parsed_timestamp,
                severity=record["severity"],
                service=record.get("service"),
                message=record["message"],
                raw_data=record
            )

            db.add(log_entry)
            persisted_logs.append(log_entry)

        # Generate database IDs for log entries.
        db.flush()

        # Match original line IDs to saved log objects.
        log_by_line_id = {
            log_entry.line_id: log_entry
            for log_entry in persisted_logs
        }

        persisted_incidents = []

        # Save detected incidents and their evidence links.
        for detected in incidents:
            incident = Incident(
                incident_id=detected["incident_id"],
                service=detected["service"],
                severity=detected["severity"],
                message=detected["message"],
                start_time=datetime.fromisoformat(
                    detected["start_time"]
                ),
                end_time=datetime.fromisoformat(
                    detected["end_time"]
                ),
                occurrence_count=detected["occurrence_count"],
                error_group=detected["error_group"]
            )

            db.add(incident)
            db.flush()

            for line_id in detected["line_ids"]:
                matching_log = log_by_line_id.get(line_id)

                if matching_log:
                    db.add(
                        IncidentLog(
                            incident=incident,
                            log=matching_log
                        )
                    )

            persisted_incidents.append(incident)

        # Save everything together.
        db.commit()

    except Exception as error:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Failed to save log analysis to PostgreSQL"
        ) from error

    return UploadResponse(
        filename=file.filename,
        log_type=log_type,
        total_lines=result["total_lines"],
        parsed_lines=len(parsed_records),
        invalid_lines_count=len(invalid_lines),
        saved_logs=len(persisted_logs),
        saved_incidents=len(persisted_incidents),
        parsing_status="completed",
        message="Logs parsed, incidents detected and data saved successfully",
        parsed_records=parsed_records,
        invalid_lines=invalid_lines,
        incidents=incidents
    )