"""
Database Gateway - بوابة قاعدة بيانات معزولة
تستخدم sqlite3 المدمج مع تحميل كسول صارم (Strict Lazy Loading).
"""
from typing import Any, Dict
from .base_gateway import BaseGateway

class DatabaseGateway(BaseGateway):
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._conn = None
        self._sqlite3 = None  # Lazy loading placeholder

    def _get_sqlite3(self):
        if self._sqlite3 is None:
            import sqlite3
            self._sqlite3 = sqlite3
        return self._sqlite3

    def connect(self) -> bool:
        sqlite3 = self._get_sqlite3()
        try:
            self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
            return True
        except Exception:
            return False

    def disconnect(self) -> bool:
        if self._conn:
            self._conn.close()
            self._conn = None
        return True

    def execute(self, query: str, params: tuple = ()) -> Dict[str, Any]:
        if not self._conn:
            self.connect()
        
        cursor = self._conn.cursor()
        try:
            cursor.execute(query, params)
            if query.strip().upper().startswith("SELECT"):
                rows = [dict(row) for row in cursor.fetchall()]
                return {"success": True, "rows": rows, "rowcount": cursor.rowcount}
            else:
                self._conn.commit()
                return {"success": True, "rowcount": cursor.rowcount}
        except Exception as e:
            self._conn.rollback()
            return {"success": False, "error": str(e)}
