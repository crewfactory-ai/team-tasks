import re

from sqlalchemy import create_engine, inspect, text

from app.db.migrate import MIGRATIONS_DIR, apply_migrations


def test_migrations_create_the_tables():
    engine = create_engine("sqlite://")
    apply_migrations(engine)

    assert "tasks" in set(inspect(engine).get_table_names())


def test_migrations_apply_only_once(engine):
    assert apply_migrations(engine) == []


def test_t01_ac_1_migration_0002_sets_existing_tasks_to_high(tmp_path, monkeypatch):
    first = MIGRATIONS_DIR / "0001_create_tasks.sql"
    (tmp_path / first.name).write_text(first.read_text())
    engine = create_engine("sqlite://")
    monkeypatch.setattr("app.db.migrate.MIGRATIONS_DIR", tmp_path)
    assert apply_migrations(engine) == ["0001_create_tasks.sql"]
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tasks (id, title, status, created_at)"
                " VALUES ('old', 'Old task', 'todo', '2026-01-01 00:00:00')"
            )
        )
    monkeypatch.undo()

    applied = apply_migrations(engine)

    assert applied == ["0002_add_task_priority.sql"]
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT id, priority FROM tasks")).all()
    assert [tuple(row) for row in rows] == [("old", "high")]


def test_migration_files_are_numbered_in_sequence():
    names = sorted(path.name for path in MIGRATIONS_DIR.glob("*.sql"))

    numbers = [int(re.fullmatch(r"(\d{4})_[a-z0-9_]+\.sql", name).group(1)) for name in names]

    assert numbers == list(range(1, len(names) + 1))
