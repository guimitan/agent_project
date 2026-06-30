"""
AgentState 状态定义测试
"""

from state.agent_state import create_initial_state, AgentState


class TestCreateInitialState:
    """测试初始状态创建"""

    def test_basic_creation(self):
        """测试基本状态创建。"""
        state = create_initial_state("测试问题")
        assert state["user_input"] == "测试问题"
        assert state["task_plan"] == []
        assert state["current_step"] == 0
        assert state["execution_results"] == []
        assert state["iteration_count"] == 0
        assert state["max_iterations"] == 3  # 默认值
        assert state["final_report"] == ""
        assert state["error"] == ""

    def test_custom_max_iterations(self):
        """测试自定义最大迭代次数。"""
        state = create_initial_state("测试", max_iterations=5)
        assert state["max_iterations"] == 5

    def test_all_keys_present(self):
        """测试所有必需字段都存在。"""
        state = create_initial_state("test")
        required_keys = [
            "messages", "user_input", "task_plan", "current_step",
            "execution_results", "iteration_count", "max_iterations",
            "reflection_feedback", "should_continue", "final_report", "error",
        ]
        for key in required_keys:
            assert key in state, f"缺少字段: {key}"
