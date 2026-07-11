import unittest
import os
import sys

# Ensure project root is in python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app

class AppTestCase(unittest.TestCase):
    def setUp(self):
        # Use testing configurations
        os.environ["FLASK_ENV"] = "testing"
        self.app = create_app()
        self.client = self.app.test_client()
        self._ctx = self.app.app_context()
        self._ctx.push()

    def tearDown(self):
        self._ctx.pop()

    def test_config_loading(self):
        """Verify the test configurations are loaded correctly."""
        self.assertTrue(self.app.config["TESTING"])
        self.assertEqual(self.app.config["DB_NAME"], "ai_assistant_test")

    def test_ui_home_redirects(self):
        """Verify home route redirects to login if unauthenticated."""
        response = self.client.get('/')
        # It should redirect to login (302) since ui_login_required is applied
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.location)

    def test_ui_login_page_renders(self):
        """Verify the login page renders successfully."""
        response = self.client.get('/login')
        self.assertEqual(response.status_code, 200)

    def test_ui_signup_page_renders(self):
        """Verify the signup page renders successfully."""
        response = self.client.get('/signup')
        self.assertEqual(response.status_code, 200)

    def test_auth_api_validation(self):
        """Verify Auth endpoint handles missing payload with 400 error."""
        response = self.client.post('/api/auth/login', json={})
        self.assertEqual(response.status_code, 400)
        
        response = self.client.post('/api/auth/signup', json={})
        self.assertEqual(response.status_code, 400)

if __name__ == '__main__':
    unittest.main()
