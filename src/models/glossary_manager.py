"""
术语库管理器。
提供术语条目的 CRUD 操作、CSV 导入/导出、模糊搜索。
"""

import csv
import io
import json
import os
import uuid
from datetime import datetime
from typing import Optional


class GlossaryEntry:
    """单条术语条目。"""

    def __init__(
        self,
        source_term: str,
        target_term: str,
        domain: str = "",
        notes: str = "",
        entry_id: str | None = None,
        created_at: str | None = None,
    ):
        self.id = entry_id or str(uuid.uuid4())
        self.source_term = source_term.strip()
        self.target_term = target_term.strip()
        self.domain = domain.strip()
        self.notes = notes.strip()
        self.created_at = created_at or datetime.now().isoformat()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "source_term": self.source_term,
            "target_term": self.target_term,
            "domain": self.domain,
            "notes": self.notes,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "GlossaryEntry":
        return cls(
            source_term=data["source_term"],
            target_term=data["target_term"],
            domain=data.get("domain", ""),
            notes=data.get("notes", ""),
            entry_id=data.get("id"),
            created_at=data.get("created_at"),
        )


class GlossaryManager:
    """术语库的持久化存储与管理。"""

    def __init__(self, file_path: str):
        self._file_path = file_path
        self._entries: list[GlossaryEntry] = []
        self._load()

    # ---- 持久化 ----

    def _load(self):
        """从 JSON 文件加载术语库。"""
        if not os.path.exists(self._file_path):
            self._entries = []
            return
        try:
            with open(self._file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._entries = [
                GlossaryEntry.from_dict(e) for e in data.get("entries", [])
            ]
        except (json.JSONDecodeError, KeyError) as e:
            print(f"[GlossaryManager] Failed to load glossary: {e}")
            self._entries = []

    def _save(self):
        """保存术语库到 JSON 文件。"""
        os.makedirs(os.path.dirname(self._file_path), exist_ok=True)
        data = {
            "version": "1.0",
            "entries": [e.to_dict() for e in self._entries],
        }
        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    # ---- CRUD ----

    def add_entry(
        self,
        source_term: str,
        target_term: str,
        domain: str = "",
        notes: str = "",
    ) -> GlossaryEntry:
        """添加术语条目。source_term + target_term 相同时跳过。

        Returns:
            新添加的条目，若已存在则返回现有条目。
        """
        # 查重
        existing = self.find_by_terms(source_term, target_term)
        if existing:
            # 更新 domain 和 notes（如果提供了新值）
            if domain:
                existing.domain = domain
            if notes:
                existing.notes = notes
            self._save()
            return existing

        entry = GlossaryEntry(
            source_term=source_term,
            target_term=target_term,
            domain=domain,
            notes=notes,
        )
        self._entries.append(entry)
        self._save()
        return entry

    def update_entry(
        self,
        entry_id: str,
        source_term: str | None = None,
        target_term: str | None = None,
        domain: str | None = None,
        notes: str | None = None,
    ) -> bool:
        """更新术语条目。

        Returns:
            是否找到并更新了条目。
        """
        entry = self.get_by_id(entry_id)
        if not entry:
            return False
        if source_term is not None:
            entry.source_term = source_term.strip()
        if target_term is not None:
            entry.target_term = target_term.strip()
        if domain is not None:
            entry.domain = domain.strip()
        if notes is not None:
            entry.notes = notes.strip()
        self._save()
        return True

    def delete_entry(self, entry_id: str) -> bool:
        """删除术语条目。"""
        for i, entry in enumerate(self._entries):
            if entry.id == entry_id:
                self._entries.pop(i)
                self._save()
                return True
        return False

    def get_by_id(self, entry_id: str) -> GlossaryEntry | None:
        """按 ID 获取条目。"""
        for entry in self._entries:
            if entry.id == entry_id:
                return entry
        return None

    def find_by_terms(self, source_term: str, target_term: str) -> GlossaryEntry | None:
        """按 source_term + target_term 查找（不区分大小写）。"""
        s = source_term.strip().lower()
        t = target_term.strip().lower()
        for entry in self._entries:
            if entry.source_term.lower() == s and entry.target_term.lower() == t:
                return entry
        return None

    def search(self, keyword: str) -> list[GlossaryEntry]:
        """模糊搜索：匹配 source_term、target_term、domain、notes 中任一字段。"""
        kw = keyword.lower()
        results = []
        for entry in self._entries:
            if (
                kw in entry.source_term.lower()
                or kw in entry.target_term.lower()
                or kw in entry.domain.lower()
                or kw in entry.notes.lower()
            ):
                results.append(entry)
        return results

    # ---- 术语注入用：扫描文本中的匹配术语 ----

    def find_matches_in_text(self, text: str) -> list[GlossaryEntry]:
        """在输入文本中查找匹配的术语条目。

        将 source_term 在文本中进行子串匹配，返回匹配到的术语。
        按术语长度降序排列（优先匹配长术语，避免短术语截断长术语）。
        """
        matches = []
        for entry in self._entries:
            if entry.source_term.lower() in text.lower():
                matches.append(entry)
        # 按 source_term 长度降序排列
        matches.sort(key=lambda e: len(e.source_term), reverse=True)
        return matches

    # ---- 导入导出 ----

    def export_csv(self) -> str:
        """导出为 CSV 字符串。

        CSV 列: source_term, target_term, domain, notes
        """
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["source_term", "target_term", "domain", "notes"])
        for entry in self._entries:
            writer.writerow(
                [entry.source_term, entry.target_term, entry.domain, entry.notes]
            )
        return output.getvalue()

    def import_csv(self, csv_text: str, mode: str = "skip") -> tuple[int, int]:
        """从 CSV 字符串导入术语。

        CSV 需包含列: source_term, target_term, domain(可选), notes(可选)

        Args:
            csv_text: CSV 文本内容。
            mode: 去重策略 — "skip"（跳过已有）、"update"（更新 domain/notes）。

        Returns:
            (imported_count, skipped_count)
        """
        reader = csv.DictReader(io.StringIO(csv_text))
        imported = 0
        skipped = 0

        # 验证必需列
        if reader.fieldnames is None or "source_term" not in reader.fieldnames or "target_term" not in reader.fieldnames:
            raise ValueError("CSV 文件缺少必需的列: source_term, target_term")

        for row in reader:
            source = row.get("source_term", "").strip()
            target = row.get("target_term", "").strip()
            if not source or not target:
                continue

            domain = row.get("domain", "").strip()
            notes = row.get("notes", "").strip()

            existing = self.find_by_terms(source, target)
            if existing:
                if mode == "update":
                    if domain:
                        existing.domain = domain
                    if notes:
                        existing.notes = notes
                skipped += 1
            else:
                self.add_entry(source, target, domain, notes)
                imported += 1

        self._save()
        return imported, skipped

    # ---- 属性 ----

    @property
    def entries(self) -> list[GlossaryEntry]:
        return list(self._entries)

    @property
    def count(self) -> int:
        return len(self._entries)

    @property
    def file_path(self) -> str:
        return self._file_path
