import ast
import re
from pathlib import Path

RULES = [
    {
        "id": "hardcoded-secret", "pattern": r"(?i)(password|api[_-]?key|secret|token)\s*=\s*['\"][^'\"]{4,}['\"]",
        "title": "Possible hard-coded secret", "severity": "high", "category": "Security",
        "explanation": "A password, token or API key appears to be written directly in the source code. Anyone who can read this file may obtain it.",
        "suggestion": "Load secrets from environment variables or a secure secrets manager instead of storing them in source code.",
        "replacement": None
    },
    {
        "id": "eval", "pattern": r"\beval\s*\(", "title": "Use of eval()", "severity": "high", "category": "Security",
        "explanation": "eval() executes text as code. If that text comes from a user, an attacker may run unwanted commands.",
        "suggestion": "Avoid eval(). Parse expected input with a safe parser or use an explicit set of allowed operations.",
        "replacement": None
    },
    {
        "id": "sql-concat", "pattern": r"(?i)(SELECT|INSERT|UPDATE|DELETE).*(\+|%s|\.format\s*\()",
        "title": "Possible SQL query construction", "severity": "high", "category": "Security",
        "explanation": "The SQL statement may be assembled by joining values into a query. Untrusted values can change the meaning of the query.",
        "suggestion": "Use parameterized queries (placeholders) and pass values separately to the database driver.",
        "replacement": None
    },
    {
        "id": "debug-print", "pattern": r"\bprint\s*\(", "title": "Debug output left in code", "severity": "low", "category": "Maintainability",
        "explanation": "A print statement may expose internal information or create unwanted output in a finished application.",
        "suggestion": "Use a configurable logging framework and remove temporary debugging output before release.",
        "replacement": None
    },
    {
        "id": "bare-except", "pattern": r"(?m)^\s*except\s*:", "title": "Bare exception handler", "severity": "medium", "category": "Reliability",
        "explanation": "A bare except catches almost every exception, including ones your program may not be able to handle safely. This can hide real problems.",
        "suggestion": "Catch the specific exception types you expect, such as ValueError or FileNotFoundError.",
        "replacement": None
    },
    {
        "id": "mutable-default", "pattern": r"(?m)^\s*def\s+\w+\s*\([^)]*=\s*(\[\]|\{\})",
        "title": "Mutable default argument", "severity": "medium", "category": "Reliability",
        "explanation": "Python reuses a list or dictionary used as a default argument across function calls. Changes can unexpectedly carry over.",
        "suggestion": "Use None as the default, then create a new list or dictionary inside the function.",
        "replacement": None
    },
    {
        "id": "wildcard-import", "pattern": r"(?m)^\s*from\s+\S+\s+import\s+\*",
        "title": "Wildcard import", "severity": "low", "category": "Maintainability",
        "explanation": "Importing everything can hide where names came from and may cause naming conflicts.",
        "suggestion": "Import only the functions or classes that this file actually uses.",
        "replacement": None
    },
    {
        "id": "todo", "pattern": r"(?i)\b(TODO|FIXME)\b", "title": "Unfinished work marker", "severity": "low", "category": "Maintainability",
        "explanation": "This line contains a TODO or FIXME marker, which may indicate unfinished or known-broken work.",
        "suggestion": "Review the note and complete the task or track it in your issue system.",
        "replacement": None
    },
    {
        "id": "js-equality", "pattern": r"(?<![=!])==(?!=)",
        "title": "Loose equality comparison", "severity": "low", "category": "Reliability",
        "explanation": "JavaScript's == operator converts types before comparing. This can produce surprising results.",
        "suggestion": "Use === when you want both value and type to match. Check the intended behavior before changing it.",
        "replacement": None
    },
    {
        "id": "js-var", "pattern": r"(?m)^\s*var\s+\w+",
        "title": "Legacy var declaration", "severity": "low", "category": "Maintainability",
        "explanation": "var has function scope and can be redeclared, which may make variables harder to reason about.",
        "suggestion": "Prefer const for values that are not reassigned, or let for values that are reassigned.",
        "replacement": None
    },
    {
        "id": "empty-catch", "pattern": r"(?s)catch\s*\([^)]*\)\s*\{\s*\}",
        "title": "Empty catch block", "severity": "medium", "category": "Reliability",
        "explanation": "The program silently ignores an error. This makes failures difficult to diagnose and can leave the application in an invalid state.",
        "suggestion": "Handle the error, log useful context, or re-throw it when the current function cannot recover.",
        "replacement": None
    },
]

def _issue(line, rule, snippet):
    return {
        "line": line, "severity": rule["severity"], "category": rule["category"],
        "title": rule["title"], "explanation": rule["explanation"],
        "suggestion": rule["suggestion"], "snippet": snippet.strip()[:180]
    }

def analyze_code(code, filename="source_code.py"):
    lines = code.splitlines() or [""]
    ext = Path(filename).suffix.lower()
    issues = []
    seen = set()

    # Python parser gives precise syntax-error locations.
    if ext == ".py":
        try:
            ast.parse(code)
        except SyntaxError as exc:
            line_no = max(1, exc.lineno or 1)
            msg = exc.msg or "Invalid Python syntax"
            issues.append({
                "line": line_no, "severity": "high", "category": "Syntax",
                "title": "Python syntax error", "explanation": f"Python cannot understand this statement: {msg}. Check brackets, colons, indentation and spelling.",
                "suggestion": "Correct the syntax shown on this line, then run the analysis again.",
                "snippet": lines[line_no-1].strip() if line_no <= len(lines) else ""
            })

    # Heuristic checks apply across common languages. These are warnings, not proof of a defect.
    for rule in RULES:
        for i, line in enumerate(lines, start=1):
            if re.search(rule["pattern"], line):
                key = (i, rule["id"])
                if key not in seen:
                    issues.append(_issue(i, rule, line))
                    seen.add(key)

    # Basic Python-specific quality checks.
    if ext == ".py":
        for i, line in enumerate(lines, start=1):
            if re.match(r"^\s*import\s+\w+", line) and " as " not in line:
                pass
            if len(line) > 100 and not line.lstrip().startswith("#"):
                issues.append({
                    "line": i, "severity": "low", "category": "Style",
                    "title": "Long line", "explanation": "This line is longer than 100 characters and may be difficult to read.",
                    "suggestion": "Break the statement into smaller parts or use parentheses for a multi-line expression.",
                    "snippet": line.strip()[:180]
                })

    # Stable ordering: high, medium, low, then line.
    rank = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda x: (rank.get(x["severity"], 3), x["line"]))
    counts = {s: sum(1 for x in issues if x["severity"] == s) for s in ("high", "medium", "low")}
    score = max(0, 100 - counts["high"] * 20 - counts["medium"] * 10 - counts["low"] * 4)

    # Offer a safe, illustrative improved version for common Python patterns only.
    improved = code
    improvements = []
    if ext == ".py":
        if re.search(r"(?m)^\s*except\s*:", improved):
            improved = re.sub(r"(?m)^(\s*)except\s*:", r"\1except Exception:", improved)
            improvements.append("Changed bare except to except Exception. Review whether a narrower exception type is more appropriate.")
        if re.search(r"(?m)^\s*from\s+\S+\s+import\s+\*", improved):
            improvements.append("Replace wildcard imports with explicit imports; the correct names depend on how this module is used.")
        if re.search(r"(?m)^\s*def\s+\w+\s*\([^)]*=\s*(\[\]|\{\})", improved):
            improvements.append("Change mutable default arguments to None and initialize the object inside the function. This needs a function-specific edit.")
    if not improvements:
        improvements.append("No automatic edit was applied. Review the suggestions below and validate changes with your own tests.")
    return {
        "filename": filename, "language": ext.lstrip(".") or "text",
        "score": score, "grade": "Excellent" if score >= 90 else "Good" if score >= 75 else "Needs attention" if score >= 50 else "High risk",
        "summary": {"total": len(issues), **counts},
        "issues": issues, "improved_code": improved, "improvements": improvements,
        "lines": [{"number": i, "text": line} for i, line in enumerate(lines, start=1)],
        "notice": "This prototype uses static rules and Python syntax parsing. Findings are heuristic, may include false positives, and are not a substitute for tests, code review or a dedicated security scanner."
    }
