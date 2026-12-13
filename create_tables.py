from app.database import create_tables

try:
    create_tables()
    print("Database tables created successfully!")

except Exception as error:
    print("Failed to create database tables:")
    print(error)
    raise