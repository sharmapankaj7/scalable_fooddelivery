"""Common pagination helper."""
from fastapi import Query
from sqlalchemy.orm import Query as OrmQuery


class PaginationParams:
    def __init__(self, page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)):
        self.page = page
        self.size = size

    def apply(self, q: OrmQuery):
        return q.offset((self.page - 1) * self.size).limit(self.size)
