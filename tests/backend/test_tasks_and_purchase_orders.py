"""
Tests for task and purchase order API endpoints.
"""
import pytest

import main


@pytest.fixture(autouse=True)
def reset_state():
    """Tasks and purchase orders live in module-level lists; restore them so tests stay independent."""
    saved_pos = list(main.purchase_orders)
    main.tasks.clear()
    main.task_sequence = 0
    yield
    main.tasks.clear()
    main.task_sequence = 0
    main.purchase_orders[:] = saved_pos


def new_task(client, **overrides):
    payload = {"title": "Check stock", "priority": "high", "dueDate": "2025-12-01", **overrides}
    response = client.post("/api/tasks", json=payload)
    assert response.status_code == 201
    return response.json()


def po_payload(backlog_item_id, **overrides):
    return {
        "backlog_item_id": backlog_item_id,
        "supplier_name": "Acme Parts",
        "quantity": 350,
        "unit_cost": 6.2,
        "expected_delivery_date": "2025-12-20",
        **overrides,
    }


class TestTaskEndpoints:
    """Test suite for /api/tasks."""

    def test_get_all_tasks_empty(self, client):
        """Test that no tasks exist before any are created."""
        response = client.get("/api/tasks")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_task(self, client):
        """Test creating a task returns it as pending with a prefixed ID."""
        task = new_task(client)
        assert task["id"].startswith("task-")
        assert task["title"] == "Check stock"
        assert task["priority"] == "high"
        assert task["dueDate"] == "2025-12-01"
        assert task["status"] == "pending"

    def test_get_tasks_newest_first(self, client):
        """Test that created tasks are listed newest first."""
        first = new_task(client, title="First")
        second = new_task(client, title="Second")
        ids = [t["id"] for t in client.get("/api/tasks").json()]
        assert ids == [second["id"], first["id"]]

    def test_create_task_invalid_priority(self, client):
        """Test that an unknown priority is rejected."""
        response = client.post("/api/tasks", json={"title": "x", "priority": "urgent", "dueDate": "2025-12-01"})
        assert response.status_code == 422

    def test_create_task_empty_title(self, client):
        """Test that an empty title is rejected."""
        response = client.post("/api/tasks", json={"title": "", "dueDate": "2025-12-01"})
        assert response.status_code == 422

    def test_toggle_task(self, client):
        """Test toggling a task to completed and back."""
        task = new_task(client)
        response = client.patch(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"
        assert client.patch(f"/api/tasks/{task['id']}").json()["status"] == "pending"

    def test_delete_task(self, client):
        """Test deleting a task removes it."""
        task = new_task(client)
        response = client.delete(f"/api/tasks/{task['id']}")
        assert response.status_code == 200
        assert response.json()["id"] == task["id"]
        assert client.get("/api/tasks").json() == []

    def test_nonexistent_task(self, client):
        """Test that toggling or deleting an unknown task returns 404."""
        for response in (client.patch("/api/tasks/task-999"), client.delete("/api/tasks/task-999")):
            assert response.status_code == 404
            assert "not found" in response.json()["detail"].lower()


class TestPurchaseOrderEndpoints:
    """Test suite for /api/purchase-orders and the backlog's PO fields."""

    def test_backlog_purchase_order_fields(self, client):
        """Test that backlog items expose has_purchase_order and purchase_order_id."""
        data = client.get("/api/backlog").json()
        assert len(data) > 0
        for item in data:
            assert "has_purchase_order" in item
            assert "purchase_order_id" in item
            assert item["has_purchase_order"] == (item["purchase_order_id"] is not None)

    def test_create_purchase_order(self, client):
        """Test creating a PO for a backlog item."""
        backlog_id = client.get("/api/backlog").json()[0]["id"]
        response = client.post("/api/purchase-orders", json=po_payload(backlog_id, notes="rush"))
        assert response.status_code == 201

        po = response.json()
        assert po["id"].startswith("PO-")
        assert po["backlog_item_id"] == backlog_id
        assert po["supplier_name"] == "Acme Parts"
        assert po["quantity"] == 350
        assert abs(po["unit_cost"] - 6.2) < 0.01
        assert po["status"] == "Pending"
        assert "T" in po["created_date"]
        assert po["notes"] == "rush"

    def test_get_purchase_order_by_backlog_item(self, client):
        """Test fetching a created PO by its backlog item, and that the backlog links to it."""
        backlog_id = client.get("/api/backlog").json()[0]["id"]
        created = client.post("/api/purchase-orders", json=po_payload(backlog_id)).json()

        response = client.get(f"/api/purchase-orders/{backlog_id}")
        assert response.status_code == 200
        assert response.json()["id"] == created["id"]

        item = next(b for b in client.get("/api/backlog").json() if b["id"] == backlog_id)
        assert item["has_purchase_order"] is True
        assert item["purchase_order_id"] == created["id"]

    def test_get_nonexistent_purchase_order(self, client):
        """Test that a backlog item without a PO returns 404."""
        response = client.get("/api/purchase-orders/nonexistent-999")
        assert response.status_code == 404
        assert "detail" in response.json()

    def test_create_purchase_order_unknown_backlog_item(self, client):
        """Test that a PO for an unknown backlog item returns 404."""
        response = client.post("/api/purchase-orders", json=po_payload("nonexistent-999"))
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_create_duplicate_purchase_order(self, client):
        """Test that a second PO for the same backlog item is rejected."""
        backlog_id = client.get("/api/backlog").json()[0]["id"]
        assert client.post("/api/purchase-orders", json=po_payload(backlog_id)).status_code == 201
        response = client.post("/api/purchase-orders", json=po_payload(backlog_id))
        assert response.status_code == 400
