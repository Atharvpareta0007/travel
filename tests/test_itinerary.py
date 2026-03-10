import pytest
from fastapi.testclient import TestClient
from app.services.api import app
from app.schemas.itinerary import ItinerarySchema

client = TestClient(app)

@pytest.fixture
def sample_payload():
    return {
        "city": "Paris",
        "traveler_type": "couple"
    }

def test_create_itinerary(sample_payload):
    response = client.post("/itinerary", json=sample_payload)
    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    assert "days" in data
    assert data["version"] == 1
    ItinerarySchema.parse_obj(data)

def test_redesign_day(monkeypatch, sample_payload):
    # Mock DB and planner logic as needed
    pass  # Implement with DB fixtures or mocks

def test_replace_block(monkeypatch, sample_payload):
    # Mock DB and planner logic as needed
    pass  # Implement with DB fixtures or mocks

def test_foursquare_enrichment(monkeypatch):
    # Mock DuckDB and DB session
    pass  # Implement with mocks

def test_schema_validation_failure():
    bad_data = {"summary": {}, "days": [{"day_number": 1}], "version": 1}
    with pytest.raises(Exception):
        ItinerarySchema.parse_obj(bad_data)
