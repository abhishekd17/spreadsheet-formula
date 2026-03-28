"""Spreadsheet Formula Environment Implementation.

An AI agent is presented with spreadsheet grids and natural-language instructions.
It must write the correct spreadsheet formula for each task.
Tasks span easy (SUM, AVERAGE), medium (SUMIF, IF), and hard (nested IF, INDEX/MATCH, SUMPRODUCT).
"""

from uuid import uuid4

from openenv.core.env_server.interfaces import Environment

try:
    from ..models import SpreadsheetFormulaAction, SpreadsheetFormulaObservation, SpreadsheetFormulaState
except ImportError:
    from models import SpreadsheetFormulaAction, SpreadsheetFormulaObservation, SpreadsheetFormulaState

try:
    from .graders import grade_formula
    from .tasks import TASKS
except ImportError:
    from graders import grade_formula
    from tasks import TASKS


class SpreadsheetFormulaEnvironment(Environment):
    """Environment where an agent writes spreadsheet formulas for given tasks."""

    SUPPORTS_CONCURRENT_SESSIONS: bool = True
    MAX_STEPS_PER_TASK = 3  # agent gets up to 3 attempts per task

    def __init__(self):
        self._state = SpreadsheetFormulaState(episode_id=str(uuid4()), step_count=0)
        self._task_index = 0
        self._steps_in_task = 0
        self._best_scores: dict[str, float] = {}

    def reset(self, task_index: int = 0, **kwargs) -> SpreadsheetFormulaObservation:
        self._task_index = 0
        self._steps_in_task = 0
        self._best_scores = {}
        self._state = SpreadsheetFormulaState(
            episode_id=str(uuid4()),
            step_count=0,
            current_task_index=0,
            tasks_completed=0,
            total_score=0.0,
            steps_in_current_task=0,
        )
        task = TASKS[0]
        return SpreadsheetFormulaObservation(
            done=False,
            reward=0.0,
            grid=task.grid,
            task_description=task.description,
            target_cell=task.target_cell,
            feedback=f"Welcome! You have {len(TASKS)} tasks. Write a formula for each. You get {self.MAX_STEPS_PER_TASK} attempts per task.",
            expected_type=task.expected_type,
            task_id=task.task_id,
            difficulty=task.difficulty,
        )

    def step(self, action: SpreadsheetFormulaAction) -> SpreadsheetFormulaObservation:
        self._state.step_count += 1
        self._steps_in_task += 1

        task = TASKS[self._task_index]
        formula = action.formula
        score = grade_formula(formula, task)

        # Track best score per task
        prev_best = self._best_scores.get(task.task_id, 0.0)
        self._best_scores[task.task_id] = max(prev_best, score)

        # Build feedback
        if score >= 1.0:
            feedback = f"Correct! Score: {score:.2f}/1.00"
        elif score >= 0.5:
            feedback = f"Partially correct. Score: {score:.2f}/1.00. Try refining your formula."
        elif score >= 0.3:
            feedback = f"Formula parsed but result is off. Score: {score:.2f}/1.00."
        else:
            feedback = f"Formula issue. Score: {score:.2f}/1.00. Check syntax and function usage."

        # Move to next task if perfect score or max attempts reached
        advance = score >= 1.0 or self._steps_in_task >= self.MAX_STEPS_PER_TASK
        if advance:
            if score < 1.0:
                feedback += f" Moving on. Best score for this task: {self._best_scores[task.task_id]:.2f}"
            self._task_index += 1
            self._steps_in_task = 0
            self._state.tasks_completed += 1

        done = self._task_index >= len(TASKS)
        self._state.current_task_index = min(self._task_index, len(TASKS) - 1)
        self._state.total_score = sum(self._best_scores.values())
        self._state.steps_in_current_task = self._steps_in_task

        # Reward = incremental improvement
        reward = max(0.0, score - prev_best) if not advance or score >= 1.0 else 0.0
        if done:
            avg = self._state.total_score / len(TASKS)
            feedback += f"\n\nAll tasks complete! Average score: {avg:.2f}/1.00"
            reward = avg  # final reward is the average

        # Next task observation
        if not done:
            next_task = TASKS[self._task_index]
            return SpreadsheetFormulaObservation(
                done=False,
                reward=reward,
                grid=next_task.grid,
                task_description=next_task.description,
                target_cell=next_task.target_cell,
                feedback=feedback,
                expected_type=next_task.expected_type,
                task_id=next_task.task_id,
                difficulty=next_task.difficulty,
            )

        return SpreadsheetFormulaObservation(
            done=True,
            reward=reward,
            grid=task.grid,
            task_description="All tasks completed.",
            target_cell="",
            feedback=feedback,
            expected_type="",
            task_id="done",
            difficulty="",
        )

    @property
    def state(self) -> SpreadsheetFormulaState:
        return self._state
