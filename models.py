"""Data models for the Spreadsheet Formula Environment."""

from typing import Dict, List, Optional

from openenv.core.env_server.types import Action, Observation, State
from pydantic import Field


class SpreadsheetFormulaAction(Action):
    """Agent submits a spreadsheet formula string."""
    formula: str = Field(..., description="Spreadsheet formula, e.g. =SUM(B2:B4)")


class SpreadsheetFormulaObservation(Observation):
    """What the agent sees after each step."""
    grid: List[List[str]] = Field(default_factory=list, description="2D grid of cell values (row-major, row 0 = header)")
    task_description: str = Field(default="", description="Natural language instruction")
    target_cell: str = Field(default="", description="Cell where the formula should be placed, e.g. C5")
    feedback: str = Field(default="", description="Feedback on the last submitted formula")
    expected_type: str = Field(default="", description="Expected result type hint (number, text, boolean)")
    task_id: str = Field(default="", description="Current task identifier")
    difficulty: str = Field(default="", description="easy / medium / hard")


class SpreadsheetFormulaState(State):
    """Internal environment state."""
    current_task_index: int = 0
    tasks_completed: int = 0
    total_score: float = 0.0
    max_steps_per_task: int = 3
    steps_in_current_task: int = 0
