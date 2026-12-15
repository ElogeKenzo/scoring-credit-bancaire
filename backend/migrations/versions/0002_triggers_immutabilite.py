"""Triggers d'immutabilité, écrits dans les deux dialectes."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TABLES = (
    ("evaluation", "evaluation_immuable", "evaluation immuable"),
    ("journal_audit", "audit_immuable", "journal immuable"),
)
EVENTS = (("UPDATE", "upd"), ("DELETE", "del"))


def upgrade() -> None:
    sqlite = op.get_bind().dialect.name == "sqlite"
    for table, trigger, message in TABLES:
        if sqlite:
            for event, suffix in EVENTS:
                op.execute(
                    f"CREATE TRIGGER {trigger}_{suffix} BEFORE {event} ON {table}\n"
                    f"BEGIN SELECT RAISE(ABORT, '{message}'); END"
                )
            continue
        op.execute(
            f"CREATE FUNCTION {trigger}() RETURNS trigger LANGUAGE plpgsql AS $$ "
            f"BEGIN RAISE EXCEPTION '{message}' USING ERRCODE = 'integrity_constraint_violation'; "
            "END $$"
        )
        for event, suffix in EVENTS:
            op.execute(
                f"CREATE TRIGGER {trigger}_{suffix} BEFORE {event} ON {table} "
                f"FOR EACH ROW EXECUTE FUNCTION {trigger}()"
            )
        # TRUNCATE n'existe pas sur SQLite et contourne les triggers de ligne.
        op.execute(
            f"CREATE TRIGGER {trigger}_trunc BEFORE TRUNCATE ON {table} "
            f"FOR EACH STATEMENT EXECUTE FUNCTION {trigger}()"
        )


def downgrade() -> None:
    sqlite = op.get_bind().dialect.name == "sqlite"
    for _table, trigger, _message in TABLES:
        if sqlite:
            for _event, suffix in EVENTS:
                op.execute(f"DROP TRIGGER {trigger}_{suffix}")
        else:
            op.execute(f"DROP FUNCTION {trigger}() CASCADE")
