"""
Agent 系统评测脚本 (Evaluation Harness)

在标准测试集上运行 Agent，收集量化指标，输出评测报告。

运行方式:
    python eval.py              # 运行所有评测
    python eval.py --quick      # 快速模式（少量用例）
    python eval.py --output report.json  # 输出 JSON 报告

评测维度:
    1. 任务完成率 — 所有子任务是否成功执行
    2. 规划合理性  — 子任务拆解是否合理（数量、粒度）
    3. 反思有效性 — Reflection 是否做出了正确决策
    4. 报告完整性 — 最终报告是否包含所有必需部分
"""

import json
import sys
import time
import argparse
from datetime import datetime
from pathlib import Path

# 确保项目根目录在路径中
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from state.agent_state import create_initial_state
from graph.workflow import get_workflow
from utils.llm import create_llm
from utils.logger import logger


# ═══════════════════════════════════════════════════════
# 评测用例集
# ═══════════════════════════════════════════════════════

EVAL_CASES = [
    {
        "id": "eval-001",
        "category": "search",
        "input": "2024年诺贝尔物理学奖获得者是谁？主要贡献是什么？",
        "expected_tools": ["web_search"],
        "min_steps": 2,
        "max_steps": 5,
        "expect_report_sections": ["问题概述", "关键发现"],
    },
    {
        "id": "eval-002",
        "category": "math",
        "input": "如果一个投资者每月定投5000元，年化收益8%，20年后总资产是多少？",
        "expected_tools": ["calculator"],
        "min_steps": 2,
        "max_steps": 5,
        "expect_report_sections": ["分析过程", "结论"],
    },
    {
        "id": "eval-003",
        "category": "analysis",
        "input": "分析Python和Go在Web后端开发中的优劣势对比",
        "expected_tools": ["web_search"],
        "min_steps": 3,
        "max_steps": 7,
        "expect_report_sections": ["问题概述", "关键发现", "结论与建议"],
    },
    {
        "id": "eval-004",
        "category": "calculation",
        "input": "计算复利：本金10万元，年利率3.5%，按季度复利，5年后的本息合计是多少？",
        "expected_tools": ["calculator"],
        "min_steps": 2,
        "max_steps": 4,
        "expect_report_sections": ["分析过程", "结论"],
    },
    {
        "id": "eval-005",
        "category": "data",
        "input": "生成斐波那契数列的前20项，并计算相邻两项的比值趋近于多少",
        "expected_tools": ["code_executor"],
        "min_steps": 2,
        "max_steps": 4,
        "expect_report_sections": ["分析过程", "关键发现"],
    },
]

# 快速模式只跑 3 个用例
QUICK_CASES = EVAL_CASES[:3]


# ═══════════════════════════════════════════════════════
# 指标计算
# ═══════════════════════════════════════════════════════

def evaluate_plan(task_plan: list[dict], expected: dict) -> dict:
    """评估任务规划质量。"""
    metrics = {}

    # 1. 步骤数量合理性
    n_steps = len(task_plan)
    metrics["step_count"] = n_steps
    metrics["step_count_ok"] = (
        expected["min_steps"] <= n_steps <= expected["max_steps"]
    )

    # 2. 工具匹配度
    used_tools = [t.get("tool_name") for t in task_plan if t.get("tool_name")]
    expected_tools = set(expected["expected_tools"])
    metrics["tool_coverage"] = (
        len(set(used_tools) & expected_tools) / len(expected_tools)
        if expected_tools else 1.0
    )

    # 3. 计划结构完整性
    all_have_id = all(t.get("id") for t in task_plan)
    all_have_desc = all(t.get("description") for t in task_plan)
    metrics["plan_structure_ok"] = all_have_id and all_have_desc

    return metrics


def evaluate_execution(results: list[dict]) -> dict:
    """评估执行结果质量。"""
    metrics = {}
    total = len(results)

    if total == 0:
        return {"exec_success_rate": 0.0, "total_executed": 0}

    # 成功率 = 没有 error 的步骤 / 总步骤
    success_count = sum(1 for r in results if not r.get("error"))
    metrics["exec_success_rate"] = success_count / total
    metrics["total_executed"] = total

    # 平均结果长度（粗略衡量信息量）
    avg_len = sum(len(str(r.get("result", ""))) for r in results) / total
    metrics["avg_result_length"] = int(avg_len)

    return metrics


def evaluate_report(report: str, expected: dict) -> dict:
    """评估最终报告质量。"""
    metrics = {}

    # 检查必需章节
    required_sections = expected.get("expect_report_sections", [])
    found_sections = sum(
        1 for s in required_sections if s in report
    )
    metrics["section_coverage"] = (
        found_sections / len(required_sections) if required_sections else 1.0
    )

    # 报告长度
    metrics["report_length"] = len(report)

    return metrics


def evaluate_reflection(feedback: str, decision: str) -> dict:
    """评估反思质量。"""
    return {
        "has_feedback": bool(feedback),
        "decision": decision,
        "feedback_length": len(feedback),
    }


def calculate_overall_score(plan_metrics, exec_metrics, report_metrics) -> float:
    """综合计算总分 (0-100)。"""
    scores = []

    # 规划得分 (30%)
    plan_score = 0.0
    if plan_metrics.get("step_count_ok"):
        plan_score += 0.5
    if plan_metrics.get("tool_coverage", 0) >= 0.5:
        plan_score += 0.3
    if plan_metrics.get("plan_structure_ok"):
        plan_score += 0.2
    scores.append(plan_score * 30)

    # 执行得分 (40%)
    exec_score = plan_metrics.get("exec_success_rate", 0.0) * 40
    scores.append(exec_score)

    # 报告得分 (30%)
    report_score = report_metrics.get("section_coverage", 0.0) * 30
    scores.append(report_score)

    return round(sum(scores), 1)


# ═══════════════════════════════════════════════════════
# 主评测流程
# ═══════════════════════════════════════════════════════

def run_evaluation(quick: bool = False) -> list[dict]:
    """
    运行所有评测用例。

    Args:
        quick: True=快速模式（少量用例）

    Returns:
        评测结果列表
    """
    cases = QUICK_CASES if quick else EVAL_CASES
    results = []

    print(f"\n{'=' * 60}")
    print(f"🧪 Agent 系统评测 — {len(cases)} 个用例")
    print(f"{'=' * 60}\n")

    llm = create_llm()
    workflow = get_workflow()

    for i, case in enumerate(cases, 1):
        case_id = case["id"]
        user_input = case["input"]

        print(f"[{i}/{len(cases)}] {case_id}: {user_input[:60]}...")

        start_time = time.time()

        try:
            initial_state = create_initial_state(user_input, max_iterations=3)
            final_state = workflow.invoke(
                initial_state,
                config={"configurable": {"llm": llm}},
            )
            elapsed = round(time.time() - start_time, 2)

            task_plan = final_state.get("task_plan", [])
            exec_results = final_state.get("execution_results", [])
            final_report = final_state.get("final_report", "")
            reflection_feedback = final_state.get("reflection_feedback", "")
            should_continue = final_state.get("should_continue", "")

            # 计算指标
            plan_metrics = evaluate_plan(task_plan, case)
            exec_metrics = evaluate_execution(exec_results)
            report_metrics = evaluate_report(final_report, case)
            refl_metrics = evaluate_reflection(reflection_feedback, should_continue)
            overall = calculate_overall_score(plan_metrics, exec_metrics, report_metrics)

            result = {
                "case_id": case_id,
                "category": case["category"],
                "input": user_input,
                "elapsed_sec": elapsed,
                "overall_score": overall,
                "plan": plan_metrics,
                "execution": exec_metrics,
                "report": report_metrics,
                "reflection": refl_metrics,
                "error": final_state.get("error", ""),
            }

            status = "✅" if overall >= 60 else "⚠️" if overall >= 40 else "❌"
            print(f"    {status} 得分: {overall}/100 | 耗时: {elapsed}s | "
                  f"步骤: {plan_metrics['step_count']} | "
                  f"成功率: {exec_metrics['exec_success_rate']:.0%}")

        except Exception as e:
            result = {
                "case_id": case_id,
                "category": case["category"],
                "input": user_input,
                "elapsed_sec": round(time.time() - start_time, 2),
                "overall_score": 0.0,
                "error": str(e),
            }
            print(f"    ❌ 异常: {str(e)[:100]}")

        results.append(result)

    return results


def print_summary(results: list[dict]) -> None:
    """打印评测汇总。"""
    n = len(results)
    if n == 0:
        return

    scores = [r.get("overall_score", 0) for r in results]
    avg_score = sum(scores) / n
    success_count = sum(1 for r in results if not r.get("error"))
    avg_elapsed = sum(r.get("elapsed_sec", 0) for r in results) / n
    avg_exec_rate = sum(
        r.get("execution", {}).get("exec_success_rate", 0) for r in results
    ) / n

    print(f"\n{'=' * 60}")
    print(f"📊 评测汇总")
    print(f"{'=' * 60}")
    print(f"  用例数:     {n}")
    print(f"  成功率:     {success_count}/{n}")
    print(f"  平均得分:   {avg_score:.1f}/100")
    print(f"  平均耗时:   {avg_elapsed:.1f}s")
    print(f"  平均执行率: {avg_exec_rate:.1%}")
    print(f"{'=' * 60}\n")

    # 按类别汇总
    by_category = {}
    for r in results:
        cat = r.get("category", "unknown")
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(r.get("overall_score", 0))

    print("  按类别得分:")
    for cat, scores in sorted(by_category.items()):
        avg = sum(scores) / len(scores)
        print(f"    {cat:15s}: {avg:.1f}/100 ({len(scores)} 用例)")
    print()


def main():
    parser = argparse.ArgumentParser(description="Agent 系统评测")
    parser.add_argument("--quick", action="store_true", help="快速模式（少量用例）")
    parser.add_argument("--output", type=str, help="JSON 报告输出路径")
    args = parser.parse_args()

    results = run_evaluation(quick=args.quick)
    print_summary(results)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "timestamp": datetime.now().isoformat(),
                    "mode": "quick" if args.quick else "full",
                    "total": len(results),
                    "average_score": (
                        sum(r.get("overall_score", 0) for r in results) / len(results)
                        if results else 0
                    ),
                    "results": results,
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
        print(f"📄 报告已保存: {output_path}")


if __name__ == "__main__":
    main()
