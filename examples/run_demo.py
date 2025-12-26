"""
Happy-path demo that exercises the FastAPI app end-to-end using TestClient.

Run: python -m examples.run_demo
"""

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


def main():
    reset_db()
    client = TestClient(app)

    # Create user
    user_resp = client.post("/api/users", params={"name": "Demo User", "email": "demo@example.com"})
    user_resp.raise_for_status()
    user_id = user_resp.json()

    # Import contacts
    contacts = load_contacts()[:5]
    import_resp = client.post("/api/contacts/import", json={"user_id": user_id, "contacts": contacts})
    import_resp.raise_for_status()
    imported_count = import_resp.json()

    # Create campaign
    campaign_payload = {"user_id": user_id, "name": "ML Internship", "goal_text": "Get an ML internship"}
    campaign_resp = client.post("/api/campaigns", json=campaign_payload)
    campaign_resp.raise_for_status()
    campaign = campaign_resp.json()

    # Fetch opportunities
    opp_resp = client.get(f"/api/campaigns/{campaign['id']}/opportunities")
    opp_resp.raise_for_status()
    opportunities = opp_resp.json()
    assert opportunities, "Expected at least one opportunity"

    top_opp = opportunities[0]

    # Generate outreach
    outreach_payload = {
        "user_id": user_id,
        "contact_id": top_opp["contact_id"],
        "campaign_id": campaign["id"],
        "tone": "friendly",
    }
    outreach_resp = client.post("/api/outreach/generate", json=outreach_payload)
    outreach_resp.raise_for_status()
    outreach = outreach_resp.json()

    print("\n=== ConnectSphere Demo Result ===")
    print(f"Imported contacts: {imported_count}")
    print(f"Campaign: {campaign['name']} (id={campaign['id']})")
    print("Top 3 opportunities:")
    for opp in opportunities[:3]:
        print(f" - {opp['contact_name']} (score={opp['score']:.2f})")
    print("\nPrimary outreach subject:")
    print(f"  {outreach['primary_variant']['subject']}")
    print("Primary outreach first line:")
    body_lines = outreach['primary_variant']['body'].splitlines()
    if body_lines:
        print(f"  {body_lines[0]}")
    print("\nAlternate outreach subject:")
    print(f"  {outreach['alternate_variant']['subject']}")


if __name__ == "__main__":
    main()
