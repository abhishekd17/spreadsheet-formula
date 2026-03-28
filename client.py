"""Spreadsheet Formula Environment Client."""

from typing import Dict

from openenv.core import EnvClient
from openenv.core.client_types import StepResult

from .models import SpreadsheetFormulaAction, SpreadsheetFormulaObservation, SpreadsheetFormulaState


class SpreadsheetFormulaEnv(
    EnvClient[SpreadsheetFormulaAction, SpreadsheetFormulaObservation, SpreadsheetFormulaState]
):
    """Client for the Spreadsheet Formula Environment."""

    def _step_payload(self, action: SpreadsheetFormulaAction) -> Dict:
        return {"formula": action.formula}

    def _parse_result(self, payload: Dict) -> StepResult[SpreadsheetFormulaObservation]:
        obs_data = payload.get("observation", {})
        observation = SpreadsheetFormulaObservation(
            done=payload.get("done", False),
            reward=payload.get("reward"),
            grid=obs_data.get("grid", []),
            task_description=obs_data.get("task_description", ""),
            target_cell=obs_data.get("target_cell", ""),
            feedback=obs_data.get("feedback", ""),
            expected_type=obs_data.get("expected_type", ""),
            task_id=obs_data.get("task_id", ""),
            difficulty=obs_data.get("difficulty", ""),
        )
        return StepResult(
            observation=observation,
            reward=payload.get("reward"),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: Dict) -> SpreadsheetFormulaState:
        return SpreadsheetFormulaState(
            episode_id=payload.get("episode_id"),
            step_count=payload.get("step_count", 0),
            current_task_index=payload.get("current_task_index", 0),
            tasks_completed=payload.get("tasks_completed", 0),
            total_score=payload.get("total_score", 0.0),
            steps_in_current_task=payload.get("steps_in_current_task", 0),
        )
