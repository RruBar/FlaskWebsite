import os
import re
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

with patch.dict(os.environ, {"SECRET_KEY": "local-regression-tests", "DATABASE_URL": "sqlite://"}):
    from main import BlogPost, User, app, db


class SecurityTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        with app.app_context():
            db.create_all()
        self.client = app.test_client()
        self.weather_env = patch.dict(os.environ, {"CWA_API_KEY": ""})
        self.weather_env.start()
        self.addCleanup(self.weather_env.stop)

    def tearDown(self):
        with app.app_context():
            db.drop_all()

    def test_homepage_without_weather_api_key_shows_unavailable_message(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("暫無資料", response.text)

    def csrf(self, page):
        response = self.client.get(page)
        self.assertEqual(response.status_code, 200)
        return re.search(r'name="csrf_token"[^>]+value="([^"]+)"', response.text)[1]

    def post(self, url, page, **data):
        return self.client.post(url, data={"csrf_token": self.csrf(page), **data})

    def register_first_user(self):
        response = self.post("/register", "/register", name="Reader",
                             email="reader@example.com", password="test-password")
        self.assertEqual(response.status_code, 302)
        with app.app_context():
            self.assertFalse(db.session.get(User, 1).is_admin)

    def test_first_registration_cannot_manage_posts(self):
        self.register_first_user()
        self.assertEqual(self.client.get("/new-post").status_code, 403)
        self.assertEqual(self.post("/delete/1", "/contact").status_code, 403)
        self.assertEqual(self.client.get("/logout").status_code, 405)
        self.assertEqual(self.client.post("/logout").status_code, 400)
        self.assertEqual(self.post("/logout", "/blog").status_code, 302)

    def test_admin_article_and_comment_lifecycle(self):
        self.register_first_user()
        grant = self.client.application.test_cli_runner().invoke(args=["grant-admin", "reader@example.com"])
        self.assertEqual(grant.exit_code, 0, grant.output)
        response = self.post("/new-post", "/new-post", title="Example", subtitle="Test article",
                             img_url="https://example.com/image.png",
                             body="<strong>Bold</strong><custom-tag>Text</custom-tag>")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.post("/post-detail/1", "/post-detail/1", body="<em>Plain</em>").status_code, 302)
        page = self.client.get("/post-detail/1").text
        self.assertIn("<strong>Bold</strong>", page)
        self.assertNotIn("<custom-tag>", page)
        self.assertIn("&lt;em&gt;Plain&lt;/em&gt;", page)
        edited = self.post("/edit-post/1", "/edit-post/1", title="Edited", subtitle="Test article",
                           img_url="https://example.com/image.png", body="<strong>Updated</strong>")
        self.assertEqual(edited.status_code, 302)
        self.assertIn("<strong>Updated</strong>", self.client.get("/post-detail/1").text)
        self.assertEqual(self.client.get("/delete/1").status_code, 405)
        self.assertEqual(self.client.post("/delete/1").status_code, 400)
        self.assertEqual(self.post("/delete/1", "/blog").status_code, 302)
        with app.app_context():
            self.assertIsNone(db.session.get(BlogPost, 1))

    def test_existing_password_hash_can_log_in(self):
        with app.app_context():
            user = User(name="Existing", email="existing@example.com",
                        password=generate_password_hash("old-password", method="pbkdf2:sha256", salt_length=8))
            db.session.add(user)
            db.session.commit()
        result = self.post("/login", "/login", email="existing@example.com", password="old-password")
        self.assertEqual(result.location, "/")
        self.assertEqual(self.client.get("/new-post").status_code, 403)
