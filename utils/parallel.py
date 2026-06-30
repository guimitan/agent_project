"""
并行工具执行模块

对 ExecutorAgent 的增强 —— 当多个子任务之间没有依赖关系时，
使用线程池并行执行，显著缩短总耗时。

使用方式:
    from utils.parallel import execute_parallel

    # 批量执行独立子任务
    results = execute_parallel(subtasks, llm)
"""

import concurrent.futures
from typing import Any
from utils.logger import logger


def execute_parallel(
    tasks: list[dict],
    executor_fn,
    max_workers: int = 4,
) -> list[dict]:
    """
    并行执行一组独立的子任务。

    Args:
        tasks: 子任务列表，每个包含 task_plan item 的字段
        executor_fn: 单个任务的执行函数，签名为 fn(task, index) -> dict
        max_workers: 最大并行线程数

    Returns:
        按原始顺序排列的执行结果列表
    """
    if not tasks:
        return []

    if len(tasks) == 1:
        # 单任务直接串行执行，避免线程开销
        return [executor_fn(tasks[0], 0)]

    logger.info(
        "[Parallel] 并行执行 %d 个子任务 (max_workers=%d)",
        len(tasks), max_workers,
    )

    results: list[Any] = [None] * len(tasks)

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=min(max_workers, len(tasks))
    ) as pool:
        future_to_index = {
            pool.submit(executor_fn, task, i): i
            for i, task in enumerate(tasks)
        }

        for future in concurrent.futures.as_completed(future_to_index):
            idx = future_to_index[future]
            try:
                results[idx] = future.result(timeout=120)
            except concurrent.futures.TimeoutError:
                logger.error("[Parallel] 任务 %d 超时", idx + 1)
                results[idx] = {
                    "step": idx + 1,
                    "description": tasks[idx].get("description", ""),
                    "tool_used": tasks[idx].get("tool_name"),
                    "result": "",
                    "error": "任务执行超时",
                }
            except Exception as e:
                logger.error("[Parallel] 任务 %d 异常: %s", idx + 1, str(e))
                results[idx] = {
                    "step": idx + 1,
                    "description": tasks[idx].get("description", ""),
                    "tool_used": tasks[idx].get("tool_name"),
                    "result": "",
                    "error": str(e),
                }

    logger.info("[Parallel] 所有并行任务完成")
    return results


def identify_parallel_groups(task_plan: list[dict]) -> list[list[int]]:
    """
    识别可以并行执行的子任务组。

    规则:
    - 相邻的、都使用工具的、描述中无"基于上一步"等依赖词的任务视为可并行
    - 不需要工具的任务必须在所有工具任务完成后执行

    Args:
        task_plan: 任务计划列表

    Returns:
        并行组的索引列表，例如 [[0], [1, 2], [3]] 表示第2、3个任务可并行
    """
    if len(task_plan) <= 1:
        return [[i] for i in range(len(task_plan))]

    # 依赖词列表
    dependency_keywords = [
        "基于上一步", "根据之前", "利用上述", "基于前面",
        "综合以上", "汇总", "整合", "总结",
        "based on previous", "using the above",
    ]

    groups: list[list[int]] = []
    current_group: list[int] = []

    for i, task in enumerate(task_plan):
        desc = task.get("description", "").lower()
        has_tool = bool(task.get("tool_name"))
        has_dependency = any(kw in desc for kw in dependency_keywords)

        if not has_tool or has_dependency:
            # 有依赖或不需要工具 → 结束当前组，单独成组
            if current_group:
                groups.append(current_group)
                current_group = []
            groups.append([i])
        else:
            # 独立工具任务 → 加入当前并行组
            current_group.append(i)

    if current_group:
        groups.append(current_group)

    return groups
