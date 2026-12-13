# HTTP 5xx Error Spikes

## Symptoms

The application experiences a sudden increase in HTTP 500 errors.
HTTP 502 or 503 responses appear frequently.
Users report failed requests or unavailable services.
API error rates increase above normal levels.

## First Checks

Identify which endpoints have the highest error rates.
Compare error rates with the previous healthy period.
Check application logs around the incident window.
Inspect CPU, memory and database connection usage.
Check the status of external dependencies.

## Common Causes

An application deployment may have introduced a regression.
A database may be unavailable or overloaded.
An external dependency may be returning errors.
Application resources may be exhausted.
Incorrect configuration may prevent a service from starting.

## Recovery and Verification

Identify whether a recent deployment correlates with the error spike.
Inspect application exceptions and dependency failures.
Restore the previous stable configuration when a change is confirmed responsible.
Do not restart or roll back services without checking the operational impact.
Confirm that endpoint error rates return to normal.
Continue monitoring the affected service after recovery.