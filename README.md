# CodeLens — AI-Powered Code Assessment & Improvement Tool

A ready-to-run Flask web application prototype for the problem statement. Users can paste or upload source code, run static checks, inspect highlighted findings, read plain-language explanations, and view a quality score.

## Features
- Paste code or upload `.py`, `.js`, `.ts`, `.java`, `.c`, `.cpp`, `.cs`, `.php`, `.rb`, `.go`, or `.txt` files.
- Python syntax parsing with exact syntax-error line reporting.
- Heuristic checks for hard-coded secrets, `eval`, possible SQL string construction, bare Python exception handlers, mutable defaults, wildcard imports, debug output, TODO/FIXME markers, loose JavaScript equality, `var`, and empty catch blocks.
- Severity levels: high, medium, low.
- Highlighted source lines, simple explanations, suggestions, quality score out of 100.
- Sample vulnerable code to demonstrate the prototype.
- No paid API key required.

## Requirements
- Python 3.9 or newer
- pip

## Run on Windows
1. Extract the ZIP file.
2. Open the extracted folder.
3. Open Command Prompt or PowerShell in that folder.
4. Create a virtual environment (recommended):

   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the application:

   ```bash
   python app.py
   ```

7. Open this address in your browser:

   `http://127.0.0.1:5000`

## Run on macOS / Linux

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then visit `http://127.0.0.1:5000`.

## Project structure

```text
ai_code_assessment_tool/
├── app.py
├── analyzer.py
├── requirements.txt
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── app.js
    └── style.css
```

## How the analysis works
1. The browser sends the code and filename to `/api/analyze`.
2. Flask validates the input and passes the source to `analyzer.py`.
3. Python source is parsed with the built-in `ast` module for syntax errors.
4. Static pattern rules scan source lines for common risky or low-quality patterns.
5. Findings are assigned severity levels and converted into a simple quality score.
6. The browser renders the report, line highlights, explanations, and suggestions.

## Scoring model
Starting score: 100.
- High severity: -20 points each
- Medium severity: -10 points each
- Low severity: -4 points each
- Minimum score: 0

This is an illustrative prototype scoring model, not an industry-standard metric.

## Important limitations
This project is an educational static-analysis prototype, not a full AI model or a replacement for a professional SAST tool. Pattern checks can produce false positives and miss complex bugs. Except for Python syntax parsing, syntax validation is not implemented for every supported language. The suggested code panel does not automatically fix arbitrary code; it provides safe, limited guidance. Always run tests and conduct human code review before using suggested changes in production.

## Suggested future upgrades
- Add language-specific parsers such as ESLint for JavaScript and language servers for other languages.
- Integrate a local code model or an authorized AI API for contextual explanations and code repair.
- Add user accounts, analysis history, PDF reports, and downloadable reports.
- Add unit-test generation and dependency vulnerability scanning.
