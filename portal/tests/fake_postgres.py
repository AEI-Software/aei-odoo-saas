"""Connection double for the portal tests: answers pg_try_advisory_lock and records every statement."""


class FakePostgres:
    """Minimal psycopg2-like connection used by the tenant lock and the create route."""

    def __init__(self, lock_granted=True):
        self.lock_granted = lock_granted
        self.statements = []
        self.params = []
        self.closed = False
        self.autocommit = False

    def cursor(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.statements.append(sql)
        self.params.append(params[0] if params else None)

    def fetchone(self):
        return (self.lock_granted,)

    def close(self):
        self.closed = True
