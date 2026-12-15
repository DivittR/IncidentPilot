from app.services.log_service import (
    group_similar_errors,
    parse_apache_log,
    parse_application_log,
    parse_log_content,
)


def record(line_id, timestamp, message="payment gateway timeout", service="checkout", severity="ERROR"):
    return {
        "line_id": line_id,
        "timestamp": timestamp,
        "severity": severity,
        "service": service,
        "message": message,
    }


def test_parse_valid_json_application_log():
    item = parse_application_log(
        '{"timestamp":"2026-12-13T10:00:00+00:00","level":"error","service":"checkout","message":"Payment timeout"}',
        1,
    )
    assert item is not None
    assert item["severity"] == "ERROR"
    assert item["service"] == "checkout"
    assert item["message"] == "Payment timeout"


def test_parse_plain_text_application_log():
    item = parse_application_log(
        "2026-12-13 10:00:00 ERROR checkout Payment gateway timeout", 2
    )
    assert item is not None
    assert item["timestamp"] == "2026-12-13T10:00:00"
    assert item["severity"] == "ERROR"


def test_malformed_application_line_is_reported_as_invalid():
    result = parse_log_content("not a valid log record\n", "application")
    assert result["total_lines"] == 1
    assert result["parsed_records"] == []
    assert result["invalid_lines"] == [{"line_id": 1, "content": "not a valid log record"}]


def test_parse_apache_5xx_as_error():
    item = parse_apache_log(
        '127.0.0.1 - - [13/Dec/2026:10:00:00 +0000] "GET /health HTTP/1.1" 503 120',
        1,
    )
    assert item is not None
    assert item["severity"] == "ERROR"
    assert item["status_code"] == 503
    assert item["service"] == "web"


def test_unparseable_apache_line_returns_none():
    assert parse_apache_log("this is not an apache access log", 1) is None


def test_three_matching_errors_within_five_minutes_create_incident():
    items = [
        record(1, "2026-12-13T10:00:00"),
        record(2, "2026-12-13T10:02:00", message="  PAYMENT   GATEWAY TIMEOUT "),
        record(3, "2026-12-13T10:05:00"),
    ]
    incidents = group_similar_errors(items)
    assert len(incidents) == 1
    assert incidents[0]["occurrence_count"] == 3
    assert incidents[0]["line_ids"] == [1, 2, 3]


def test_two_matching_errors_do_not_meet_minimum_occurrences():
    incidents = group_similar_errors([
        record(1, "2026-12-13T10:00:00"),
        record(2, "2026-12-13T10:01:00"),
    ])
    assert incidents == []


def test_errors_more_than_five_minutes_from_group_start_split():
    incidents = group_similar_errors([
        record(1, "2026-12-13T10:00:00"),
        record(2, "2026-12-13T10:03:00"),
        record(3, "2026-12-13T10:06:00"),
    ])
    assert incidents == []


def test_info_records_are_not_grouped_into_incidents():
    incidents = group_similar_errors([
        record(1, "2026-12-13T10:00:00", severity="INFO"),
        record(2, "2026-12-13T10:01:00", severity="INFO"),
        record(3, "2026-12-13T10:02:00", severity="INFO"),
    ])
    assert incidents == []


def test_different_services_form_separate_groups():
    incidents = group_similar_errors([
        record(1, "2026-12-13T10:00:00", service="checkout"),
        record(2, "2026-12-13T10:01:00", service="orders"),
        record(3, "2026-12-13T10:02:00", service="checkout"),
        record(4, "2026-12-13T10:03:00", service="orders"),
        record(5, "2026-12-13T10:04:00", service="checkout"),
        record(6, "2026-12-13T10:05:00", service="orders"),
    ])
    assert len(incidents) == 2
    assert {item["service"] for item in incidents} == {"checkout", "orders"}
