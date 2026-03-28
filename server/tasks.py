"""Task definitions for the Spreadsheet Formula Environment.

Each task has a grid, a natural-language instruction, a target cell,
an expected answer, and metadata for grading.
"""

from dataclasses import dataclass, field
from typing import Any, List


@dataclass
class Task:
    task_id: str
    difficulty: str  # easy, medium, hard
    description: str
    grid: List[List[str]]
    target_cell: str
    expected_value: Any  # the numeric/string result the correct formula should produce
    expected_type: str  # number, text, boolean
    acceptable_formulas: List[str] = field(default_factory=list)  # regex patterns for partial credit


TASKS: List[Task] = [
    # ── EASY ──────────────────────────────────────────────
    Task(
        task_id="easy_sum",
        difficulty="easy",
        description="Calculate the total sales amount. Put the formula in C6.",
        grid=[
            ["Product", "Qty", "Sales"],
            ["Widget A", "10", "200"],
            ["Widget B", "25", "500"],
            ["Widget C", "15", "300"],
            ["Widget D", "30", "600"],
            ["Total", "", ""],
        ],
        target_cell="C6",
        expected_value=1600.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*SUM\s*\("],
    ),
    Task(
        task_id="easy_average",
        difficulty="easy",
        description="Calculate the average quantity sold across all products. Put the formula in B6.",
        grid=[
            ["Product", "Qty", "Sales"],
            ["Widget A", "10", "200"],
            ["Widget B", "25", "500"],
            ["Widget C", "15", "300"],
            ["Widget D", "30", "600"],
            ["Average", "", ""],
        ],
        target_cell="B6",
        expected_value=20.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*AVERAGE\s*\("],
    ),
    Task(
        task_id="easy_count",
        difficulty="easy",
        description="Count how many products have sales data. Put the formula in A7.",
        grid=[
            ["Product", "Qty", "Sales"],
            ["Widget A", "10", "200"],
            ["Widget B", "25", "500"],
            ["Widget C", "15", "300"],
            ["Widget D", "30", "600"],
            ["Widget E", "", ""],
            ["Count", "", ""],
        ],
        target_cell="A7",
        expected_value=4.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*COUNT\s*\("],
    ),
    Task(
        task_id="easy_max",
        difficulty="easy",
        description="Find the maximum sales value. Put the formula in C6.",
        grid=[
            ["Product", "Qty", "Sales"],
            ["Alpha", "5", "150"],
            ["Beta", "12", "480"],
            ["Gamma", "8", "320"],
            ["Delta", "3", "90"],
            ["Max Sales", "", ""],
        ],
        target_cell="C6",
        expected_value=480.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*MAX\s*\("],
    ),
    # ── MEDIUM ────────────────────────────────────────────
    Task(
        task_id="med_sumif",
        difficulty="medium",
        description='Calculate the total sales for the "East" region only. Put the formula in D8.',
        grid=[
            ["Region", "Product", "Qty", "Sales"],
            ["East", "Widget A", "10", "200"],
            ["West", "Widget B", "25", "500"],
            ["East", "Widget C", "15", "300"],
            ["West", "Widget D", "30", "600"],
            ["East", "Widget E", "20", "400"],
            ["West", "Widget F", "5", "100"],
            ["East Total", "", "", ""],
        ],
        target_cell="D8",
        expected_value=900.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*SUMIF\s*\("],
    ),
    Task(
        task_id="med_if",
        difficulty="medium",
        description='For each employee, put "Bonus" if their sales exceed 500, otherwise "No Bonus". Write the formula for employee in row 2 (cell C2).',
        grid=[
            ["Employee", "Sales", "Status"],
            ["Alice", "750", ""],
            ["Bob", "320", ""],
            ["Carol", "510", ""],
            ["Dave", "480", ""],
        ],
        target_cell="C2",
        expected_value="Bonus",
        expected_type="text",
        acceptable_formulas=[r"(?i)=?\s*IF\s*\("],
    ),
    Task(
        task_id="med_countif",
        difficulty="medium",
        description='Count how many orders have a status of "Shipped". Put the formula in B7.',
        grid=[
            ["Order", "Status"],
            ["1001", "Shipped"],
            ["1002", "Pending"],
            ["1003", "Shipped"],
            ["1004", "Cancelled"],
            ["1005", "Shipped"],
            ["Shipped Count", ""],
        ],
        target_cell="B7",
        expected_value=3.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*COUNTIF\s*\("],
    ),
    Task(
        task_id="med_weighted_avg",
        difficulty="medium",
        description="Calculate the weighted average price (Price * Qty / Total Qty). Put the formula in D6.",
        grid=[
            ["Item", "Price", "Qty", "Weighted Avg"],
            ["A", "10", "100", ""],
            ["B", "20", "200", ""],
            ["C", "30", "50", ""],
            ["D", "15", "150", ""],
            ["Result", "", "", ""],
        ],
        target_cell="D6",
        expected_value=17.5,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*SUMPRODUCT\s*\(", r"(?i)SUM\s*\("],
    ),
    # ── HARD ──────────────────────────────────────────────
    Task(
        task_id="hard_nested_if",
        difficulty="hard",
        description='Assign a grade for the student in row 2: "A" if score>=90, "B" if score>=80, "C" if score>=70, "D" if score>=60, else "F". Put the formula in C2.',
        grid=[
            ["Student", "Score", "Grade"],
            ["Alice", "85", ""],
            ["Bob", "92", ""],
            ["Carol", "67", ""],
            ["Dave", "45", ""],
        ],
        target_cell="C2",
        expected_value="B",
        expected_type="text",
        acceptable_formulas=[r"(?i)=?\s*IF\s*\("],
    ),
    Task(
        task_id="hard_index_match",
        difficulty="hard",
        description='Look up the price of "Banana" from the product table. Put the formula in E2.',
        grid=[
            ["Product", "Price", "", "Lookup", "Result"],
            ["Apple", "1.20", "", "Banana", ""],
            ["Banana", "0.50", "", "", ""],
            ["Cherry", "2.00", "", "", ""],
            ["Date", "3.50", "", "", ""],
        ],
        target_cell="E2",
        expected_value=0.50,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*(INDEX|VLOOKUP|XLOOKUP)\s*\("],
    ),
    Task(
        task_id="hard_compound",
        difficulty="hard",
        description='Calculate the total revenue (Price * Qty) only for items where Category is "Electronics". Put the formula in D7.',
        grid=[
            ["Item", "Category", "Price", "Qty"],
            ["Laptop", "Electronics", "999", "5"],
            ["Desk", "Furniture", "250", "10"],
            ["Phone", "Electronics", "699", "8"],
            ["Chair", "Furniture", "150", "20"],
            ["Tablet", "Electronics", "399", "12"],
            ["Elec Revenue", "", "", ""],
        ],
        target_cell="D7",
        expected_value=15375.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*SUMPRODUCT\s*\(", r"(?i)=?\s*SUMIFS?\s*\("],
    ),
    Task(
        task_id="hard_multi_condition",
        difficulty="hard",
        description='Count employees in the "Sales" department who have tenure > 3 years. Put the formula in C8.',
        grid=[
            ["Employee", "Department", "Tenure"],
            ["Alice", "Sales", "5"],
            ["Bob", "Engineering", "2"],
            ["Carol", "Sales", "1"],
            ["Dave", "Sales", "4"],
            ["Eve", "Marketing", "6"],
            ["Frank", "Sales", "7"],
            ["Sales >3yr", "", ""],
        ],
        target_cell="C8",
        expected_value=3.0,
        expected_type="number",
        acceptable_formulas=[r"(?i)=?\s*COUNTIFS\s*\(", r"(?i)=?\s*SUMPRODUCT\s*\("],
    ),
]


def get_tasks_by_difficulty(difficulty: str) -> List[Task]:
    return [t for t in TASKS if t.difficulty == difficulty]


def get_task_by_id(task_id: str) -> Task | None:
    for t in TASKS:
        if t.task_id == task_id:
            return t
    return None
