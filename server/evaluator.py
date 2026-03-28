"""Safe spreadsheet formula evaluator.

Parses and evaluates a subset of spreadsheet formulas against a grid
without using eval() or any unsafe execution.
"""

import math
import re
from typing import Any, List, Optional, Tuple, Union


def col_to_index(col: str) -> int:
    result = 0
    for ch in col.upper():
        result = result * 26 + (ord(ch) - ord("A") + 1)
    return result - 1


def parse_cell_ref(ref: str) -> Tuple[int, int]:
    m = re.match(r"([A-Za-z]+)(\d+)", ref.strip().replace("$", ""))
    if not m:
        raise ValueError(f"Invalid cell ref: {ref}")
    return int(m.group(2)) - 1, col_to_index(m.group(1))


def get_cell(grid: List[List[str]], ref: str) -> str:
    r, c = parse_cell_ref(ref)
    if 0 <= r < len(grid) and 0 <= c < len(grid[r]):
        return grid[r][c]
    return ""


def to_number(val: str) -> Optional[float]:
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def resolve_range(grid: List[List[str]], range_str: str) -> List[str]:
    parts = range_str.split(":")
    if len(parts) == 1:
        return [get_cell(grid, parts[0])]
    start_r, start_c = parse_cell_ref(parts[0])
    end_r, end_c = parse_cell_ref(parts[1])
    values = []
    for r in range(min(start_r, end_r), max(start_r, end_r) + 1):
        for c in range(min(start_c, end_c), max(start_c, end_c) + 1):
            if 0 <= r < len(grid) and 0 <= c < len(grid[r]):
                values.append(grid[r][c])
    return values


def _find_matching_paren(s: str, start: int) -> int:
    """Find the closing paren matching the opening paren at position start."""
    depth = 0
    in_quote = False
    quote_char = ""
    for i in range(start, len(s)):
        ch = s[i]
        if in_quote:
            if ch == quote_char:
                in_quote = False
            continue
        if ch in ('"', "'"):
            in_quote = True
            quote_char = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _tokenize_args(args_str: str) -> List[str]:
    args = []
    depth = 0
    current = ""
    in_quote = False
    quote_char = ""
    for ch in args_str:
        if in_quote:
            current += ch
            if ch == quote_char:
                in_quote = False
            continue
        if ch in ('"', "'"):
            in_quote = True
            quote_char = ch
            current += ch
        elif ch == "(":
            depth += 1
            current += ch
        elif ch == ")":
            depth -= 1
            current += ch
        elif ch == "," and depth == 0:
            args.append(current.strip())
            current = ""
        else:
            current += ch
    if current.strip():
        args.append(current.strip())
    return args


def evaluate_formula(formula: str, grid: List[List[str]]) -> Any:
    formula = formula.strip()
    if formula.startswith("="):
        formula = formula[1:]
    return _eval_expr(formula.strip(), grid)


def _eval_expr(expr: str, grid: List[List[str]]) -> Any:
    expr = expr.strip()

    # Parenthesized expression (not a function call)
    if expr.startswith("(") and _find_matching_paren(expr, 0) == len(expr) - 1:
        inner = expr[1:-1]
        return _eval_expr(inner, grid)

    # String literal
    if (expr.startswith('"') and expr.endswith('"')) or (expr.startswith("'") and expr.endswith("'")):
        return expr[1:-1]

    # Numeric literal
    num = to_number(expr)
    if num is not None:
        return num

    # Function call: NAME(...)
    func_match = re.match(r"^([A-Za-z_]+)\s*\(", expr)
    if func_match:
        func_name = func_match.group(1).upper()
        paren_start = func_match.end() - 1
        paren_end = _find_matching_paren(expr, paren_start)
        if paren_end == -1:
            raise ValueError(f"Unmatched paren in: {expr}")
        inner = expr[paren_start + 1:paren_end]
        result = _eval_function(func_name, inner, grid)
        # Check if there's more after the function (e.g., FUNC(...)/FUNC(...))
        rest = expr[paren_end + 1:].strip()
        if rest:
            return _eval_binary_rest(result, rest, grid)
        return result

    # Try to parse as arithmetic/comparison expression using tokenizer
    tokens = _tokenize_expression(expr, grid)
    if tokens is not None and len(tokens) >= 3:
        return _eval_tokens(tokens, grid)

    # Comparison operators (fallback)
    for op in [">=", "<=", "<>", "!=", ">", "<", "="]:
        parts = _split_on_operator(expr, op)
        if parts:
            left = _eval_expr(parts[0], grid)
            right = _eval_expr(parts[1], grid)
            return _compare(left, right, op, grid)

    # Cell reference or range
    if re.match(r"^[A-Za-z]+\d+$", expr.replace("$", "")):
        val = get_cell(grid, expr)
        n = to_number(val)
        return n if n is not None else val

    # Range reference (e.g., B2:B6) — return as list
    range_match = re.match(r"^[A-Za-z]+\d+:[A-Za-z]+\d+$", expr.replace("$", ""))
    if range_match:
        return resolve_range(grid, expr)

    # String concatenation with &
    if "&" in expr:
        parts = _split_on_operator(expr, "&")
        if parts:
            left = _eval_expr(parts[0], grid)
            right = _eval_expr(parts[1], grid)
            return str(left) + str(right)

    return expr


def _eval_binary_rest(left_val: Any, rest: str, grid: List[List[str]]) -> Any:
    """Handle binary operations after a function call, e.g., the '/SUM(C2:C5)' part."""
    rest = rest.strip()
    if not rest:
        return left_val
    op = rest[0]
    if op in "+-*/":
        right_expr = rest[1:].strip()
        right_val = _eval_expr(right_expr, grid)
        return _arithmetic_op(left_val, right_val, op, grid)
    return left_val


def _arithmetic_op(left: Any, right: Any, op: str, grid) -> Any:
    """Perform arithmetic on values that might be arrays (for SUMPRODUCT-style)."""
    # Handle array * array
    if isinstance(left, list) and isinstance(right, list):
        length = min(len(left), len(right))
        result = []
        for i in range(length):
            l_n = _to_num(left[i])
            r_n = _to_num(right[i])
            if l_n is not None and r_n is not None:
                result.append(_scalar_op(l_n, r_n, op))
            else:
                result.append(0.0)
        return result

    # Handle array op scalar or scalar op array
    if isinstance(left, list):
        return [_scalar_op(_to_num(v) or 0, _to_num(right) or 0, op) for v in left]
    if isinstance(right, list):
        return [_scalar_op(_to_num(left) or 0, _to_num(v) or 0, op) for v in right]

    l_n = _to_num(left)
    r_n = _to_num(right)
    if l_n is not None and r_n is not None:
        return _scalar_op(l_n, r_n, op)
    return 0


def _scalar_op(a: float, b: float, op: str) -> float:
    if op == "+": return a + b
    if op == "-": return a - b
    if op == "*": return a * b
    if op == "/": return a / b if b != 0 else 0
    return 0


def _to_num(val: Any) -> Optional[float]:
    if isinstance(val, bool):
        return 1.0 if val else 0.0
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        return to_number(val)
    return None


def _compare(left: Any, right: Any, op: str, grid) -> Any:
    """Compare values. If left is a range (list), return boolean array."""
    ops = {
        ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b,
        ">": lambda a, b: a > b, "<": lambda a, b: a < b,
        "=": lambda a, b: a == b, "==": lambda a, b: a == b,
        "<>": lambda a, b: a != b, "!=": lambda a, b: a != b,
    }
    fn = ops.get(op, lambda a, b: a == b)

    if isinstance(left, list):
        # Array comparison — returns list of booleans (as 1.0/0.0)
        results = []
        for v in left:
            l_n = _to_num(v)
            r_n = _to_num(right)
            if l_n is not None and r_n is not None:
                results.append(1.0 if fn(l_n, r_n) else 0.0)
            else:
                results.append(1.0 if fn(str(v).strip().lower(), str(right).strip().lower()) else 0.0)
        return results

    l_n = _to_num(left)
    r_n = _to_num(right)
    if l_n is not None and r_n is not None:
        return fn(l_n, r_n)
    return fn(str(left).strip().lower(), str(right).strip().lower())


def _tokenize_expression(expr: str, grid) -> Optional[list]:
    """Tokenize an expression into operands and operators, respecting parens and function calls."""
    tokens = []
    i = 0
    expr = expr.strip()

    while i < len(expr):
        ch = expr[i]

        # Skip whitespace
        if ch == " ":
            i += 1
            continue

        # Operator
        if ch in "+-*/" and tokens and not isinstance(tokens[-1], str) or (
            ch in "*/" and tokens
        ):
            if ch in "+-" and (not tokens or isinstance(tokens[-1], str)):
                # Unary or start — part of a number/expression
                pass
            else:
                tokens.append(ch)
                i += 1
                continue

        # Collect an operand
        operand, new_i = _collect_operand(expr, i)
        if operand is None:
            return None
        tokens.append(("expr", operand))
        i = new_i

    return tokens if len(tokens) >= 3 else None


def _collect_operand(expr: str, start: int) -> Tuple[Optional[str], int]:
    """Collect a single operand starting at position start."""
    i = start
    if i >= len(expr):
        return None, i

    # Function call or parenthesized expression
    if expr[i] == "(":
        end = _find_matching_paren(expr, i)
        if end == -1:
            return None, i
        return expr[i:end + 1], end + 1

    # Function call: letters followed by (
    if expr[i].isalpha():
        j = i
        while j < len(expr) and (expr[j].isalpha() or expr[j] == "_"):
            j += 1
        if j < len(expr) and expr[j] == "(":
            end = _find_matching_paren(expr, j)
            if end == -1:
                return None, i
            return expr[i:end + 1], end + 1
        # Cell reference or range
        while j < len(expr) and (expr[j].isalnum() or expr[j] in "$:"):
            j += 1
        return expr[i:j], j

    # Number
    if expr[i].isdigit() or expr[i] == ".":
        j = i
        while j < len(expr) and (expr[j].isdigit() or expr[j] == "."):
            j += 1
        return expr[i:j], j

    # String literal
    if expr[i] in ('"', "'"):
        quote = expr[i]
        j = i + 1
        while j < len(expr) and expr[j] != quote:
            j += 1
        return expr[i:j + 1], j + 1

    return None, i


def _eval_tokens(tokens: list, grid) -> Any:
    """Evaluate tokenized expression with proper operator precedence."""
    # Evaluate all operands
    values = []
    ops = []
    for t in tokens:
        if isinstance(t, str) and t in "+-*/":
            ops.append(t)
        elif isinstance(t, tuple) and t[0] == "expr":
            values.append(_eval_expr(t[1], grid))
        else:
            return None

    if len(values) != len(ops) + 1:
        return None

    # Handle * and / first
    i = 0
    while i < len(ops):
        if ops[i] in "*/":
            values[i] = _arithmetic_op(values[i], values[i + 1], ops[i], grid)
            values.pop(i + 1)
            ops.pop(i)
        else:
            i += 1

    # Handle + and -
    result = values[0]
    for i, op in enumerate(ops):
        result = _arithmetic_op(result, values[i + 1], op, grid)

    return result


def _split_on_operator(expr: str, op: str):
    depth = 0
    in_quote = False
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch in ('"', "'"):
            in_quote = not in_quote
        elif not in_quote:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif depth == 0 and expr[i:i + len(op)] == op:
                # Avoid matching >= when looking for >
                if op in (">", "<") and i + 1 < len(expr) and expr[i + 1] in ("=", ">"):
                    i += 1
                    continue
                left = expr[:i].strip()
                right = expr[i + len(op):].strip()
                if left and right:
                    return (left, right)
        i += 1
    return None


def _eval_function(name: str, args_str: str, grid: List[List[str]]) -> Any:
    args = _tokenize_args(args_str)

    def _collect_numbers(args_list: List[str]) -> List[float]:
        nums = []
        for a in args_list:
            if ":" in a and not a.startswith('"'):
                for v in resolve_range(grid, a):
                    n = to_number(v)
                    if n is not None:
                        nums.append(n)
            else:
                val = _eval_expr(a, grid)
                n = _to_num(val)
                if n is not None:
                    nums.append(n)
        return nums

    def _collect_values(args_list: List[str]) -> List[str]:
        vals = []
        for a in args_list:
            if ":" in a and not a.startswith('"'):
                vals.extend(resolve_range(grid, a))
            else:
                vals.append(str(_eval_expr(a, grid)))
        return vals

    if name == "SUM":
        nums = _collect_numbers(args)
        return sum(nums)

    if name == "AVERAGE":
        nums = _collect_numbers(args)
        return sum(nums) / len(nums) if nums else 0

    if name == "COUNT":
        vals = _collect_values(args)
        return float(sum(1 for v in vals if to_number(v) is not None))

    if name == "COUNTA":
        vals = _collect_values(args)
        return float(sum(1 for v in vals if v.strip()))

    if name == "MAX":
        nums = _collect_numbers(args)
        return max(nums) if nums else 0

    if name == "MIN":
        nums = _collect_numbers(args)
        return min(nums) if nums else 0

    if name == "IF":
        if len(args) < 2:
            raise ValueError("IF needs at least 2 args")
        cond = _eval_expr(args[0], grid)
        truth = bool(_to_num(cond)) if isinstance(cond, (int, float, bool)) else bool(cond)
        if truth:
            return _eval_expr(args[1], grid)
        return _eval_expr(args[2], grid) if len(args) > 2 else False

    if name == "SUMIF":
        range_vals = resolve_range(grid, args[0])
        criteria = _eval_expr(args[1], grid)
        sum_range_vals = resolve_range(grid, args[2]) if len(args) > 2 else range_vals
        total = 0.0
        for i, v in enumerate(range_vals):
            if _matches_criteria(v, criteria):
                if i < len(sum_range_vals):
                    n = to_number(sum_range_vals[i])
                    if n is not None:
                        total += n
        return total

    if name == "COUNTIF":
        range_vals = resolve_range(grid, args[0])
        criteria = _eval_expr(args[1], grid)
        return float(sum(1 for v in range_vals if _matches_criteria(v, criteria)))

    if name == "COUNTIFS":
        if len(args) < 2 or len(args) % 2 != 0:
            raise ValueError("COUNTIFS needs pairs of range,criteria")
        pairs = []
        for i in range(0, len(args), 2):
            pairs.append((resolve_range(grid, args[i]), _eval_expr(args[i + 1], grid)))
        length = len(pairs[0][0])
        count = 0
        for row_i in range(length):
            if all(_matches_criteria(rng[row_i], crit) for rng, crit in pairs if row_i < len(rng)):
                count += 1
        return float(count)

    if name == "SUMIFS":
        if len(args) < 3:
            raise ValueError("SUMIFS needs at least 3 args")
        sum_vals = resolve_range(grid, args[0])
        pairs = []
        for i in range(1, len(args), 2):
            pairs.append((resolve_range(grid, args[i]), _eval_expr(args[i + 1], grid)))
        total = 0.0
        for row_i in range(len(sum_vals)):
            if all(_matches_criteria(rng[row_i], crit) for rng, crit in pairs if row_i < len(rng)):
                n = to_number(sum_vals[row_i])
                if n is not None:
                    total += n
        return total

    if name == "VLOOKUP":
        lookup_val = _eval_expr(args[0], grid)
        table_range = args[1]
        col_index = int(_eval_expr(args[2], grid))
        parts = table_range.split(":")
        start_r, start_c = parse_cell_ref(parts[0])
        end_r, end_c = parse_cell_ref(parts[1])
        for r in range(start_r, end_r + 1):
            if r < len(grid) and start_c < len(grid[r]):
                cell_val = grid[r][start_c]
                n_cell = to_number(cell_val)
                n_lookup = _to_num(lookup_val)
                if n_cell is not None and n_lookup is not None:
                    match = n_cell == n_lookup
                else:
                    match = str(cell_val).strip().lower() == str(lookup_val).strip().lower()
                if match:
                    target_c = start_c + col_index - 1
                    if target_c < len(grid[r]):
                        val = grid[r][target_c]
                        n = to_number(val)
                        return n if n is not None else val
        return None

    if name == "INDEX":
        range_vals = resolve_range(grid, args[0])
        row_num = int(_eval_expr(args[1], grid))
        if 1 <= row_num <= len(range_vals):
            val = range_vals[row_num - 1]
            n = to_number(val)
            return n if n is not None else val
        return None

    if name == "MATCH":
        lookup_val = _eval_expr(args[0], grid)
        range_vals = resolve_range(grid, args[1])
        for i, v in enumerate(range_vals):
            n_v = to_number(v)
            n_l = _to_num(lookup_val)
            if n_v is not None and n_l is not None:
                if n_v == n_l:
                    return float(i + 1)
            elif str(v).strip().lower() == str(lookup_val).strip().lower():
                return float(i + 1)
        return None

    if name == "XLOOKUP":
        lookup_val = _eval_expr(args[0], grid)
        lookup_range = resolve_range(grid, args[1])
        return_range = resolve_range(grid, args[2])
        for i, v in enumerate(lookup_range):
            n_v = to_number(v)
            n_l = _to_num(lookup_val)
            if n_v is not None and n_l is not None:
                match = n_v == n_l
            else:
                match = str(v).strip().lower() == str(lookup_val).strip().lower()
            if match and i < len(return_range):
                val = return_range[i]
                n = to_number(val)
                return n if n is not None else val
        return _eval_expr(args[3], grid) if len(args) > 3 else None

    if name == "SUMPRODUCT":
        # Evaluate each argument — could be a range or an expression that returns an array
        arrays = []
        for a in args:
            val = _eval_expr(a, grid)
            if isinstance(val, list):
                arrays.append([_to_num(v) or 0.0 for v in val])
            elif ":" in a and not a.startswith('"'):
                arrays.append([_to_num(v) or 0.0 for v in resolve_range(grid, a)])
            else:
                # Single value — wrap in list
                arrays.append([_to_num(val) or 0.0])
        if not arrays:
            return 0.0
        length = min(len(arr) for arr in arrays)
        total = 0.0
        for i in range(length):
            product = 1.0
            for arr in arrays:
                product *= arr[i]
            total += product
        return total

    if name == "ROUND":
        val = _eval_expr(args[0], grid)
        digits = int(_eval_expr(args[1], grid)) if len(args) > 1 else 0
        return round(float(val), digits)

    if name == "ABS":
        return abs(float(_eval_expr(args[0], grid)))

    if name in ("CONCATENATE", "CONCAT"):
        return "".join(str(_eval_expr(a, grid)) for a in args)

    if name == "LEN":
        return float(len(str(_eval_expr(args[0], grid))))

    if name == "UPPER":
        return str(_eval_expr(args[0], grid)).upper()

    if name == "LOWER":
        return str(_eval_expr(args[0], grid)).lower()

    raise ValueError(f"Unsupported function: {name}")


def _matches_criteria(cell_value: str, criteria: Any) -> bool:
    crit_str = str(criteria).strip()
    for op, fn in [(">=", lambda a, b: a >= b), ("<=", lambda a, b: a <= b),
                   ("<>", lambda a, b: a != b), ("!=", lambda a, b: a != b),
                   (">", lambda a, b: a > b), ("<", lambda a, b: a < b)]:
        if crit_str.startswith(op):
            threshold = to_number(crit_str[len(op):])
            cell_num = to_number(cell_value)
            if threshold is not None and cell_num is not None:
                return fn(cell_num, threshold)
            return False
    cell_num = to_number(cell_value)
    crit_num = to_number(crit_str)
    if cell_num is not None and crit_num is not None:
        return cell_num == crit_num
    return str(cell_value).strip().lower() == crit_str.strip().strip('"').strip("'").lower()
