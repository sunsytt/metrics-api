"""Capa de datos: todas las consultas a MongoDB viven aquí."""
from datetime import datetime

from pymongo.collection import Collection


class HitRepository:
    def __init__(self, hits: Collection):
        self.hits = hits

    def add(self, *, blog_id: int, path: str, visitor: str, referrer: str | None, ts: datetime) -> None:
        self.hits.insert_one(
            {
                "blog_id": blog_id,
                "path": path,
                "visitor": visitor,
                "referrer": referrer,
                "day": ts.strftime("%Y-%m-%d"),
                "ts": ts,
            }
        )

    def recent_count(self, visitor: str, since: datetime) -> int:
        return self.hits.count_documents({"visitor": visitor, "ts": {"$gte": since}})

    def totals(self, blog_id: int, first_day: str) -> tuple[int, int]:
        match = {"blog_id": blog_id, "day": {"$gte": first_day}}
        visits = self.hits.count_documents(match)
        unique = len(self.hits.distinct("visitor", match))
        return visits, unique

    def by_day(self, blog_id: int, first_day: str) -> list[dict]:
        """[{day, visits, unique}] solo de los días con datos."""
        rows = self.hits.aggregate(
            [
                {"$match": {"blog_id": blog_id, "day": {"$gte": first_day}}},
                {"$group": {"_id": {"day": "$day", "v": "$visitor"}, "n": {"$sum": 1}}},
                {"$group": {"_id": "$_id.day", "visits": {"$sum": "$n"}, "unique": {"$sum": 1}}},
                {"$sort": {"_id": 1}},
            ]
        )
        return [{"day": r["_id"], "visits": r["visits"], "unique": r["unique"]} for r in rows]

    def top_paths(self, blog_id: int, first_day: str, limit: int) -> list[dict]:
        rows = self.hits.aggregate(
            [
                {"$match": {"blog_id": blog_id, "day": {"$gte": first_day}}},
                {"$group": {"_id": {"p": "$path", "v": "$visitor"}, "n": {"$sum": 1}}},
                {"$group": {"_id": "$_id.p", "visits": {"$sum": "$n"}, "unique": {"$sum": 1}}},
                {"$sort": {"visits": -1, "_id": 1}},
                {"$limit": limit},
            ]
        )
        return [{"path": r["_id"], "visits": r["visits"], "unique": r["unique"]} for r in rows]

    def top_referrers(self, blog_id: int, first_day: str, limit: int) -> list[dict]:
        rows = self.hits.aggregate(
            [
                {"$match": {"blog_id": blog_id, "day": {"$gte": first_day}, "referrer": {"$ne": None}}},
                {"$group": {"_id": "$referrer", "visits": {"$sum": 1}}},
                {"$sort": {"visits": -1, "_id": 1}},
                {"$limit": limit},
            ]
        )
        return [{"host": r["_id"], "visits": r["visits"]} for r in rows]
