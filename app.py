import os
import re
from functools import wraps
from pathlib import Path
from flask import Flask, render_template, request, jsonify, redirect, session, url_for
from analyzer import analyze_code

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "codelens-local-dev-secret-key")
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024  # 1 MB upload limit
ALLOWED_EXTENSIONS = {".py", ".js", ".ts", ".java", ".c", ".cpp", ".cs", ".php", ".rb", ".go", ".txt"}
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _safe_next_url(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_email"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentication required. Please log in with your email ID."}), 401
            next_target = request.full_path.rstrip("?") if request.query_string else request.path
            return redirect(url_for("login", next=next_target))
        return view(*args, **kwargs)
    return wrapped


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_email"):
        return redirect(url_for("home"))

    error = None
    email_input = ""
    next_url = _safe_next_url(request.form.get("next") if request.method == "POST" else request.args.get("next"))

    if request.method == "POST":
        email_input = request.form.get("email", "").strip()
        normalized_email = email_input.lower()
        if not normalized_email or len(normalized_email) > 254 or not EMAIL_REGEX.match(normalized_email):
            error = "Please enter a valid email address (for example, name@example.com)."
            return render_template("login.html", error=error, email=email_input, next_url=next_url), 400
        session["user_email"] = normalized_email
        return redirect(next_url or url_for("home"))

    return render_template("login.html", error=error, email=email_input, next_url=next_url)


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/")
@login_required
def home():
    return render_template("index.html", user_email=session.get("user_email"))


@app.post("/api/analyze")
@login_required
def analyze():
    code = request.form.get("code", "")
    filename = request.form.get("filename", "pasted_code.py")
    if "file" in request.files and request.files["file"].filename:
        uploaded = request.files["file"]
        ext = Path(uploaded.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            return jsonify({"error": "Unsupported file type. Upload a source file such as .py, .js, .java, .c or .cpp."}), 400
        try:
            code = uploaded.read().decode("utf-8")
        except UnicodeDecodeError:
            return jsonify({"error": "The uploaded file must be UTF-8 text."}), 400
        filename = uploaded.filename
    if not code.strip():
        return jsonify({"error": "Paste some code or upload a source file first."}), 400
    if len(code) > 200_000:
        return jsonify({"error": "Code is too large. Please submit less than 200 KB."}), 413
    return jsonify(analyze_code(code, filename))

@app.errorhandler(413)
def too_large(_):
    return jsonify({"error": "Upload too large. Maximum file size is 1 MB."}), 413

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
