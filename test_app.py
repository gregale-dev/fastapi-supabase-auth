import os
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from main import app


class Tests(unittest.TestCase):
    def test_endpoints(self):
        observed = []
        def upstream(request):
            observed.append(request)
            assert request.headers["apikey"] == "sb_publishable_fixture"
            token = request.headers["authorization"]
            if request.url.path == "/auth/v1/user":
                if token == "Bearer expired":
                    return httpx.Response(401)
                return httpx.Response(200, json={"id": token})
            assert request.url.path == "/rest/v1/gregale_guide_notes"
            assert request.url.params["select"] == "title"
            if token == "Bearer upstream-down":
                return httpx.Response(503)
            notes = [{"title": "Owner A fixture"}] if token == "Bearer owner-a" else []
            return httpx.Response(200, json=notes)

        def fake_client():
            return httpx.AsyncClient(
                base_url="https://example.supabase.co",
                headers={"apikey": "sb_publishable_fixture"},
                transport=httpx.MockTransport(upstream),
            )

        with patch("main.get_client", side_effect=fake_client):
            c = TestClient(app)
            self.assertEqual(c.get("/healthz").json(), {"status": "ok"})
            self.assertEqual(c.get("/my-notes").status_code, 401)
            self.assertEqual(len(observed), 0)
            self.assertEqual(c.get("/my-notes", headers={"Authorization": "Bearer expired"}).status_code, 401)
            self.assertEqual(len(observed), 1)
            a = c.get("/my-notes", headers={"Authorization": "Bearer owner-a"})
            self.assertEqual(a.json(), {"notes": [{"title": "Owner A fixture"}]})
            self.assertEqual(a.headers["Cache-Control"], "private, no-store")
            b = c.get("/my-notes", headers={"Authorization": "Bearer owner-b"})
            self.assertEqual(b.json(), {"notes": []})
            self.assertEqual(c.get("/my-notes", headers={"Authorization": "Bearer upstream-down"}).status_code, 502)

    def test_forbids_misconfigured_deployment(self):
        c = TestClient(app)
        with patch.dict(os.environ, {"SUPABASE_URL":"https://example.supabase.co","SUPABASE_PUBLISHABLE_KEY":"sb_secret_never"}):
            self.assertEqual(c.get("/my-notes", headers={"Authorization": "Bearer a"}).status_code, 500)

if __name__ == "__main__":
    unittest.main()
