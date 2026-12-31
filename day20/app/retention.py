"""Privacy data export, erasure preserving token budgets, and scheduled text purge."""

from app import repo
from app.db import Database
from app.domain import User

ERASED = "[erased]"


def export_user_data(db: Database, user: User) -> dict[str, object]:
    """Return the user's profile, un-erased questions, feedback, and tickets (never hashes)."""
    with db.session() as conn:
        questions = conn.execute(
            "SELECT question_masked, status, created_at FROM interactions "
            "WHERE tenant_id = ? AND user_id = ? AND question_masked != ? "
            "ORDER BY created_at DESC",
            (user.tenant_id, user.id, ERASED),
        ).fetchall()
        feedback = conn.execute(
            "SELECT interaction_id, rating, created_at FROM feedback "
            "WHERE user_id = ? ORDER BY created_at DESC",
            (user.id,),
        ).fetchall()
        tickets = conn.execute(
            "SELECT id, title, body, category, status, created_at FROM tickets "
            "WHERE tenant_id = ? AND user_id = ? ORDER BY created_at DESC",
            (user.tenant_id, user.id),
        ).fetchall()
    return {
        "profile": {
            "email": user.email,
            "role": user.role,
            "departments": sorted(user.departments),
        },
        "questions": [dict(r) for r in questions],
        "feedback": [dict(r) for r in feedback],
        "tickets": [dict(r) for r in tickets],
    }


def erase_user_data(db: Database, user: User, now: float) -> dict[str, int]:
    """Erase personal text and unlink user_id while keeping token totals for budget control."""
    with db.session(write=True) as conn:
        feedback = conn.execute("DELETE FROM feedback WHERE user_id = ?", (user.id,)).rowcount
        questions = conn.execute(
            "UPDATE interactions SET question_masked = ?, user_id = ? WHERE user_id = ?",
            (ERASED, ERASED, user.id),
        ).rowcount
        tickets = conn.execute(
            "UPDATE tickets SET title = ?, body = ? WHERE user_id = ?",
            (ERASED, ERASED, user.id),
        ).rowcount
        conn.execute("DELETE FROM pending_actions WHERE user_id = ?", (user.id,))
        repo.add_audit(conn, user.tenant_id, user.id, "data_erased", "", now)
    return {"questions": questions, "feedback": feedback, "tickets": tickets}


def purge_old_text(db: Database, keep_days: int, now: float) -> int:
    """Replace masked question text older than keep_days with ERASED."""
    cutoff = now - keep_days * 86_400
    with db.session(write=True) as conn:
        return conn.execute(
            "UPDATE interactions SET question_masked = ? "
            "WHERE created_at < ? AND question_masked != ?",
            (ERASED, cutoff, ERASED),
        ).rowcount
