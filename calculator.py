



import ast
import math
import cmath
import operator
import readline
import re
import sys
import argparse
import json
import os

# Try to import matplotlib for plotting; plotting is optional
try:
    import matplotlib.pyplot as plt
    from numpy import linspace, array
    MATPLOTLIB_AVAILABLE = True
except Exception:
    MATPLOTLIB_AVAILABLE = False

# Global settings
DEG_MODE = True  # default to degrees for user convenience
MEMORY = 0.0
HISTORY = []

# Allowed math functions (we wrap trig funcs to respect DEG_MODE)
def _wrap_trig(f):
    def inner(x):
        if DEG_MODE:
            return f(math.radians(x))
        return f(x)
    return inner

def _wrap_atrig(f):
    def inner(x):
        v = f(x)
        if DEG_MODE:
            return math.degrees(v)
        return v
    return inner

# Numeric factorial wrapper that raises on non-integers for math.factorial
def _safe_factorial(x):
    if isinstance(x, complex):
        # Use gamma for complex factorial-like extension
        return cmath.gamma(x + 1)
    # allow non-integer floats close to integers? require integer-ish:
    if abs(x - round(x)) < 1e-12:
        n = int(round(x))
        if n < 0:
            raise ValueError("factorial() not defined for negative values")
        return math.factorial(n)
    raise ValueError("factorial() requires integer value")

# Permutations and combinations
def _perm(n, k=None):
    if k is None:
        return math.perm(int(n))
    return math.perm(int(n), int(k))

def _comb(n, k):
    return math.comb(int(n), int(k))

# Expose functions mapping
MATH_FUNCTIONS = {
    # trig (respect DEG_MODE)
    "sin": _wrap_trig(math.sin),
    "cos": _wrap_trig(math.cos),
    "tan": _wrap_trig(math.tan),
    "asin": _wrap_atrig(math.asin),
    "acos": _wrap_atrig(math.acos),
    "atan": _wrap_atrig(math.atan),
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "exp": math.exp,
    "ln": math.log,          # ln(x) -> natural log
    "log": lambda x, base=math.e: math.log(x, base),
    "log10": math.log10,
    "sqrt": math.sqrt,
    "abs": abs,
    "factorial": _safe_factorial,
    "perm": _perm,
    "comb": _comb,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "degrees": math.degrees,
    "radians": math.radians,
    "re": lambda z: z.real,
    "im": lambda z: z.imag,
    "conj": lambda z: z.conjugate(),
}

# Constants
CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau if hasattr(math, "tau") else 2 * math.pi,
    "phi": (1 + 5 ** 0.5) / 2,
    "i": 1j,
    "j": 1j,
}

# Allowed AST nodes
ALLOWED_NODES = {
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name,
    ast.Load, ast.Constant, ast.Num, ast.Tuple,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.FloorDiv,
    ast.USub, ast.UAdd, ast.LShift, ast.RShift, ast.BitXor, ast.BitAnd, ast.BitOr,
    ast.Invert, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
    ast.List, ast.Dict, ast.Subscript, ast.Slice, ast.Index,
}

# But we will only allow a smaller set of operators in practice
ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.FloorDiv)
ALLOWED_UNARYOPS = (ast.UAdd, ast.USub, ast.Invert)

# Helper: replace '^' with '**', handle factorial 'n!'
def preprocess(expr: str) -> str:
    # replace caret with power
    expr = expr.replace("^", "**")
    # remove commas used as thousands separators (e.g., 1,000)
    expr = re.sub(r'(?<=\d),(?=\d)', '', expr)
    # replace postfix factorial like 5! or (3+2)! with factorial(...)
    # This regex handles numbers, parentheses, variable names.
    # Iterate until no more postfix ! occurrences
    while "!" in expr:
        # find pattern of <token>! where token is number, variable, or parenthesis expression
        m = re.search(r'([A-Za-z_][A-Za-z0-9_]*|\d+(\.\d+)?|\([^()]*\))!', expr)
        if not m:
            # cannot safely parse other kinds of !, break to avoid infinite loop
            break
        token = m.group(1)
        start, end = m.span()
        expr = expr[:start] + f'factorial({token})' + expr[end:]
    return expr

# AST validator and transformer
class SafeEvaluator(ast.NodeTransformer):
    def __init__(self, names):
        super().__init__()
        self.names = names

    def generic_visit(self, node):
        nodetype = type(node)
        if nodetype not in ALLOWED_NODES:
            raise ValueError(f"Disallowed expression: {nodetype.__name__}")
        return super().generic_visit(node)

    def visit_Call(self, node: ast.Call):
        # Only allow calls to simple names (no attribute access)
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            if func_name not in self.names:
                raise ValueError(f"Use of unknown function or symbol: {func_name}")
        else:
            raise ValueError("Only direct function calls are allowed (no attribute access).")
        # Visit args and keywords
        for a in node.args:
            self.visit(a)
        for k in node.keywords:
            self.visit(k.value)
        return node

    def visit_Name(self, node: ast.Name):
        if node.id not in self.names:
            raise ValueError(f"Use of unknown name: {node.id}")
        return node

    def visit_BinOp(self, node: ast.BinOp):
        if type(node.op) not in ALLOWED_BINOPS:
            raise ValueError(f"Operator {type(node.op).__name__} not allowed")
        self.visit(node.left)
        self.visit(node.right)
        return node

    def visit_UnaryOp(self, node: ast.UnaryOp):
        if type(node.op) not in ALLOWED_UNARYOPS:
            raise ValueError(f"Unary operator {type(node.op).__name__} not allowed")
        self.visit(node.operand)
        return node

# Evaluate expression safely
def safe_eval(expr: str, variables=None):
    if variables is None:
        variables = {}
    expr = expr.strip()
    if not expr:
        raise ValueError("Empty expression")
    expr = preprocess(expr)
    # Build allowed names mapping
    names = {}
    names.update(MATH_FUNCTIONS)
    names.update(CONSTANTS)
    # Add variables to names
    for k, v in variables.items():
        names[k] = v
    # Add memory and helpers
    names["mem"] = MEMORY
    # Parse AST
    try:
        node = ast.parse(expr, mode='eval')
    except SyntaxError as e:
        raise ValueError(f"Syntax error: {e}")
    # Validate
    SafeEvaluator(names).visit(node)
    # Compile and eval in a restricted namespace
    code = compile(node, "<safe>", "eval")
    try:
        result = eval(code, {"__builtins__": {}}, names)
    except Exception as e:
        raise
    return result

# REPL commands
def show_help():
    print("""
Available commands (type ':' followed by command):
:help                       Show this help
:exit                       Exit
:deg                        Set degree mode for trig functions
:rad                        Set radian mode for trig functions
:mem+ <expr>                Add value of <expr> to memory
:mem- <expr>                Subtract value of <expr> from memory
:memr                       Recall memory
:memc                       Clear memory
:history                    Show calculation history
:savehist <file>            Save history to file (JSON)
:loadhist <file>            Load history from file (JSON)
:plot <expr> <var> <a> <b>  Plot expr(var) over [a,b] (requires matplotlib)
:vars                       Show available variables and last result
:consts                     Show available constants
Note:
- Use '^' or '**' for powers.
- Factorial: '5!' or factorial(5)
- Combinations/permutations: comb(n,k), perm(n,k)
- Complex numbers: use j, e.g., (1+2j)**2
""")

def show_consts():
    print("Constants:")
    for k, v in sorted(CONSTANTS.items()):
        print(f"  {k} = {v}")

def show_vars(last_result):
    print("Built-in functions: (most common)")
    keys = sorted(list(MATH_FUNCTIONS.keys()))
    print("  " + ", ".join(keys))
    print(f"Last result: {last_result!s}")
    print(f"Memory: {MEMORY!s}")
    print(f"Mode: {'DEG' if DEG_MODE else 'RAD'}")

def plot_expression(expr, varname, a, b):
    if not MATPLOTLIB_AVAILABLE:
        print("Plotting requires matplotlib and numpy. Install them to use plotting.")
        return
    # create lambda for variable varname
    expr_pre = expr
    # We'll evaluate with the variable name bound to numeric arrays using numpy
    try:
        import numpy as np
    except Exception:
        print("Plotting requires numpy. Install matplotlib (which installs numpy).")
        return
    # convert '^' and factorial etc
    expr_pre = preprocess(expr_pre)
    # We will create a vectorized lambda using numpy functions where possible.
    # Map names to numpy equivalents where applicable
    np_names = {
        "sin": np.sin,
        "cos": np.cos,
        "tan": np.tan,
        "asin": np.arcsin,
        "acos": np.arccos,
        "atan": np.arctan,
        "sinh": np.sinh,
        "cosh": np.cosh,
        "tanh": np.tanh,
        "exp": np.exp,
        "ln": np.log,
        "log": np.log,
        "log10": np.log10,
        "sqrt": np.sqrt,
        "abs": np.abs,
        "pi": math.pi,
        "e": math.e,
    }
    # create x values
    xs = np.linspace(a, b, 1000)
    local = {}
    local.update(np_names)
    local[varname] = xs
    # also support math functions by pointing to numpy where possible; fallback to python math for scalars
    try:
        y = eval(compile(ast.parse(expr_pre, mode='eval'), "<plot>", "eval"), {"__builtins__": {}}, local)
    except Exception as e:
        print(f"Plotting error: {e}")
        return
    plt.figure()
    plt.plot(xs, y)
    plt.grid(True)
    plt.xlabel(varname)
    plt.ylabel(expr)
    plt.title(f"Plot: {expr}")
    plt.show()

# Entry point for REPL
def repl():
    global DEG_MODE, MEMORY, HISTORY
    last_result = None
    print("Professional Scientific Calculator — Type ':help' for commands. Ctrl-D to exit.")
    try:
        while True:
            try:
                prompt = f"[{'DEG' if DEG_MODE else 'RAD'}] >>> "
                line = input(prompt).strip()
            except EOFError:
                print()
                break
            if not line:
                continue
            # Commands beginning with :
            if line.startswith(":"):
                parts = line[1:].split()
                cmd = parts[0].lower()
                args = parts[1:]
                try:
                    if cmd == "help":
                        show_help()
                    elif cmd == "exit":
                        break
                    elif cmd == "deg":
                        DEG_MODE = True
                        print("Mode: DEG")
                    elif cmd == "rad":
                        DEG_MODE = False
                        print("Mode: RAD")
                    elif cmd == "mem+":
                        if not args:
                            print("Usage: :mem+ <expr>")
                            continue
                        expr = " ".join(args)
                        val = safe_eval(expr, {"ans": last_result} if last_result is not None else {})
                        MEMORY += val
                        print(f"Memory = {MEMORY}")
                    elif cmd == "mem-":
                        if not args:
                            print("Usage: :mem- <expr>")
                            continue
                        expr = " ".join(args)
                        val = safe_eval(expr, {"ans": last_result} if last_result is not None else {})
                        MEMORY -= val
                        print(f"Memory = {MEMORY}")
                    elif cmd == "memr":
                        print(MEMORY)
                    elif cmd == "memc":
                        MEMORY = 0.0
                        print("Memory cleared")
                    elif cmd == "history":
                        if not HISTORY:
                            print("<no history>")
                        for i, (inp, out) in enumerate(HISTORY, 1):
                            print(f"{i:3d}: {inp} -> {out}")
                    elif cmd == "savehist":
                        if not args:
                            print("Usage: :savehist filename")
                            continue
                        fname = args[0]
                        with open(fname, "w", encoding="utf8") as f:
                            json.dump(HISTORY, f, default=str, indent=2)
                        print(f"Saved history to {fname}")
                    elif cmd == "loadhist":
                        if not args:
                            print("Usage: :loadhist filename")
                            continue
                        fname = args[0]
                        with open(fname, "r", encoding="utf8") as f:
                            HISTORY = json.load(f)
                        print(f"Loaded history from {fname}")
                    elif cmd == "plot":
                        if len(args) < 4:
                            print("Usage: :plot <expr> <var> <start> <end>")
                            continue
                        expr = args[0]
                        var = args[1]
                        a = float(args[2])
                        b = float(args[3])
                        plot_expression(expr, var, a, b)
                    elif cmd == "vars":
                        show_vars(last_result)
                    elif cmd == "consts":
                        show_consts()
                    else:
                        print(f"Unknown command: {cmd} (type :help)")
                except Exception as e:
                    print("Error:", e)
                continue

            # Evaluate expression
            try:
                val = safe_eval(line, {"ans": last_result} if last_result is not None else {})
                last_result = val
                HISTORY.append((line, repr(val)))
                # Print result nicely
                if isinstance(val, float):
                    # format floats with sensible precision
                    print(f"{val:.12g}")
                else:
                    print(val)
            except Exception as e:
                print("Error:", e)
    except KeyboardInterrupt:
        print("\nKeyboardInterrupt, exiting.")
    print("Goodbye!")

# Allow running single expression from CLI
def eval_expr_from_args(expression):
    global DEG_MODE, MEMORY
    try:
        val = safe_eval(expression)
        if isinstance(val, float):
            print(f"{val:.12g}")
        else:
            print(val)
    except Exception as e:
        print("Error:", e)
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Professional Scientific Calculator")
    parser.add_argument("-e", "--eval", help="Evaluate an expression and exit", type=str)
    parser.add_argument("--rad", action="store_true", help="Start in radian mode")
    parser.add_argument("--deg", action="store_true", help="Start in degree mode (default)")
    args = parser.parse_args()
    global DEG_MODE
    if args.rad:
        DEG_MODE = False
    if args.deg:
        DEG_MODE = True
    if args.eval:
        eval_expr_from_args(args.eval)
    else:
        repl()

if __name__ == "__main__":
    main()