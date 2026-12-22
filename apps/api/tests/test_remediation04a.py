from fastapi.testclient import TestClient
from app.main import app


def test_rename_scope_and_revision_lineage():
    with TestClient(app) as client:
        reg = client.post("/api/v1/auth/register", json={"full_name": "Audit User", "email": "audit04a@nova.dev", "password": "Password123!"})
        assert reg.status_code == 201
        csrf = {"X-CSRF-Token": reg.json()["csrf_token"]}

        # Create conversation
        c = client.post("/api/v1/conversations", json={"title": "Initial"}, headers=csrf).json()["conversation"]
        cid = c["id"]
        assert c["document_scope"] == "manual"

        # Rename & toggle document scope
        upd = client.patch(f"/api/v1/conversations/{cid}", json={"title": "Renamed", "document_scope": "library"}, headers=csrf)
        assert upd.status_code == 200
        assert upd.json()["conversation"]["title"] == "Renamed"
        assert upd.json()["conversation"]["document_scope"] == "library"

        # First user message
        client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "First version"}, headers=csrf)
        msgs = client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]
        assert len(msgs) == 1
        first_id = msgs[0]["id"]

        # Edited user message preserves original & links parent_message_id
        client.post("/api/v1/chat/completions", json={"conversation_id": cid, "message": "Edited version", "parent_message_id": first_id}, headers=csrf)
        msgs_after = client.get(f"/api/v1/conversations/{cid}/messages").json()["messages"]
        assert len(msgs_after) == 2
        assert msgs_after[0]["content"] == "First version"
        assert msgs_after[1]["parent_message_id"] == first_id
