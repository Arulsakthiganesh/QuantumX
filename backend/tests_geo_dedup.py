from fastapi.testclient import TestClient
from app.main import app


def test_geo_dedup_rules():
    with TestClient(app) as client:
        # 1. Submit initial Master Ticket at a fresh GPS coordinate (11.0168, 76.9558)
        p1 = client.post(
            "/api/petitions",
            json={
                "title": "Burst water main flooding street",
                "description": "A major underground drinking water pipeline burst near the main junction, flooding nearby homes.",
                "location": "RS Puram, Sector 1",
                "latitude": 11.0168,
                "longitude": 76.9558,
            },
        )
        assert p1.status_code == 201
        m1 = p1.json()
        assert m1["master_ticket_id"] is None
        assert m1["total_count"] == 1

        # 2. Rule 1: Same Location (~25m away, <= 100m) + Same Issue -> Group under m1 & increment total_count
        p2 = client.post(
            "/api/petitions",
            json={
                "title": "Drinking water pipeline burst and street flooded",
                "description": "Underground drinking water pipeline burst near the junction, flooding houses on the street.",
                "location": "RS Puram, Sector 1",
                "latitude": 11.0170,
                "longitude": 76.9559,
            },
        )
        assert p2.status_code == 201
        c2 = p2.json()
        assert c2["master_ticket_id"] == m1["id"], f"Expected master {m1['id']}, got {c2['master_ticket_id']}"

        m1_updated = client.get(f"/api/petitions/{m1['id']}").json()
        assert m1_updated["total_count"] == 2
        assert len(m1_updated["grouped_petitions"]) == 1
        print("RULE 1 PASSED: Same Location (<=100m) + Same Issue grouped under Master Ticket, total_count=2")

        # 3. Rule 2: Different Location (~5km away, > 100m) + Same Issue -> Separate Master Ticket
        p3 = client.post(
            "/api/petitions",
            json={
                "title": "Burst water main flooding street",
                "description": "A major underground drinking water pipeline burst near the main junction, flooding nearby homes.",
                "location": "Gandhipuram, Sector 5",
                "latitude": 11.0600,
                "longitude": 76.9600,
            },
        )
        assert p3.status_code == 201
        m3 = p3.json()
        assert m3["master_ticket_id"] is None
        assert m3["id"] != m1["id"]
        print("RULE 2 PASSED: Different Location (>100m) + Same Issue kept as separate Master Ticket")

        # 4. Rule 3: Same Location (<= 100m) + Different Issue -> Separate Master Ticket
        p4 = client.post(
            "/api/petitions",
            json={
                "title": "Snapped high-tension electric wire sparking on road",
                "description": "A live overhead electricity cable snapped during wind and is sparking on the pavement.",
                "location": "RS Puram, Sector 1",
                "latitude": 11.0169,
                "longitude": 76.9558,
            },
        )
        assert p4.status_code == 201
        m4 = p4.json()
        assert m4["master_ticket_id"] is None
        assert m4["id"] != m1["id"]
        print("RULE 3 PASSED: Same Location (<=100m) + Different Issue kept as separate Master Ticket")

        # 5. Verify list_petitions returns Master Tickets with clusters
        lst = client.get("/api/petitions?limit=50").json()
        clusters = [it for it in lst["items"] if it["total_count"] > 1]
        print(f"MASTER TICKETS IN LIST: {lst['total']}, LOCAL CLUSTERS (count > 1): {len(clusters)}")
        assert len(clusters) > 0


if __name__ == "__main__":
    test_geo_dedup_rules()
