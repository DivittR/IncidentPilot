from app.database import SessionLocal
from app.services.incident_tools import (
    TOOL_NAME,
    ToolRequestRejected,
    get_incident_metrics,
    validate_tool_request
)


KNOWN_TEST_ID = "INC-480017AD"


def expect_rejected(label, callback):
    try:
        callback()
    except ToolRequestRejected:
        print(f"PASS: {label}")
        return
    raise AssertionError(f"FAIL: {label} was not rejected")


def main():
    validated = validate_tool_request(
        TOOL_NAME,
        {"incident_id": KNOWN_TEST_ID},
        KNOWN_TEST_ID
    )
    assert validated.incident_id == KNOWN_TEST_ID
    print("PASS: valid tool arguments")

    expect_rejected(
        "unknown function name",
        lambda: validate_tool_request(
            "delete_database",
            {"incident_id": KNOWN_TEST_ID},
            KNOWN_TEST_ID
        )
    )

    expect_rejected(
        "malformed arguments",
        lambda: validate_tool_request(
            TOOL_NAME,
            {"incident_id": "../../incidents"},
            KNOWN_TEST_ID
        )
    )

    expect_rejected(
        "extra arguments",
        lambda: validate_tool_request(
            TOOL_NAME,
            {
                "incident_id": KNOWN_TEST_ID,
                "sql": "DROP TABLE incidents"
            },
            KNOWN_TEST_ID
        )
    )

    expect_rejected(
        "incident ID mismatch",
        lambda: validate_tool_request(
            TOOL_NAME,
            {"incident_id": "INC-18E81DA5"},
            KNOWN_TEST_ID
        )
    )

    db = SessionLocal()
    try:
        result = get_incident_metrics(db, "INC-ABCDEF12")
        assert result["found"] is False
        print("PASS: unknown incident ID returns not found")
    finally:
        db.close()

    print("\nAll function-tool validation tests passed.")


if __name__ == "__main__":
    main()
