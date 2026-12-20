from functools import wraps

from django.db import connection, transaction


def consistent_read(view):
    """Keep all queries, including template rendering, on one database snapshot."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            return view(*args, **kwargs)
    return wrapped
