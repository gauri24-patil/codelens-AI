import io
import unittest

from analyzer import analyze_code
from app import app


class AnalyzerTests(unittest.TestCase):
    def test_clean_python_code(self):
        result = analyze_code("def add(a, b):\n    return a + b\n", "clean.py")
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["grade"], "Excellent")
        self.assertEqual(result["summary"]["total"], 0)

    def test_vulnerable_python_code(self):
        sample = (
            'password = "admin123"\n'
            "def greet(name, items=[]):\n"
            "    try:\n"
            '        query = "SELECT * FROM users WHERE name = \'" + name + "\'"\n'
            "        print(query)\n"
            "        return eval(name)\n"
            "    except:\n"
            "        pass\n"
            "# TODO: fix\n"
        )
        result = analyze_code(sample, "sample.py")
        self.assertEqual(result["summary"], {"total": 7, "high": 3, "medium": 2, "low": 2})
        self.assertEqual(result["score"], 12)
        self.assertEqual(result["grade"], "High risk")
        self.assertIn("except Exception:", result["improved_code"])

    def test_python_syntax_error_reported(self):
        result = analyze_code("def broken(:\n    pass\n", "broken.py")
        self.assertTrue(any(issue["title"] == "Python syntax error" for issue in result["issues"]))
        self.assertEqual(result["issues"][0]["line"], 1)

    def test_javascript_rules(self):
        js_code = "var x = 1;\nif (x == '1') {}\ntry { run(); } catch (e) {}\n"
        result = analyze_code(js_code, "script.js")
        titles = {issue["title"] for issue in result["issues"]}
        self.assertIn("Legacy var declaration", titles)
        self.assertIn("Loose equality comparison", titles)
        self.assertIn("Empty catch block", titles)


class AppAuthAndApiTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_unauthenticated_redirects_to_login(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_unauthenticated_api_returns_401(self):
        response = self.client.post("/api/analyze", data={"code": "print(1)", "filename": "a.py"})
        self.assertEqual(response.status_code, 401)
        self.assertIn("Authentication required", response.get_json()["error"])

    def test_login_page_renders(self):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Sign in with Email", response.data)
        self.assertIn(b'id="themeToggle"', response.data)
        self.assertIn(b"theme.js", response.data)

    def test_theme_static_asset_and_dashboard_toggle(self):
        asset = self.client.get("/static/theme.js")
        self.assertEqual(asset.status_code, 200)
        self.assertIn(b"codelens-theme", asset.data)

        self.client.post("/login", data={"email": "theme@example.com"})
        home_res = self.client.get("/")
        self.assertEqual(home_res.status_code, 200)
        self.assertIn(b'id="themeToggle"', home_res.data)
        self.assertIn(b"theme.js", home_res.data)

    def test_login_rejects_invalid_emails(self):
        for bad_email in ("", "   ", "not-an-email", "user@", "@domain.com", "user@domain"):
            response = self.client.post("/login", data={"email": bad_email})
            self.assertEqual(response.status_code, 400)
            self.assertIn(b"Please enter a valid email address", response.data)

    def test_login_and_logout_flow(self):
        login_res = self.client.post(
            "/login",
            data={"email": "Alice.Dev@Example.com"},
            follow_redirects=True,
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertIn(b"alice.dev@example.com", login_res.data)
        self.assertIn(b"Code assessment", login_res.data)

        # Visiting /login while authenticated redirects to /
        already_in = self.client.get("/login")
        self.assertEqual(already_in.status_code, 302)
        self.assertTrue(already_in.headers["Location"].endswith("/"))

        # Logout clears session
        logout_res = self.client.post("/logout", follow_redirects=False)
        self.assertEqual(logout_res.status_code, 302)
        self.assertIn("/login", logout_res.headers["Location"])

        after_logout = self.client.get("/")
        self.assertEqual(after_logout.status_code, 302)
        self.assertIn("/login", after_logout.headers["Location"])

    def test_safe_next_redirect(self):
        # Open redirect attempt is ignored
        res = self.client.post(
            "/login",
            data={"email": "user@example.com", "next": "https://evil.example.com"},
            follow_redirects=False,
        )
        self.assertEqual(res.status_code, 302)
        self.assertTrue(res.headers["Location"].endswith("/"))

    def test_authenticated_analyze_paste_and_upload(self):
        self.client.post("/login", data={"email": "tester@example.com"})

        # Pasted code
        res = self.client.post("/api/analyze", data={"code": "print('hi')\n", "filename": "hello.py"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["summary"]["low"], 1)

        # Empty code
        empty_res = self.client.post("/api/analyze", data={"code": "   ", "filename": "empty.py"})
        self.assertEqual(empty_res.status_code, 400)

        # File upload
        upload_res = self.client.post(
            "/api/analyze",
            data={"file": (io.BytesIO(b"def ok():\n    return 1\n"), "ok.py")},
            content_type="multipart/form-data",
        )
        self.assertEqual(upload_res.status_code, 200)
        self.assertEqual(upload_res.get_json()["score"], 100)

        # Unsupported file type
        bad_file = self.client.post(
            "/api/analyze",
            data={"file": (io.BytesIO(b"binary"), "bad.exe")},
            content_type="multipart/form-data",
        )
        self.assertEqual(bad_file.status_code, 400)


if __name__ == "__main__":
    unittest.main()
