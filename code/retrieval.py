import sqlite3
from contextlib import closing
from pathlib import Path


def _open_read_only(database_path):
    uri = database_path.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def get_deliveries(dataset_dir, case_id, as_of):
    """Return the case's deliveries through an inclusive YYYY-MM-DD cutoff."""
    dataset_dir = Path(dataset_dir)
    scopes_uri = (dataset_dir / "case_scopes.sqlite").resolve().as_uri() + "?mode=ro"

    with closing(_open_read_only(dataset_dir / "delivery_report.sqlite")) as connection:
        connection.execute("ATTACH DATABASE ? AS scopes_db", (scopes_uri,))
        rows = connection.execute(
            """
            SELECT d.*
            FROM delivery_report AS d
            JOIN scopes_db.case_scopes AS s ON s.scope_id = d.scope_id
            WHERE s.case_id = ? AND d.delivery_date <= ?
            ORDER BY d.delivery_date, d.delivery_id
            """,
            (case_id, as_of),
        )
        return [dict(row) for row in rows]


def get_secondary_reports(dataset_dir, delivery_ids, as_of):
    """Return all supplied deliveries' secondary snapshots published by as_of."""
    delivery_ids = tuple(delivery_ids)
    if not delivery_ids:
        return []

    placeholders = ", ".join("?" for _ in delivery_ids)
    with closing(_open_read_only(Path(dataset_dir) / "secondary_reports.sqlite")) as connection:
        rows = connection.execute(
            f"""
            SELECT *
            FROM secondary_reports
            WHERE delivery_id IN ({placeholders}) AND reported_on <= ?
            ORDER BY reported_on, report_id
            """,
            (*delivery_ids, as_of),
        )
        return [dict(row) for row in rows]