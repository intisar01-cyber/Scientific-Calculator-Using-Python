
# Professional Scientific Calculator (Python)

This is a professional scientific calculator implemented in Python. It offers:

- Safe expression evaluation (no arbitrary code execution)
- Standard math functions: sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, exp, ln/log, log10, sqrt, abs, factorial, comb, perm
- Constants: pi, e, tau, phi
- Complex number support (use `j` for imaginary unit)
- Degree / Radian mode toggle (`:deg` / `:rad`)
- Memory register and history
- Quick plotting using matplotlib (`:plot expression var start end`)
- REPL with interactive history and helpful commands

Requirements
- Python 3.8+
- Optional: matplotlib (for plotting)

Usage
- Run the calculator:
  - CLI: `python calculator.py`
  - For help inside the REPL, type `:help`

Examples
- Basic arithmetic: `2+3*4`
- Power: `2^10` (or `2**10`)
- Trigonometry: `sin(30)` (in degrees mode) or `sin(pi/6)` (in radians)
- Logarithms: `ln(10)` or `log(100,10)`
- Factorial: `5!` or `factorial(5)`
- Combinations/permutations: `comb(10,3)` or `perm(10,3)`
- Complex numbers: `(1+2j)**2`
- Plot: `:plot sin(x) x -6.28 6.28`

REPL Commands
- `:help` — show help
- `:exit` — exit calculator
- `:deg` / `:rad` — set degree/radian mode for trig functions
- `:mem+ expr` — add value of expr to memory
- `:mem- expr` — subtract value from memory
- `:memr` — recall memory
- `:memc` — clear memory
- `:history` — show history
- `:savehist filename` — save history to file (json)
- `:loadhist filename` — load history from file
- `:plot expr var start end` — plot expr (uses matplotlib)
- `:vars` — show available variable names and values
- `:consts` — show constants

Notes
- The evaluator is intentionally restricted to prevent executing arbitrary Python code.
- If plotting is required, ensure matplotlib is installed.

License:intisar01-cyber
