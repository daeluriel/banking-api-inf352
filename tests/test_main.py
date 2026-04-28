from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_read_main(): # Le nom commence par test_
    response = client.get("/users")
    assert response.status_code in [200, 401]