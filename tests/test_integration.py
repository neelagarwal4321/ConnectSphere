from pathlib import Path
import json

from fastapi.testclient import TestClient

from backend.main import app
from backend.database import create_db_and_tables


def reset_db():
    db_path = Path("connectsphere.db")
    if db_path.exists():
        db_path.unlink()
    create_db_and_tables()


def load_contacts():
    data_path = Path(__file__).resolve().parent.parent / "data" / "sample_contacts.json"
    return json.loads(data_path.read_text())


def test_end_to_end_flow():
    reset_db()
    client = TestClient(app)

    # Create user
    user_resp = client.post("/api/users", params={"name": "Tester", "email": "tester@example.com"})
    assert user_resp.status_code == 200
    user_id = user_resp.json()

    # Import contacts
    contacts = load_contacts()[:4]
    import_resp = client.post("/api/contacts/import", json={"user_id": user_id, "contacts": contacts})
    assert import_resp.status_code == 200
    assert import_resp.json() == len(contacts)

    # Create campaign
    campaign_payload = {"user_id": user_id, "name": "Outreach", "goal_text": "Find ML internship"}
    campaign_resp = client.post("/api/campaigns", json=campaign_payload)
    assert campaign_resp.status_code == 200
    campaign = campaign_resp.json()

    # Get opportunities
    opp_resp = client.get(f"/api/campaigns/{campaign['id']}/opportunities")
    assert opp_resp.status_code == 200
    opportunities = opp_resp.json()
    assert opportunities

    # Generate outreach
    target = opportunities[0]
    outreach_payload = {
        "user_id": user_id,
        "contact_id": target["contact_id"],
        "campaign_id": campaign["id"],
        "tone": "friendly",
    }
    outreach_resp = client.post("/api/outreach/generate", json=outreach_payload)
    assert outreach_resp.status_code == 200
    outreach = outreach_resp.json()

    assert outreach["primary_variant"]["subject"]
    assert outreach["primary_variant"]["body"]
    assert outreach["alternate_variant"]["subject"]
    assert outreach["alternate_variant"]["body"]
