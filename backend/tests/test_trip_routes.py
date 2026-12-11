from copy import deepcopy
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api.routes import trips
from app.core.auth import get_current_user
from app.main import app


class FakeSupabase:
    def __init__(self):
        self.rows = {
            "trips": {},
            "itinerary_days": {},
            "activities": {},
            "budget_items": {},
        }
        self.next_ids = {table: 1 for table in self.rows}

    def table(self, name):
        return FakeQuery(self, name)


class FakeQuery:
    def __init__(self, client, table):
        self.client = client
        self.table_name = table
        self.operation = "select"
        self.filters = {}
        self.payload = {}
        self.single = False

    def select(self, *_):
        return self

    def insert(self, payload):
        self.operation = "insert"
        self.payload = deepcopy(payload)
        return self

    def update(self, payload):
        self.operation = "update"
        self.payload = deepcopy(payload)
        return self

    def delete(self):
        self.operation = "delete"
        return self

    def eq(self, field, value):
        self.filters[field] = value
        return self

    def maybe_single(self):
        self.single = True
        return self

    def order(self, *_args, **_kwargs):
        return self

    def execute(self):
        rows = self.client.rows[self.table_name]
        if self.operation == "insert":
            row_id = f"{self.table_name}-{self.client.next_ids[self.table_name]}"
            self.client.next_ids[self.table_name] += 1
            row = {**self.payload, "id": row_id}
            rows[row_id] = row
            return SimpleNamespace(data=[deepcopy(row)])

        selected = [
            row
            for row in rows.values()
            if all(row.get(field) == value for field, value in self.filters.items())
        ]
        if self.operation == "update":
            for row in selected:
                row.update(self.payload)
        elif self.operation == "delete":
            for row in selected:
                rows.pop(row["id"])
        if self.single:
            data = deepcopy(selected[0]) if selected else None
        else:
            data = deepcopy(selected)
        return SimpleNamespace(data=data)


def test_trip_expense_and_pdf_routes_use_saved_records(monkeypatch):
    fake_supabase = FakeSupabase()
    user = {"id": "user-123", "email": "user@example.test", "role": "authenticated"}
    monkeypatch.setattr(trips, "_client", lambda authorization: fake_supabase)
    monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: user)
    headers = {"Authorization": "Bearer test-token"}
    trip_payload = {
        "title": "Coastal trip",
        "destination": "Goa",
        "starting_location": "Mumbai",
        "departure_date": "2027-01-10",
        "return_date": "2027-01-11",
        "total_budget": 30000,
        "currency": "INR",
        "itinerary": {
            "destination": "Goa",
            "title": "Coastal trip",
            "summary": "A two-day plan.",
            "days": [
                {
                    "day_number": 1,
                    "date": "2027-01-10",
                    "estimated_transportation_cost": 100,
                    "estimated_food_cost": 200,
                    "estimated_activity_cost": 500,
                    "morning": [
                        {
                            "name": "Beach walk",
                            "location": "Goa",
                            "description": "Walk along the coast.",
                        }
                    ],
                }
            ],
            "estimated_total_cost": 800,
        },
    }

    with TestClient(app) as client:
        created = client.post("/api/trips", json=trip_payload, headers=headers)
        assert created.status_code == 201
        trip_id = created.json()["id"]
        saved_trip = fake_supabase.rows["trips"][trip_id]
        assert saved_trip["user_id"] == user["id"]
        assert saved_trip["start_date"] == "2027-01-10"
        assert saved_trip["end_date"] == "2027-01-11"
        assert saved_trip["budget"] == 30000
        assert "owner_id" not in saved_trip
        assert "itinerary" not in saved_trip
        assert created.json()["departure_date"] == "2027-01-10"
        saved_day = next(iter(fake_supabase.rows["itinerary_days"].values()))
        assert saved_day["trip_id"] == trip_id
        saved_activity = next(iter(fake_supabase.rows["activities"].values()))
        assert saved_activity["activity_name"] == "Beach walk"
        assert saved_activity["day_id"] == saved_day["id"]

        trip_detail = client.get(f"/api/trips/{trip_id}", headers=headers)
        assert trip_detail.status_code == 200
        assert trip_detail.json()["itinerary"]["summary"] == "A two-day plan."
        assert trip_detail.json()["itinerary"]["days"][0]["morning"][0]["name"] == "Beach walk"

        expense = client.post(
            f"/api/trips/{trip_id}/expenses",
            json={
                "category": "Food",
                "description": "Lunch",
                "amount": 450,
                "expense_date": "2027-01-10",
            },
            headers=headers,
        )
        assert expense.status_code == 201
        expense_id = expense.json()["id"]
        assert expense.json()["currency"] == "INR"
        assert expense_id in fake_supabase.rows["budget_items"]
        assert client.get(f"/api/trips/{trip_id}/expenses", headers=headers).json()[0]["id"] == expense_id

        pdf = client.get(f"/api/trips/{trip_id}/export/pdf", headers=headers)
        assert pdf.status_code == 200
        assert pdf.headers["content-type"] == "application/pdf"
        assert pdf.content.startswith(b"%PDF")

        assert client.delete(
            f"/api/trips/{trip_id}/expenses/{expense_id}",
            headers=headers,
        ).status_code == 204
        assert client.put(
            f"/api/trips/{trip_id}",
            json={"status": "completed"},
            headers=headers,
        ).json()["status"] == "completed"
        assert client.put(
            f"/api/trips/{trip_id}",
            json={"total_budget": 35000},
            headers=headers,
        ).json()["total_budget"] == 35000
        assert fake_supabase.rows["trips"][trip_id]["budget"] == 35000

        other_user = {"id": "user-456", "email": "other@example.test", "role": "authenticated"}
        monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: other_user)
        assert client.get(f"/api/trips/{trip_id}", headers=headers).status_code == 404
        assert client.get(f"/api/trips/{trip_id}/export/pdf", headers=headers).status_code == 404
        assert client.get("/api/trips", headers=headers).json() == []
        monkeypatch.setitem(app.dependency_overrides, get_current_user, lambda: user)

        assert client.delete(f"/api/trips/{trip_id}", headers=headers).status_code == 204
