import re

from sqlalchemy import create_engine, inspect, text

from app.db.migrate import MIGRATIONS_DIR, apply_migrations


def test_migrations_create_the_tables():
    engine = create_engine("sqlite://")
    apply_migrations(engine)

    assert "tasks" in set(inspect(engine).get_table_names())


def test_migrations_apply_only_once(engine):
    assert apply_migrations(engine) == []


def test_t01_ac_5_migration_0002_adds_nullable_due_date_and_existing_tasks_have_none():
    engine = create_engine("sqlite://")
    first = (MIGRATIONS_DIR / "0001_create_tasks.sql").read_text()
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE schema_migrations (name TEXT PRIMARY KEY)"))
        for statement in first.split(";"):
            if statement.strip():
                connection.execute(text(statement))
        connection.execute(
            text("INSERT INTO schema_migrations (name) VALUES ('0001_create_tasks.sql')")
        )
        connection.execute(
            text(
                "INSERT INTO tasks (id, title, status, created_at)"
                " VALUES ('a', 'Old', 'todo', '2026-01-01 09:00:00')"
            )
        )

    assert apply_migrations(engine) == ["0002_add_task_due_date.sql"]

    columns = {column["name"]: column for column in inspect(engine).get_columns("tasks")}
    assert "due_date" in columns
    assert columns["due_date"]["nullable"] is True
    assert str(columns["due_date"]["type"]) == "DATE"
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT due_date FROM tasks WHERE id = 'a'")) is None


def test_migration_files_are_numbered_in_sequence():
    names = sorted(path.name for path in MIGRATIONS_DIR.glob("*.sql"))

    numbers = [int(re.fullmatch(r"(\d{4})_[a-z0-9_]+\.sql", name).group(1)) for name in names]

    assert numbers == list(range(1, len(names) + 1))
