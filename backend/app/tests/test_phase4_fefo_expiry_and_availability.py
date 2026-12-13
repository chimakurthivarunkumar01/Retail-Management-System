from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.deps import get_auth_service, get_catalog_service, get_operations_service
from app.main import app
from app.repositories.auth_repository import InMemoryAuthRepository
from app.repositories.catalog_repository import InMemoryCatalogRepository
from app.repositories.sales_repository import InMemorySalesRepository
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.operations_service import OperationsService


def _setup_client():
    auth_repo = InMemoryAuthRepository()
    catalog_repo = InMemoryCatalogRepository()
    sales_repo = InMemorySalesRepository()
    app.dependency_overrides[get_auth_service] = lambda: AuthService(auth_repo)
    app.dependency_overrides[get_catalog_service] = lambda: CatalogService(catalog_repo)
    app.dependency_overrides[get_operations_service] = lambda: OperationsService(
        catalog_repo, sales_repo
    )
    return TestClient(app)


def _register_and_hdr(client: TestClient, email: str = "pos@freshmart.in") -> dict:
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Store Owner",
            "email": email,
            "password": "StrongPassword123!",
            "shop_name": "FreshMart POS",
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_fefo_multi_batch_allocation_expired_blocking_and_returns() -> None:
    client = _setup_client()
    try:
        hdr = _register_and_hdr(client)

        prod = client.post(
            "/api/products",
            headers=hdr,
            json={
                "name": "Five Star Chocolate",
                "sku": "CHOC-5STAR",
                "purchase_price": "14.00",
                "selling_price": "20.00",
                "tax_rate": "5.00",
                "min_stock_threshold": 40,
                "aisle_location": "Aisle 2",
            },
        ).json()

        # Batch EXP (expired 2026-11-15) — must NEVER be sold
        client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "BATCH-EXPIRED",
                "qty_received": 25,
                "purchase_date": "2026-10-01",
                "expiry_date": "2026-11-15",
                "purchase_price": "14.00",
            },
        )
        # Batch A (30 units, expires 2026-12-10)
        client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "BATCH-A",
                "qty_received": 30,
                "purchase_date": "2026-11-20",
                "expiry_date": "2026-12-10",
                "purchase_price": "14.00",
            },
        )
        # Batch B (50 units, expires 2026-12-25)
        client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "BATCH-B",
                "qty_received": 50,
                "purchase_date": "2026-11-25",
                "expiry_date": "2026-12-25",
                "purchase_price": "14.50",
            },
        )

        # Attempt to sell 90 units on 2026-12-04 -> rejected (only 80 non-expired units exist!)
        blocked = client.post(
            "/api/billing/checkout?as_of_date=2026-12-04",
            headers=hdr,
            json={
                "items": [{"product_id": prod["id"], "quantity": 90}],
                "payments": [{"method": "cash", "amount": "2000.00"}],
            },
        )
        assert blocked.status_code == 400
        assert blocked.json()["error"]["code"] == "INSUFFICIENT_NON_EXPIRED_STOCK"

        # Sell 45 units on 2026-12-04 -> FEFO consumes 30 from BATCH-A + 15 from BATCH-B
        sale_resp = client.post(
            "/api/billing/checkout?as_of_date=2026-12-04",
            headers=hdr,
            json={
                "items": [{"product_id": prod["id"], "quantity": 45}],
                "payments": [{"method": "upi", "amount": "945.00", "reference_code": "UPI-9988"}],
            },
        )
        assert sale_resp.status_code == 201, sale_resp.text
        sale = sale_resp.json()
        assert len(sale["items"]) == 2
        assert sale["items"][0]["batch_number"] == "BATCH-A"
        assert sale["items"][0]["quantity"] == 30
        assert sale["items"][1]["batch_number"] == "BATCH-B"
        assert sale["items"][1]["quantity"] == 15
        # 35 left <= min_stock_threshold (40) -> low-stock alert triggered
        assert len(sale["low_stock_alerts"]) == 1
        assert "LOW STOCK" in sale["low_stock_alerts"][0]

        # Return 5 units from BATCH-B sale item -> restocks BATCH-B from 35 to 40
        ret = client.post(
            f"/api/sales/{sale['id']}/returns?as_of_date=2026-12-04",
            headers=hdr,
            json={
                "sale_item_id": sale["items"][1]["id"],
                "quantity": 5,
                "restock_batch": True,
                "reason": "Customer overbought",
            },
        )
        assert ret.status_code == 201, ret.text
        assert ret.json()["restock_batch"] is True

        batches = {b["batch_number"]: b for b in client.get("/api/batches", headers=hdr).json()}
        assert batches["BATCH-EXPIRED"]["status"] == "expired"
        assert batches["BATCH-A"]["qty_remaining"] == 0
        assert batches["BATCH-A"]["status"] == "depleted"
        assert batches["BATCH-B"]["qty_remaining"] == 40

        duplicate_lines = client.post(
            "/api/billing/checkout?as_of_date=2026-12-04",
            headers=hdr,
            json={
                "items": [
                    {"product_id": prod["id"], "quantity": 25},
                    {"product_id": prod["id"], "quantity": 25},
                ],
                "payments": [{"method": "cash", "amount": "1000.00"}],
            },
        )
        assert duplicate_lines.status_code == 400
        assert duplicate_lines.json()["error"]["code"] == "INSUFFICIENT_NON_EXPIRED_STOCK"
        refreshed_batches = {b["batch_number"]: b for b in client.get("/api/batches", headers=hdr).json()}
        assert refreshed_batches["BATCH-B"]["qty_remaining"] == 40
    finally:
        app.dependency_overrides.clear()


def test_out_of_stock_search_includes_customer_safe_category_alternatives() -> None:
    client = _setup_client()
    try:
        hdr = _register_and_hdr(client, email="alternatives@freshmart.in")
        category = client.post("/api/categories", headers=hdr, json={"name": "Chocolates"}).json()
        missing = client.post(
            "/api/products",
            headers=hdr,
            json={
                "name": "Five Star Chocolate",
                "sku": "ALT-5STAR",
                "category_id": category["id"],
                "purchase_price": "14.00",
                "selling_price": "20.00",
            },
        ).json()
        alternative = client.post(
            "/api/products",
            headers=hdr,
            json={
                "name": "Munch Chocolate",
                "sku": "ALT-MUNCH",
                "category_id": category["id"],
                "purchase_price": "10.00",
                "selling_price": "16.00",
            },
        ).json()
        client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": alternative["id"],
                "batch_number": "ALT-MUNCH-1",
                "qty_received": 12,
                "purchase_date": "2026-12-05",
                "purchase_price": "10.00",
            },
        )

        response = client.get(
            "/api/customers/availability?q=Five%20Star",
            headers=hdr,
        )
        assert response.status_code == 200, response.text
        item = response.json()[0]
        assert item["product_id"] == missing["id"]
        assert item["availability_status"] == "out_of_stock"
        assert [row["product_id"] for row in item["alternatives"]] == [alternative["id"]]
        assert item["alternatives"][0]["available_quantity"] == 12
        assert "purchase_price" not in item["alternatives"][0]
    finally:
        app.dependency_overrides.clear()


def test_expiry_summary_and_customer_availability_privacy() -> None:
    client = _setup_client()
    try:
        hdr = _register_and_hdr(client, email="expiry@freshmart.in")
        prod = client.post(
            "/api/products",
            headers=hdr,
            json={
                "name": "Amul Paneer 200g",
                "sku": "DAIRY-PANEER",
                "purchase_price": "75.00",
                "selling_price": "95.00",
                "min_stock_threshold": 15,
                "aisle_location": "Chiller 1",
            },
        ).json()

        # 10 expired units (loss = ₹750.00) + 10 units expiring in 3 days (at-risk = ₹750.00)
        client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "PAN-EXP",
                "qty_received": 10,
                "purchase_date": "2026-11-10",
                "expiry_date": "2026-12-01",
                "purchase_price": "75.00",
            },
        )
        client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "PAN-3D",
                "qty_received": 10,
                "purchase_date": "2026-12-01",
                "expiry_date": "2026-12-07",
                "purchase_price": "75.00",
            },
        )

        exp = client.get("/api/expiry/summary?as_of_date=2026-12-04", headers=hdr)
        assert exp.status_code == 200, exp.text
        data = exp.json()
        assert data["expired_batches_count"] == 1
        assert data["expiring_soon_batches_count"] == 1
        assert Decimal(str(data["expired_financial_loss"])) == Decimal("750.00")
        assert Decimal(str(data["at_risk_30d_value"])) == Decimal("750.00")

        # Customer availability search: 10 sellable units (expired 10 excluded), low_stock, NO private fields
        avail = client.get("/api/customers/availability?q=Paneer&as_of_date=2026-12-04", headers=hdr)
        assert avail.status_code == 200
        items = avail.json()
        assert len(items) == 1
        item = items[0]
        assert item["available_quantity"] == 10
        assert item["availability_status"] == "low_stock"
        assert "purchase_price" not in item
        assert "default_supplier_id" not in item
    finally:
        app.dependency_overrides.clear()


def test_customer_requests_are_persisted_and_isolated_by_shop() -> None:
    client = _setup_client()
    try:
        first_shop = _register_and_hdr(client, email="requests@freshmart.in")
        second_shop = _register_and_hdr(client, email="other@freshmart.in")

        created = client.post(
            "/api/customer-requests",
            headers=first_shop,
            json={"product_name": "  Five Star Chocolate  "},
        )
        assert created.status_code == 201, created.text
        request = created.json()
        assert request["product_name"] == "Five Star Chocolate"
        assert request["shop_id"]

        first_list = client.get("/api/customer-requests", headers=first_shop)
        assert first_list.status_code == 200
        assert [row["id"] for row in first_list.json()] == [request["id"]]

        second_list = client.get("/api/customer-requests", headers=second_shop)
        assert second_list.status_code == 200
        assert second_list.json() == []
    finally:
        app.dependency_overrides.clear()
