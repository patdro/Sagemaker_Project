import os
import pytest
from fastapi.testclient import TestClient

# Ensure env var set before app import
os.environ.setdefault("MODEL_DIR", "outputs/ner-bert-base/final")

from app.main import app  # noqa: E402

client = TestClient(app)


def test_root():
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_predict_smoke():
    r = client.post("/predict", json={"text": "Barack Obama met Tim Cook in California."})
    assert r.status_code == 200
    data = r.json()
    assert "entities" in data
    # Allow zero or more entities depending on model quality; ensure shape is valid
    assert isinstance(data["entities"], list)