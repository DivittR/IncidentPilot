import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    from app.database import get_db
    from app.main import app

    class EmptyQuery:
        def filter(self, *args, **kwargs):
            return self

        def order_by(self, *args, **kwargs):
            return self

        def limit(self, *args, **kwargs):
            return self

        def first(self):
            return None

        def all(self):
            return []

    class FakeSession:
        def query(self, *args, **kwargs):
            return EmptyQuery()

    def override_get_db():
        yield FakeSession()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
