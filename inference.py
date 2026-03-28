"""Inference script for the Spreadsheet Formula Environment.

Uses an LLM via OpenAI-compatible API to solve spreadsheet formula tasks.
Env vars required: API_BASE_URL, MODEL_NAME, HF_TOKEN
"""

import os
import time

from openai import OpenAI

# ── Config ────────────────────────────────────────────────
API_BASE_URL = os.environ.get("API_BASE_URL", "https://api.openai.com/v1")
MODEL_NAME = os.environ.get("MODEL_NAME", "gpt-4o-mini")
HF_TOKEN = os.environ.get("HF_TOKEN", "")
ENV_URL = os.environ.get("ENV_URL", "http://localhost:8000")

client = OpenAI(base_url=API_BASE_URL, api_key=HF_TOKEN or "dummy")


def format_grid(grid: list[list[str]]) -> str:
    if not grid:
        return "(empty grid)"
    col_letters = [chr(65 + i) for i in range(len(grid[0]))]
    header = "   | " + " | ".join(f"{c:>12}" for c in col_letters)
    sep = "-" * len(header)
    rows = [header, sep]
    for i, row in enumerate(grid):
        cells = " | ".join(f"{str(v):>12}" for v in row)
        rows.append(f"{i+1:>2} | {cells}")
    return "\n".join(rows)


SYSTEM_PROMPT = """You are a spreadsheet formula expert. You will be given:
1. A data grid (with column letters A, B, C... and row numbers 1, 2, 3...)
2. A natural language instruction describing what formula to write
3. The target cell where the formula should go
4. The expected result type (number, text, or boolean)

Respond with ONLY the formula, starting with =. No explanation, no markdown, no extra text.

Examples:
- =SUM(B2:B5)
- =IF(B2>500,"Bonus","No Bonus")
- =VLOOKUP(D2,A2:B5,2,FALSE)
- =SUMPRODUCT((B2:B6="Electronics")*(C2:C6)*(D2:D6))
- =COUNTIFS(B2:B7,"Sales",C2:C7,">3")

Important rules:
- Always use = prefix
- Use standard spreadsheet function names
- Cell references use column letter + row number (e.g., A1, B2)
- For COUNTIFS/SUMIFS criteria with operators, use quotes: ">3"
- String criteria should be in quotes: "East", "Shipped"
"""


def get_formula(grid, task_description, target_cell, expected_type, feedback="", attempt=1) -> str:
    user_msg = f"""Grid:
{format_grid(grid)}

Instruction: {task_description}
Target cell: {target_cell}
Expected result type: {expected_type}"""

    if feedback and attempt > 1:
        user_msg += f"\n\nPrevious attempt feedback: {feedback}\nPlease try a different/corrected formula."

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.0,
        max_tokens=200,
    )
    formula = response.choices[0].message.content.strip()
    formula = formula.replace("```", "").strip()
    if "\n" in formula:
        formula = formula.split("\n")[0].strip()
    if not formula.startswith("="):
        formula = "=" + formula
    return formula


def run():
    # Import here so the module can be loaded without the env running
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from models import SpreadsheetFormulaAction
    from client import SpreadsheetFormulaEnv

    print("=" * 60)
    print("Spreadsheet Formula Environment — Inference")
    print("=" * 60)
    print(f"Model: {MODEL_NAME}")
    print(f"API: {API_BASE_URL}")
    print(f"Env: {ENV_URL}")
    print()

    with SpreadsheetFormulaEnv(base_url=ENV_URL).sync() as env:
        result = env.reset()
        obs = result.observation if hasattr(result, 'observation') else result
        done = obs.done if hasattr(obs, 'done') else False

        task_num = 0
        total_reward = 0.0
        start = time.time()

        while not done:
            task_num += 1
            grid = obs.grid
            desc = obs.task_description
            target = obs.target_cell
            exp_type = obs.expected_type
            task_id = obs.task_id
            difficulty = obs.difficulty

            print(f"\n--- Task {task_num}: {task_id} [{difficulty}] ---")
            print(f"  {desc}")

            feedback = ""
            for attempt in range(1, 4):
                formula = get_formula(grid, desc, target, exp_type, feedback, attempt)
                print(f"  Attempt {attempt}: {formula}")

                step_result = env.step(SpreadsheetFormulaAction(formula=formula))
                obs = step_result.observation
                done = step_result.done
                reward = step_result.reward or 0.0
                feedback = obs.feedback
                total_reward += reward

                print(f"  Feedback: {feedback}")
                print(f"  Reward: {reward:.2f}")

                if done or "Correct" in feedback or "Moving on" in feedback:
                    break

            if done:
                break

        elapsed = time.time() - start
        print(f"\n{'=' * 60}")
        print(f"Done! Total reward: {total_reward:.2f}")
        print(f"Time: {elapsed:.1f}s")
        print(f"{'=' * 60}")


if __name__ == "__main__":
    run()
