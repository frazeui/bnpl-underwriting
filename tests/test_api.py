import sys

sys.path.insert(0, "services/decision")


def test_api_imports_and_has_routes():
    from api import app

    paths = app.openapi()["paths"]
    assert "/decisions" in paths
    assert "/decision/{decision_id}/review" in paths
