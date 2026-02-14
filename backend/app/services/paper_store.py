from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Dict, List, Optional

from app.config import get_settings


def _now() -> str:
    return datetime.utcnow().isoformat()


class PaperStore:
    def __init__(self) -> None:
        self.settings = get_settings()
        os.makedirs(self.settings.papers_dir, exist_ok=True)

    def _load(self) -> Dict[str, dict]:
        if not os.path.exists(self.settings.papers_index_file):
            return {}
        with open(self.settings.papers_index_file, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _save(self, data: Dict[str, dict]) -> None:
        os.makedirs(os.path.dirname(self.settings.papers_index_file), exist_ok=True)
        with open(self.settings.papers_index_file, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)

    def list_papers(self) -> List[dict]:
        data = self._load()
        return list(data.values())

    def get(self, paper_id: str) -> Optional[dict]:
        return self._load().get(paper_id)

    def create(self, paper_id: str, filename: str, status: str) -> dict:
        data = self._load()
        entry = {
            "paper_id": paper_id,
            "filename": filename,
            "status": status,
            "created_at": _now(),
            "updated_at": _now(),
        }
        data[paper_id] = entry
        self._save(data)
        return entry

    def update(self, paper_id: str, status: str, error: Optional[str] = None) -> dict:
        data = self._load()
        entry = data.get(paper_id, {"paper_id": paper_id})
        entry.update(
            {
                "status": status,
                "error": error,
                "updated_at": _now(),
            }
        )
        data[paper_id] = entry
        self._save(data)
        return entry
