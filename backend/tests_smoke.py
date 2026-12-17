from fastapi.testclient import TestClient
from app.main import app


def run_smoke():
    with TestClient(app) as client:
        h = client.get("/api/health").json()
        print("HEALTH:", h)
        assert h["status"] == "ok"
        assert h["total_petitions"] >= 240

        stats = client.get("/api/dashboard/stats").json()
        print("KPIS:", stats["kpis"])
        assert stats["kpis"]["total_petitions"] >= 240

        ev = client.get("/api/evaluation").json()
        print(
            "EVAL:",
            {
                k: ev[k]
                for k in [
                    "dataset_size",
                    "department_accuracy",
                    "urgency_accuracy",
                    "f1_macro",
                    "duplicate_precision",
                    "duplicate_recall",
                    "ai_mode",
                ]
            },
        )
        assert ev["dataset_size"] > 0

        # Login as clerk
        login_res = client.post(
            "/api/auth/login", json={"username": "clerk", "password": "Clerk@123"}
        )
        assert login_res.status_code == 200
        tok = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {tok}"}

        # Submit Tamil petition
        sub_res = client.post(
            "/api/petitions",
            json={
                "title": "Ward 14, Anna Nagar பகுதியில் குடிநீரில் கழிவுநீர் கலப்பு",
                "description": "Ward 14, Anna Nagar பகுதியில் கடந்த மூன்று நாட்களாக குழாயில் வரும் குடிநீரில் கழிவுநீர் கலந்து துர்நாற்றம் வீசுகிறது. உடனடியாக சரி செய்யவும்.",
                "location": "Ward 14, Anna Nagar",
                "language": "Auto",
            },
        )
        assert sub_res.status_code == 201
        sub = sub_res.json()
        print(
            "SUBMITTED:",
            sub["petition_code"],
            sub["original_language"],
            sub["assigned_department_name"],
            sub["urgency_level"],
            "DUPS:",
            len(sub["duplicate_matches"]),
        )
        assert sub["original_language"] == "Tamil"
        assert sub["assigned_department_name"] == "Water Supply"

        # Update status as clerk
        pid = sub["id"]
        upd_res = client.put(
            f"/api/petitions/{pid}/status",
            json={"status": "Under Review", "reason": "Verified by clerk"},
            headers=headers,
        )
        assert upd_res.status_code == 200
        print("UPDATED STATUS:", upd_res.json()["status"])

        # Unauthorized check
        unauth = client.put(
            f"/api/petitions/{pid}/status",
            json={"status": "Resolved"},
        )
        assert unauth.status_code == 401
        print("RBAC CHECK PASSED (401 without token)")

        # Duplicates endpoint
        dups = client.get("/api/duplicates").json()
        print("DUPLICATE MATCHES:", dups["total_matches"], "CLUSTERS:", len(dups["recurring_groups"]))
        assert dups["total_matches"] > 0


if __name__ == "__main__":
    run_smoke()
