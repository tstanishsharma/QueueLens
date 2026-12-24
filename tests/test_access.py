from tempfile import TemporaryDirectory
import unittest
from fastapi.testclient import TestClient
from queuelens.api import create_app

class AccessChecks(unittest.TestCase):
    def test_optional_token(self):
        with TemporaryDirectory() as directory:
            with TestClient(create_app(directory+"/db",api_token="test-token")) as client:
                self.assertEqual(client.get("/").status_code,200)
                self.assertEqual(client.get("/v1/reviews/status").status_code,401)
                self.assertEqual(client.get("/v1/reviews/status",headers={"Authorization":"Bearer wrong"}).status_code,401)
                self.assertEqual(client.get("/v1/reviews/status",headers={"Authorization":"Bearer test-token"}).status_code,200)

if __name__=="__main__":unittest.main()
