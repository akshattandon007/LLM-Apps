"""SQLite storage for agent output histories and drift records."""

import sqlite3
from datetime import datetime

from .models import AgentOutput, DriftRecord, DriftSeverity


class DriftStore:
    """Persistent storage for agent outputs and drift events."""

    def __init__(self, db_path: str = "driftwatch.db"):
        self.db_path = db_path
        self._conn: sqlite3.Connection | None = None

    def connect(self):
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
            self._migrate()
        return self._conn

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def _migrate(self):
        conn = self.connect()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS agent_outputs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL,
                text TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                round_number INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS drift_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_a TEXT NOT NULL,
                agent_b TEXT NOT NULL,
                similarity REAL NOT NULL,
                similarity_baseline REAL NOT NULL,
                delta REAL NOT NULL,
                timestamp TEXT NOT NULL,
                severity TEXT NOT NULL DEFAULT 'none',
                alignment_notes TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_drift_time ON drift_records(timestamp);
            CREATE INDEX IF NOT EXISTS idx_agent_outputs_agent ON agent_outputs(agent_name);  # noqa: E501
        """)
        conn.commit()

    def save_output(self, output: AgentOutput):
        conn = self.connect()
        conn.execute(
            "INSERT INTO agent_outputs (agent_name, text, timestamp, round_number) VALUES (?, ?, ?, ?)",
            (
                output.agent_name,
                output.text,
                output.timestamp.isoformat(),
                output.round_number,
            ),
        )
        conn.commit()

    def save_drift(self, record: DriftRecord):
        conn = self.connect()
        conn.execute(
            "INSERT INTO drift_records (agent_a, agent_b, similarity, similarity_baseline, delta, timestamp, severity, alignment_notes) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record.agent_a,
                record.agent_b,
                record.similarity,
                record.similarity_baseline,
                record.delta,
                record.timestamp.isoformat(),
                record.severity.value,
                record.alignment_notes,
            ),
        )
        conn.commit()

    def get_recent_outputs(self, agent_name: str, limit: int = 50) -> list[AgentOutput]:
        conn = self.connect()
        rows = conn.execute(
            "SELECT agent_name, text, timestamp, round_number FROM agent_outputs WHERE agent_name = ? ORDER BY round_number DESC LIMIT ?",
            (agent_name, limit),
        ).fetchall()
        return [
            AgentOutput(
                agent_name=r["agent_name"],
                text=r["text"],
                timestamp=datetime.fromisoformat(r["timestamp"]),
                round_number=r["round_number"],
            )
            for r in rows
        ]

    def get_all_agents(self) -> list[str]:
        conn = self.connect()
        rows = conn.execute("SELECT DISTINCT agent_name FROM agent_outputs").fetchall()
        return [r["agent_name"] for r in rows]

    def get_recent_drift(self, limit: int = 100) -> list[DriftRecord]:
        conn = self.connect()
        rows = conn.execute(
            "SELECT agent_a, agent_b, similarity, similarity_baseline, delta, timestamp, severity, alignment_notes FROM drift_records ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [
            DriftRecord(
                agent_a=r["agent_a"],
                agent_b=r["agent_b"],
                similarity=r["similarity"],
                similarity_baseline=r["similarity_baseline"],
                delta=r["delta"],
                timestamp=datetime.fromisoformat(r["timestamp"]),
                severity=DriftSeverity(r["severity"]),
                alignment_notes=r["alignment_notes"],
            )
            for r in rows
        ]

    def get_baseline_similarity(self, agent_a: str, agent_b: str) -> float | None:
        """Get the mean similarity from the first N records as baseline."""
        conn = self.connect()
        rows = conn.execute(
            """SELECT similarity FROM drift_records
               WHERE (agent_a = ? AND agent_b = ?) OR (agent_a = ? AND agent_b = ?)
               ORDER BY timestamp ASC LIMIT 5""",
            (agent_a, agent_b, agent_b, agent_a),
        ).fetchall()
        if not rows:
            return None
        vals = [r["similarity"] for r in rows]
        return sum(vals) / len(vals)
