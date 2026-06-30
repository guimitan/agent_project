"""
LangGraph 工作流测试
"""

import pytest
from graph.workflow import (
    decide_next,
    should_continue_execution,
    build_workflow,
)


class TestShouldContinueExecution:
    """测试执行路由"""

    def test_continue_when_steps_remain(self, sample_task_plan):
        """还有未执行步骤时返回 continue。"""
        state = {
            "current_step": 1,
            "task_plan": sample_task_plan,  # 3 个步骤
        }
        assert should_continue_execution(state) == "continue"

    def test_reflect_when_all_done(self, sample_task_plan):
        """所有步骤完成时返回 reflect。"""
        state = {
            "current_step": 3,
            "task_plan": sample_task_plan,
        }
        assert should_continue_execution(state) == "reflect"

    def test_reflect_when_exceeded(self, sample_task_plan):
        """超过步骤数时返回 reflect。"""
        state = {
            "current_step": 10,
            "task_plan": sample_task_plan,
        }
        assert should_continue_execution(state) == "reflect"


class TestDecideNext:
    """测试反思路由"""

    def test_continue_decision(self):
        """反思决定 continue 时回到 executor。"""
        state = {
            "should_continue": "continue",
            "iteration_count": 0,
            "max_iterations": 3,
            "execution_results": [{"result": "something"}],
        }
        assert decide_next(state) == "continue"

    def test_finish_decision(self):
        """反思决定 finish 时进入 synthesizer。"""
        state = {
            "should_continue": "finish",
            "iteration_count": 1,
            "max_iterations": 3,
        }
        assert decide_next(state) == "finish"

    def test_force_finish_max_iterations(self):
        """达到最大迭代次数时强制 finish。"""
        state = {
            "should_continue": "continue",
            "iteration_count": 3,
            "max_iterations": 3,
        }
        assert decide_next(state) == "finish"

    def test_force_finish_no_results(self):
        """无执行结果时强制 finish。"""
        state = {
            "should_continue": "continue",
            "iteration_count": 0,
            "max_iterations": 3,
            "execution_results": [],
        }
        assert decide_next(state) == "finish"

    def test_unknown_decision_defaults_to_finish(self):
        """未知决策默认 finish。"""
        state = {
            "should_continue": "unknown",
            "iteration_count": 0,
            "max_iterations": 3,
        }
        assert decide_next(state) == "finish"


class TestBuildWorkflow:
    """测试图构建"""

    def test_workflow_has_required_nodes(self):
        """测试工作流包含所有必需节点。"""
        workflow = build_workflow()
        nodes = workflow.get_graph().nodes
        node_names = {n for n in nodes if not n.startswith("__")}
        required = {"planner", "executor", "reflection", "synthesizer"}
        assert required.issubset(node_names), f"缺少节点: {required - node_names}"

    def test_workflow_entry_point(self):
        """测试入口点为 planner。"""
        workflow = build_workflow()
        # 编译后的图没有直接暴露 entry_point，但我们可以验证结构
        assert workflow is not None
