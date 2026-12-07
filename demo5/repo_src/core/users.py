"""User lookup shared by every service."""
from core.db import connection


def get_user_record(user_id, include_deleted=False):
    """Return the stored record for a user, or None.

    Deleted users are only returned when include_deleted is true.
    """
    row = connection().fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))
    if row is None:
        return None
    if row["deleted_at"] is not None and not include_deleted:
        return None
    return dict(row)


def get_user_records(user_ids):
    return [get_user_record(user_id) for user_id in user_ids]
