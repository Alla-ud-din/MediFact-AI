
from medifact.db.database import (
    initialize_database,
    fetch_all,
    DB_PATH
)

initialize_database()

print("Database initialized successfully.")
print("Database location:", DB_PATH)

tables = fetch_all(
    """
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    ORDER BY name
    """
)

print("\nDatabase tables:")

for table in tables:
    print("-", table["name"])
