"""
Tests for restocking API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_restocking_orders():
    """Submitted orders live in a module-level list; clear it so tests stay independent."""
    main.restocking_orders.clear()
    yield
    main.restocking_orders.clear()


def gap(forecast):
    return max(forecast["forecasted_demand"] - forecast["current_demand"], 0)


class TestRestockRecommendations:
    """Test suite for GET /api/restocking/recommendations."""

    def test_get_recommendations_structure(self, client):
        """Test the response shape and field types."""
        response = client.get("/api/restocking/recommendations?budget=1000")
        assert response.status_code == 200

        data = response.json()
        for field in ["budget", "total_cost", "remaining_budget", "max_budget", "items"]:
            assert field in data
        assert isinstance(data["items"], list)
        assert len(data["items"]) > 0

        for item in data["items"]:
            assert isinstance(item["item_sku"], str)
            assert isinstance(item["quantity"], int)
            assert item["quantity"] > 0
            assert isinstance(item["unit_cost"], (int, float))
            assert isinstance(item["lead_time_days"], int)
            assert abs(item["line_total"] - item["quantity"] * item["unit_cost"]) < 0.01

    def test_recommendations_stay_within_budget(self, client):
        """Test that the recommended total never exceeds the budget."""
        for budget in [0, 50, 250, 1000, 2500, 100000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget + 0.01
            assert abs(data["total_cost"] - sum(i["line_total"] for i in data["items"])) < 0.01
            assert abs(data["remaining_budget"] - (budget - data["total_cost"])) < 0.01

    def test_zero_budget_recommends_nothing(self, client):
        """Test that a zero budget yields no items."""
        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert data["items"] == []
        assert data["total_cost"] == 0

    def test_max_budget_covers_every_gap(self, client):
        """Test that max_budget buys the full gap for every item with positive demand growth."""
        forecasts = client.get("/api/demand").json()
        expected_max = sum(gap(f) * f["unit_cost"] for f in forecasts)
        expected_skus = {f["item_sku"] for f in forecasts if gap(f) > 0}

        data = client.get("/api/restocking/recommendations?budget=0").json()
        assert abs(data["max_budget"] - expected_max) < 0.01

        data = client.get(f"/api/restocking/recommendations?budget={data['max_budget']}").json()
        assert {i["item_sku"] for i in data["items"]} == expected_skus

    def test_recommendations_quantity_is_demand_gap(self, client):
        """Test that each recommended quantity equals forecasted minus current demand."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        for item in data["items"]:
            assert item["quantity"] == gap(forecasts[item["item_sku"]])

    def test_recommendations_exclude_declining_demand(self, client):
        """Test that items whose forecast is below current demand are never recommended."""
        forecasts = client.get("/api/demand").json()
        no_gap = {f["item_sku"] for f in forecasts if gap(f) == 0}
        assert no_gap, "fixture data should contain at least one item without a gap"

        data = client.get("/api/restocking/recommendations?budget=100000").json()
        assert not no_gap & {i["item_sku"] for i in data["items"]}

    def test_recommendations_prioritize_increasing_trend(self, client):
        """Test that increasing-trend items are listed before all others."""
        data = client.get("/api/restocking/recommendations?budget=100000").json()
        trends = [i["trend"] for i in data["items"]]
        increasing = [t == "increasing" for t in trends]
        assert increasing == sorted(increasing, reverse=True)

    def test_recommendations_skip_items_that_do_not_fit(self, client):
        """Test that a too-expensive top item is skipped while cheaper ones still fit."""
        full = client.get("/api/restocking/recommendations?budget=100000").json()["items"]
        top, cheapest = full[0], min(full, key=lambda i: i["line_total"])
        assert cheapest["line_total"] < top["line_total"]

        budget = top["line_total"] - 0.01
        data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
        skus = [i["item_sku"] for i in data["items"]]
        assert top["item_sku"] not in skus
        assert cheapest["item_sku"] in skus

    def test_recommendations_require_budget(self, client):
        """Test that the budget parameter is required."""
        response = client.get("/api/restocking/recommendations")
        assert response.status_code == 422

    def test_recommendations_reject_negative_budget(self, client):
        """Test that a negative budget is rejected."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 422


class TestRestockingOrders:
    """Test suite for /api/restocking-orders."""

    def test_get_restocking_orders_initially_empty(self, client):
        """Test that no orders exist before any are submitted."""
        response = client.get("/api/restocking-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restocking_order(self, client):
        """Test submitting an order computes cost, lead time and delivery date."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        payload = {"items": [{"item_sku": "WDG-001", "quantity": 10},
                             {"item_sku": "CTL-330", "quantity": 2}]}

        response = client.post("/api/restocking-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["status"] == "Submitted"
        assert order["order_number"].startswith("RST-")
        expected_total = 10 * forecasts["WDG-001"]["unit_cost"] + 2 * forecasts["CTL-330"]["unit_cost"]
        assert abs(order["total_cost"] - expected_total) < 0.01
        assert order["lead_time_days"] == max(forecasts["WDG-001"]["lead_time_days"],
                                              forecasts["CTL-330"]["lead_time_days"])
        assert "T" in order["submitted_date"]
        assert order["expected_delivery"] > order["submitted_date"]

    def test_created_order_appears_in_list_newest_first(self, client):
        """Test that submitted orders are listed, most recent first."""
        first = client.post("/api/restocking-orders",
                            json={"items": [{"item_sku": "GSK-203", "quantity": 5}]}).json()
        second = client.post("/api/restocking-orders",
                             json={"items": [{"item_sku": "FLT-405", "quantity": 5}]}).json()

        data = client.get("/api/restocking-orders").json()
        assert [o["id"] for o in data] == [second["id"], first["id"]]

    def test_order_prices_come_from_server(self, client):
        """Test that a client cannot set its own unit cost."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        payload = {"items": [{"item_sku": "WDG-001", "quantity": 4, "unit_cost": 0.01}]}

        order = client.post("/api/restocking-orders", json=payload).json()
        assert order["items"][0]["unit_cost"] == forecasts["WDG-001"]["unit_cost"]

    def test_create_order_unknown_sku(self, client):
        """Test that an unknown SKU is rejected and nothing is stored."""
        response = client.post("/api/restocking-orders",
                               json={"items": [{"item_sku": "NOPE-999", "quantity": 1}]})
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()
        assert client.get("/api/restocking-orders").json() == []

    def test_create_order_over_budget(self, client):
        """Test that an order costing more than its stated budget is rejected."""
        response = client.post("/api/restocking-orders",
                               json={"items": [{"item_sku": "WDG-001", "quantity": 100}], "budget": 10})
        assert response.status_code == 400
        assert "exceeds budget" in response.json()["detail"].lower()

    def test_create_order_validation(self, client):
        """Test that empty orders and non-positive quantities are rejected."""
        assert client.post("/api/restocking-orders", json={"items": []}).status_code == 422
        assert client.post("/api/restocking-orders",
                           json={"items": [{"item_sku": "WDG-001", "quantity": 0}]}).status_code == 422

    def test_restocking_orders_not_mixed_into_orders(self, client):
        """Test that restocking orders do not alter the customer orders dataset."""
        before = len(client.get("/api/orders").json())
        client.post("/api/restocking-orders", json={"items": [{"item_sku": "GSK-203", "quantity": 5}]})
        assert len(client.get("/api/orders").json()) == before
