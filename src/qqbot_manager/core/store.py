from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from qqbot_manager.core.models import AIProvider, Agent, QQBinding, WorkflowNode


class ConfigStore:
    def __init__(self, db_path: str | Path):
        self._lock = threading.RLock()
        if str(db_path) == ":memory:":
            self.db_path = Path(":memory:")
            sqlite_target = ":memory:"
        else:
            self.db_path = Path(db_path)
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            sqlite_target = self.db_path
        self._conn = sqlite3.connect(sqlite_target, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode = OFF")
        self._conn.execute("PRAGMA synchronous = OFF")
        self._init_schema()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                PRAGMA foreign_keys = ON;

                CREATE TABLE IF NOT EXISTS ai_providers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    base_url TEXT NOT NULL DEFAULT '',
                    api_key TEXT NOT NULL DEFAULT '',
                    model TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS agents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    provider_id INTEGER REFERENCES ai_providers(id) ON DELETE SET NULL,
                    system_prompt TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1
                );

                CREATE TABLE IF NOT EXISTS workflow_nodes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id INTEGER NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    order_index INTEGER NOT NULL,
                    handler TEXT NOT NULL DEFAULT 'placeholder',
                    config TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS qq_bindings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_id INTEGER NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
                    qq_number TEXT NOT NULL UNIQUE,
                    display_name TEXT NOT NULL DEFAULT '',
                    enabled INTEGER NOT NULL DEFAULT 1
                );
                """
            )
            self._conn.commit()

    def save_provider(self, provider: AIProvider) -> int:
        with self._lock:
            if provider.id is None:
                cursor = self._conn.execute(
                    """
                    INSERT INTO ai_providers (name, kind, base_url, api_key, model)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (provider.name, provider.kind, provider.base_url, provider.api_key, provider.model),
                )
                self._conn.commit()
                return int(cursor.lastrowid)
            self._conn.execute(
                """
                UPDATE ai_providers
                SET name = ?, kind = ?, base_url = ?, api_key = ?, model = ?
                WHERE id = ?
                """,
                (provider.name, provider.kind, provider.base_url, provider.api_key, provider.model, provider.id),
            )
            self._conn.commit()
            return provider.id

    def list_providers(self) -> list[AIProvider]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM ai_providers ORDER BY id").fetchall()
        return [self._provider_from_row(row) for row in rows]

    def save_agent(self, agent: Agent) -> int:
        enabled = 1 if agent.enabled else 0
        with self._lock:
            if agent.id is None:
                cursor = self._conn.execute(
                    """
                    INSERT INTO agents (name, provider_id, system_prompt, enabled)
                    VALUES (?, ?, ?, ?)
                    """,
                    (agent.name, agent.provider_id, agent.system_prompt, enabled),
                )
                self._conn.commit()
                return int(cursor.lastrowid)
            self._conn.execute(
                """
                UPDATE agents
                SET name = ?, provider_id = ?, system_prompt = ?, enabled = ?
                WHERE id = ?
                """,
                (agent.name, agent.provider_id, agent.system_prompt, enabled, agent.id),
            )
            self._conn.commit()
            return agent.id

    def list_agents(self) -> list[Agent]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM agents ORDER BY id").fetchall()
        return [self._agent_from_row(row) for row in rows]

    def get_agent(self, agent_id: int) -> Agent | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
        return self._agent_from_row(row) if row else None

    def save_workflow_node(self, node: WorkflowNode) -> int:
        with self._lock:
            if node.id is None:
                cursor = self._conn.execute(
                    """
                    INSERT INTO workflow_nodes (agent_id, name, order_index, handler, config)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (node.agent_id, node.name, node.order_index, node.handler, node.config),
                )
                self._conn.commit()
                return int(cursor.lastrowid)
            self._conn.execute(
                """
                UPDATE workflow_nodes
                SET agent_id = ?, name = ?, order_index = ?, handler = ?, config = ?
                WHERE id = ?
                """,
                (node.agent_id, node.name, node.order_index, node.handler, node.config, node.id),
            )
            self._conn.commit()
            return node.id

    def list_workflow_nodes(self, agent_id: int) -> list[WorkflowNode]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM workflow_nodes WHERE agent_id = ? ORDER BY order_index, id",
                (agent_id,),
            ).fetchall()
        return [self._workflow_node_from_row(row) for row in rows]

    def save_qq_binding(self, binding: QQBinding) -> int:
        enabled = 1 if binding.enabled else 0
        with self._lock:
            if binding.id is None:
                cursor = self._conn.execute(
                    """
                    INSERT INTO qq_bindings (agent_id, qq_number, display_name, enabled)
                    VALUES (?, ?, ?, ?)
                    """,
                    (binding.agent_id, binding.qq_number, binding.display_name, enabled),
                )
                self._conn.commit()
                return int(cursor.lastrowid)
            self._conn.execute(
                """
                UPDATE qq_bindings
                SET agent_id = ?, qq_number = ?, display_name = ?, enabled = ?
                WHERE id = ?
                """,
                (binding.agent_id, binding.qq_number, binding.display_name, enabled, binding.id),
            )
            self._conn.commit()
            return binding.id

    def list_qq_bindings(self, agent_id: int | None = None) -> list[QQBinding]:
        with self._lock:
            if agent_id is None:
                rows = self._conn.execute("SELECT * FROM qq_bindings ORDER BY id").fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM qq_bindings WHERE agent_id = ? ORDER BY id",
                    (agent_id,),
                ).fetchall()
        return [self._qq_binding_from_row(row) for row in rows]

    def find_qq_binding(self, qq_number: str) -> QQBinding | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM qq_bindings WHERE qq_number = ? AND enabled = 1",
                (qq_number,),
            ).fetchone()
        return self._qq_binding_from_row(row) if row else None

    def seed_demo_data(self) -> None:
        if self.list_agents():
            return
        provider_id = self.save_provider(
            AIProvider(name="本地 Ollama", kind="ollama", base_url="http://127.0.0.1:11434", model="qwen2.5")
        )
        agent_id = self.save_agent(Agent(name="示例智能体", provider_id=provider_id, system_prompt="你是一个QQ助手"))
        self.save_workflow_node(WorkflowNode(agent_id=agent_id, name="消息接收", order_index=1))
        self.save_workflow_node(WorkflowNode(agent_id=agent_id, name="占位回复", order_index=2))
        self.save_qq_binding(QQBinding(agent_id=agent_id, qq_number="10001", display_name="测试QQ"))

    @staticmethod
    def _provider_from_row(row: sqlite3.Row) -> AIProvider:
        return AIProvider(
            id=row["id"],
            name=row["name"],
            kind=row["kind"],
            base_url=row["base_url"],
            api_key=row["api_key"],
            model=row["model"],
        )

    @staticmethod
    def _agent_from_row(row: sqlite3.Row) -> Agent:
        return Agent(
            id=row["id"],
            name=row["name"],
            provider_id=row["provider_id"],
            system_prompt=row["system_prompt"],
            enabled=bool(row["enabled"]),
        )

    @staticmethod
    def _workflow_node_from_row(row: sqlite3.Row) -> WorkflowNode:
        return WorkflowNode(
            id=row["id"],
            agent_id=row["agent_id"],
            name=row["name"],
            order_index=row["order_index"],
            handler=row["handler"],
            config=row["config"],
        )

    @staticmethod
    def _qq_binding_from_row(row: sqlite3.Row) -> QQBinding:
        return QQBinding(
            id=row["id"],
            agent_id=row["agent_id"],
            qq_number=row["qq_number"],
            display_name=row["display_name"],
            enabled=bool(row["enabled"]),
        )
