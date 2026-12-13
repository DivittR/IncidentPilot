# Database Connection Failures

## Symptoms

The application cannot connect to PostgreSQL.
API requests may fail with database connection errors.
Database-dependent operations may return HTTP 500 errors.

## First Checks

Verify that the PostgreSQL Windows service is running.
Confirm that the configured host and port are correct.
Check that the database name and username exist.
Verify that DATABASE_URL is loaded from the environment.
Check whether PostgreSQL accepts local connections.

## Common Causes

The PostgreSQL service may be stopped.
The application may have an incorrect database password.
The database server may be listening on another port.
Connection limits may have been reached.
Firewall or network rules may block the connection.

## Recovery and Verification

Start the PostgreSQL service if it is stopped.
Correct the environment configuration if credentials are invalid.
Verify connectivity using psql.
Restart the application after correcting its configuration.
Test a database-dependent API endpoint.
Check PostgreSQL logs if the connection problem continues.