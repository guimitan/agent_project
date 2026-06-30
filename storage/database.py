"""
数据持久化模块
使用 SQLite 存储任务执行历史，支持 JSON 导出。
方便面试时展示历史记录和系统可靠性。
"""

import json
import os
import sqlite3
from datetime import datetime
from typing import Any
from utils.logger import logger


class TaskDatabase:
    """
    SQLite 任务数据库。

    表结构:
    - tasks: 任务主表（用户输入、最终报告、时间戳等）
    - execution_steps: 执行步骤详情表（关联 tasks 表）
    """

    def __init__(self, db_path: str = "./data/agent_tasks.db"):
        """
        Args:
            db_path: SQLite 数据库文件路径
        """
        self.db_path = db_path
        self._ensure_db_dir()
        self._init_tables()
        logger.info("数据库已初始化: %s", db_path)

    def _ensure_db_dir(self) -> None:
        """确保数据库目录存在。"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接。"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")  # 提升并发性能
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_tables(self) -> None:
        """初始化表结构。"""
        with self._get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_input TEXT NOT NULL,
                    task_plan_json TEXT,
                    final_report TEXT,
                    status TEXT DEFAULT 'running',
                    iteration_count INTEGER DEFAULT 0,
                    error TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS execution_steps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id INTEGER NOT NULL,
                    step_number INTEGER NOT NULL,
                    description TEXT,
                    tool_name TEXT,
                    result TEXT,
                    error TEXT,
                    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
                );
            """)

    def create_task(self, user_input: str, task_plan: list[dict]) -> int:
        """
        创建新任务记录。

        Args:
            user_input: 用户原始输入
            task_plan: 任务执行计划

        Returns:
            任务 ID
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO tasks (user_input, task_plan_json, status) VALUES (?, ?, ?)",
                (user_input, json.dumps(task_plan, ensure_ascii=False), "running"),
            )
            task_id = cursor.lastrowid
            logger.info("任务已创建: id=%d, input=%s", task_id, user_input[:80])
            return task_id

    def save_step_result(
        self,
        task_id: int,
        step_number: int,
        description: str,
        tool_name: str | None,
        result: str,
        error: str = "",
    ) -> None:
        """
        保存单个步骤的执行结果。

        Args:
            task_id: 任务 ID
            step_number: 步骤编号
            description: 步骤描述
            tool_name: 使用的工具名称
            result: 执行结果
            error: 错误信息（如有）
        """
        with self._get_connection() as conn:
            conn.execute(
                """INSERT INTO execution_steps
                   (task_id, step_number, description, tool_name, result, error)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (task_id, step_number, description, tool_name, result, error),
            )
        logger.debug("步骤结果已保存: task=%d, step=%d", task_id, step_number)

    def update_task(
        self,
        task_id: int,
        status: str | None = None,
        final_report: str | None = None,
        iteration_count: int | None = None,
        error: str | None = None,
    ) -> None:
        """
        更新任务状态。

        Args:
            task_id: 任务 ID
            status: 任务状态
            final_report: 最终报告
            iteration_count: 迭代次数
            error: 错误信息
        """
        fields = []
        values = []

        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if final_report is not None:
            fields.append("final_report = ?")
            values.append(final_report)
        if iteration_count is not None:
            fields.append("iteration_count = ?")
            values.append(iteration_count)
        if error is not None:
            fields.append("error = ?")
            values.append(error)

        if status == "completed" or status == "failed":
            fields.append("completed_at = ?")
            values.append(datetime.now().isoformat())

        if fields:
            values.append(task_id)
            with self._get_connection() as conn:
                conn.execute(
                    f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?",
                    values,
                )
            logger.info("任务已更新: id=%d, %s", task_id, ", ".join(fields))

    def get_task(self, task_id: int) -> dict[str, Any] | None:
        """
        获取任务详情。

        Args:
            task_id: 任务 ID

        Returns:
            任务字典，不存在则返回 None
        """
        with self._get_connection() as conn:
            task = conn.execute(
                "SELECT * FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()

            if task is None:
                return None

            steps = conn.execute(
                "SELECT * FROM execution_steps WHERE task_id = ? ORDER BY step_number",
                (task_id,),
            ).fetchall()

            return {
                "id": task["id"],
                "user_input": task["user_input"],
                "task_plan": json.loads(task["task_plan_json"] or "[]"),
                "final_report": task["final_report"],
                "status": task["status"],
                "iteration_count": task["iteration_count"],
                "error": task["error"],
                "created_at": task["created_at"],
                "completed_at": task["completed_at"],
                "steps": [
                    {
                        "step_number": s["step_number"],
                        "description": s["description"],
                        "tool_name": s["tool_name"],
                        "result": s["result"],
                        "error": s["error"],
                    }
                    for s in steps
                ],
            }

    def get_recent_tasks(self, limit: int = 20) -> list[dict[str, Any]]:
        """
        获取最近的任务列表。

        Args:
            limit: 最大返回数量

        Returns:
            任务列表（不含步骤详情）
        """
        with self._get_connection() as conn:
            tasks = conn.execute(
                """SELECT id, user_input, status, iteration_count, error,
                          created_at, completed_at
                   FROM tasks
                   ORDER BY created_at DESC
                   LIMIT ?""",
                (limit,),
            ).fetchall()

            return [dict(t) for t in tasks]

    def export_to_json(self, task_id: int, output_path: str | None = None) -> str:
        """
        导出任务为 JSON 文件。

        Args:
            task_id: 任务 ID
            output_path: 输出路径，默认存储到 ./data/ 目录

        Returns:
            JSON 文件路径

        Raises:
            ValueError: 任务不存在
        """
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"任务 {task_id} 不存在")

        if output_path is None:
            output_dir = "./data/exports"
            os.makedirs(output_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = os.path.join(output_dir, f"task_{task_id}_{timestamp}.json")

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(task, f, ensure_ascii=False, indent=2, default=str)

        logger.info("任务已导出: %s", output_path)
        return output_path


# ── 全局数据库实例（单例） ──
_db_instance = None


def get_database(db_path: str | None = None) -> TaskDatabase:
    """
    获取数据库实例。

    Args:
        db_path: 数据库路径，默认使用配置中的路径

    Returns:
        TaskDatabase 实例
    """
    global _db_instance
    if _db_instance is None:
        if db_path is None:
            from config.settings import settings
            db_path = settings.DB_PATH
        _db_instance = TaskDatabase(db_path)
    return _db_instance
