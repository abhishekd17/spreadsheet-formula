"""FastAPI application for the Spreadsheet Formula Environment."""

try:
    from openenv.core.env_server.http_server import create_app
except Exception as e:
    raise ImportError("openenv is required. Install with: uv sync") from e

try:
    from ..models import SpreadsheetFormulaAction, SpreadsheetFormulaObservation
    from .spreadsheet_formula_env_environment import SpreadsheetFormulaEnvironment
except (ImportError, ModuleNotFoundError):
    from models import SpreadsheetFormulaAction, SpreadsheetFormulaObservation
    from server.spreadsheet_formula_env_environment import SpreadsheetFormulaEnvironment

app = create_app(
    SpreadsheetFormulaEnvironment,
    SpreadsheetFormulaAction,
    SpreadsheetFormulaObservation,
    env_name="spreadsheet_formula_env",
    max_concurrent_envs=10,
)


def main(host: str = "0.0.0.0", port: int = 8000):
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    main(port=args.port)
