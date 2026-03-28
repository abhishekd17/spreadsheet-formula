"""Graders for the Spreadsheet Formula Environment.

Each grader runs a set of tasks at a given difficulty and returns a score 0.0–1.0.
Partial credit is awarded based on formula quality.
"""

import math
import re
from typing import Any, List

from .evaluator import evaluate_formula, to_number
from .tasks import Task, get_tasks_by_difficulty


def grade_formula(formula: str, task: Task) -> float:
    """Grade a single formula submission against a task. Returns 0.0–1.0."""
    if not formula or not formula.strip():
        return 0.0

    score = 0.0

    # 0.1 — formula is non-empty and starts with =
    clean = formula.strip()
    if clean.startswith("="):
        score = 0.1

    # 0.2 — formula parses (doesn't crash the evaluator)
    try:
        result = evaluate_formula(clean, task.grid)
    except Exception:
        # Check if at least the right function family is used
        for pattern in task.acceptable_formulas:
            if re.search(pattern, clean):
                return max(score, 0.15)
        return score

    # 0.3 — formula parsed and produced a result
    score = 0.3

    # 0.1 bonus — uses an acceptable function pattern
    for pattern in task.acceptable_formulas:
        if re.search(pattern, clean):
            score += 0.1
            break

    # Now compare result to expected
    expected = task.expected_value

    if task.expected_type == "number":
        result_num = to_number(str(result)) if not isinstance(result, (int, float)) else float(result)
        expected_num = float(expected)

        if result_num is None:
            return score  # produced non-numeric for a numeric task

        # 0.2 — correct sign and order of magnitude
        if result_num != 0 and expected_num != 0:
            if (result_num > 0) == (expected_num > 0):
                ratio = result_num / expected_num
                if 0.1 <= ratio <= 10:
                    score += 0.1
                if 0.5 <= ratio <= 2.0:
                    score += 0.1

        # 0.2 — close to expected (within 5%)
        if expected_num != 0:
            pct_error = abs(result_num - expected_num) / abs(expected_num)
            if pct_error <= 0.05:
                score += 0.2

        # Final 0.1 — exact match (within floating point tolerance)
        if math.isclose(result_num, expected_num, rel_tol=1e-9, abs_tol=1e-9):
            score = 1.0

    elif task.expected_type == "text":
        result_str = str(result).strip().lower()
        expected_str = str(expected).strip().lower()

        if result_str == expected_str:
            score = 1.0
        elif expected_str in result_str or result_str in expected_str:
            score = max(score, 0.6)

    elif task.expected_type == "boolean":
        if isinstance(result, bool):
            if result == expected:
                score = 1.0
            else:
                score = max(score, 0.4)

    return min(score, 1.0)


def grade_difficulty(difficulty: str, submissions: dict[str, str]) -> float:
    """Grade all tasks of a given difficulty. Returns average score 0.0–1.0.

    Args:
        difficulty: "easy", "medium", or "hard"
        submissions: dict mapping task_id -> formula string
    """
    tasks = get_tasks_by_difficulty(difficulty)
    if not tasks:
        return 0.0
    total = 0.0
    for task in tasks:
        formula = submissions.get(task.task_id, "")
        total += grade_formula(formula, task)
    return total / len(tasks)
