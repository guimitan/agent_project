"""
TaskDatabase 持久化层测试
"""

import os
import pytest
import tempfile
from storage.database import TaskDatabase


class TestTaskDatabase:
    """测试 TaskDatabase CRUD 操作"""

    @pytest.fixture
    def db(self):
        """创建临时数据库用于测试。"""
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        database = TaskDatabase(db_path=path)
        yield database
        # 清理
        try:
            os.unlink(path)
            os.unlink(path + "-wal")
            os.unlink(path + "-shm")
        except OSError:
            pass

    def test_create_task(self, db):
        """测试创建任务。"""
        task_plan = [
            {"id": 1, "description": "搜索", "tool_name": "web_search"},
        ]
        task_id = db.create_task("测试问题", task_plan)
        assert task_id > 0

    def test_save_step_result(self, db):
        """测试保存步骤结果。"""
        task_id = db.create_task("测试", [])
        db.save_step_result(task_id, 1, "搜索", "web_search", "结果文本")
        # 不抛异常即成功

    def test_update_task(self, db):
        """测试更新任务状态。"""
        task_id = db.create_task("测试", [])
        db.update_task(task_id, status="completed", final_report="报告内容", iteration_count=2)
        task = db.get_task(task_id)
        assert task is not None
        assert task["status"] == "completed"
        assert task["final_report"] == "报告内容"
        assert task["iteration_count"] == 2

    def test_get_task_not_exists(self, db):
        """测试获取不存在的任务。"""
        task = db.get_task(99999)
        assert task is None

    def test_get_task_with_steps(self, db):
        """测试获取任务及其步骤。"""
        task_id = db.create_task("测试问题", [])
        db.save_step_result(task_id, 1, "步骤1", "web_search", "结果1")
        db.save_step_result(task_id, 2, "步骤2", "calculator", "结果2")
        db.update_task(task_id, status="completed", final_report="报告")

        task = db.get_task(task_id)
        assert task is not None
        assert len(task["steps"]) == 2
        assert task["steps"][0]["description"] == "步骤1"
        assert task["steps"][1]["description"] == "步骤2"

    def test_get_recent_tasks(self, db):
        """测试获取最近任务列表。"""
        for i in range(5):
            task_id = db.create_task(f"问题 {i}", [])
            db.update_task(task_id, status="completed")

        tasks = db.get_recent_tasks(limit=3)
        assert len(tasks) == 3

    def test_export_to_json(self, db):
        """测试导出为 JSON。"""
        task_id = db.create_task("导出测试", [{"id": 1, "description": "步骤1"}])
        db.save_step_result(task_id, 1, "步骤1", "web_search", "结果")
        db.update_task(task_id, status="completed", final_report="报告内容")

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "export.json")
            result_path = db.export_to_json(task_id, output_path)
            assert os.path.exists(result_path)

    def test_export_nonexistent_task(self, db):
        """测试导出不存在的任务。"""
        with pytest.raises(ValueError, match="不存在"):
            db.export_to_json(99999)

    def test_update_partial_fields(self, db):
        """测试部分字段更新。"""
        task_id = db.create_task("测试", [])
        db.update_task(task_id, status="running")
        task = db.get_task(task_id)
        assert task["status"] == "running"
        # 其他字段不受影响
        assert task["final_report"] is None
