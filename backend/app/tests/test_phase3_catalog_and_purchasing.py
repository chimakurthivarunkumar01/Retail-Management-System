from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.deps import get_auth_service, get_catalog_service
from app.main import app
from app.repositories.auth_repository import InMemoryAuthRepository
from app.repositories.catalog_repository import InMemoryCatalogRepository
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService


def _setup_client():
    auth_repo = InMemoryAuthRepository()
    catalog_repo = InMemoryCatalogRepository()
    app.dependency_overrides[get_auth_service] = lambda: AuthService(auth_repo)
    app.dependency_overrides[get_catalog_service] = lambda: CatalogService(catalog_repo)
    return TestClient(app)


def _register_owner(client: TestClient, email: str, shop_name: str) -> str:
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Shop Owner",
            "email": email,
            "password": "StrongPassword123!",
            "shop_name": shop_name,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()["access_token"]


def test_product_crud_price_history_csv_and_isolation() -> None:
    client = _setup_client()
    try:
        token_a = _register_owner(client, "ownerA@mart.in", "Mart A")
        token_b = _register_owner(client, "ownerB@mart.in", "Mart B")
        hdr_a = {"Authorization": f"Bearer {token_a}"}
        hdr_b = {"Authorization": f"Bearer {token_b}"}

        # Category creation
        cat = client.post("/api/categories", headers=hdr_a, json={"name": "Chocolates"})
        assert cat.status_code == 201
        cat_id = cat.json()["id"]

        # Create product
        prod = client.post(
            "/api/products",
            headers=hdr_a,
            json={
                "name": "Five Star Chocolate",
                "sku": "CHOC-5STAR",
                "barcode": "8901233001122",
                "category_id": cat_id,
                "purchase_price": "14.50",
                "selling_price": "20.00",
                "min_stock_threshold": 20,
                "aisle_location": "Aisle 2 - Shelf B",
            },
        )
        assert prod.status_code == 201, prod.text
        prod_id = prod.json()["id"]

        # Duplicate SKU rejected
        dup = client.post(
            "/api/products",
            headers=hdr_a,
            json={
                "name": "Duplicate Five Star",
                "sku": "choc-5star",
                "purchase_price": "15.00",
                "selling_price": "20.00",
            },
        )
        assert dup.status_code == 409

        # Barcode lookup
        bc = client.get("/api/products/barcode/8901233001122", headers=hdr_a)
        assert bc.status_code == 200
        assert bc.json()["name"] == "Five Star Chocolate"

        # Price update logs price history
        upd = client.patch(
            f"/api/products/{prod_id}",
            headers=hdr_a,
            json={"selling_price": "22.00", "price_change_reason": "MRP revision"},
        )
        assert upd.status_code == 200
        hist = client.get(f"/api/products/{prod_id}/price-history", headers=hdr_a)
        assert hist.status_code == 200
        assert len(hist.json()) == 1
        assert Decimal(str(hist.json()[0]["new_selling_price"])) == Decimal("22.00")

        # Multi-shop isolation: Shop B sees 0 products
        assert client.get("/api/products", headers=hdr_b).json() == []

        # CSV import & export
        csv_payload = (
            "name,sku,barcode,purchase_price,selling_price,unit,min_stock_threshold\n"
            "Amul Gold Milk 1L,DAIRY-AMUL-1L,8901262010016,58.00,66.00,pack,15\n"
            "Duplicate Row,CHOC-5STAR,,14.50,20.00,pcs,10\n"
        )
        imp = client.post(
            "/api/products/import-csv",
            headers={**hdr_a, "Content-Type": "text/plain"},
            content=csv_payload,
        )
        assert imp.status_code == 200
        assert imp.json()["imported_count"] == 1
        assert imp.json()["skipped_count"] == 1

        exp = client.get("/api/products/export-csv", headers=hdr_a)
        assert exp.status_code == 200
        assert "DAIRY-AMUL-1L" in exp.text
    finally:
        app.dependency_overrides.clear()


def test_partial_po_receiving_creates_independent_fefo_batches_and_prevents_negative_stock() -> None:
    client = _setup_client()
    try:
        token = _register_owner(client, "ops@freshmart.in", "FreshMart")
        hdr = {"Authorization": f"Bearer {token}"}

        prod = client.post(
            "/api/products",
            headers=hdr,
            json={
                "name": "Five Star Chocolate",
                "sku": "CHOC-5STAR",
                "purchase_price": "14.00",
                "selling_price": "20.00",
                "min_stock_threshold": 20,
            },
        ).json()
        sup = client.post(
            "/api/suppliers",
            headers=hdr,
            json={"name": "Mondelez Dist", "company_name": "Metro Distributors", "lead_time_days": 2},
        ).json()

        # Create Purchase Order for 150 units
        po = client.post(
            "/api/purchases",
            headers=hdr,
            json={
                "supplier_id": sup["id"],
                "po_number": "PO-2026-001",
                "order_date": "2026-12-01",
                "items": [{"product_id": prod["id"], "qty_ordered": 150, "unit_cost": "14.00"}],
            },
        )
        assert po.status_code == 201, po.text
        po_data = po.json()
        po_item_id = po_data["items"][0]["id"]

        # Partial receive #1: Batch B (100 units, expiry 2026-12-25)
        rec1 = client.post(
            f"/api/purchases/{po_data['id']}/receive",
            headers=hdr,
            json={
                "received_date": "2026-12-02",
                "items": [
                    {
                        "purchase_item_id": po_item_id,
                        "qty_received": 100,
                        "batch_number": "BATCH-B",
                        "expiry_date": "2026-12-25",
                    }
                ],
            },
        )
        assert rec1.status_code == 200
        assert rec1.json()["purchase_order"]["status"] == "partially_received"

        # Partial receive #2: Batch A (50 units, earlier expiry 2026-12-10)
        rec2 = client.post(
            f"/api/purchases/{po_data['id']}/receive",
            headers=hdr,
            json={
                "received_date": "2026-12-03",
                "items": [
                    {
                        "purchase_item_id": po_item_id,
                        "qty_received": 50,
                        "batch_number": "BATCH-A",
                        "expiry_date": "2026-12-10",
                    }
                ],
            },
        )
        assert rec2.status_code == 200
        assert rec2.json()["purchase_order"]["status"] == "received"

        # Verify batches are independent and sorted in FEFO order (earliest expiry first)
        batches = client.get(f"/api/batches?product_id={prod['id']}", headers=hdr).json()
        assert len(batches) == 2
        assert batches[0]["batch_number"] == "BATCH-A"
        assert batches[0]["expiry_date"] == "2026-12-10"
        assert batches[1]["batch_number"] == "BATCH-B"
        assert batches[1]["expiry_date"] == "2026-12-25"

        # Negative inventory adjustment blocked
        bad_adj = client.post(
            "/api/inventory/adjust",
            headers=hdr,
            json={
                "stock_batch_id": batches[0]["id"],
                "qty_delta": -60,
                "tx_type": "damaged",
                "notes": "Over-deduction test",
            },
        )
        assert bad_adj.status_code == 400

        # Valid damaged write-off succeeds and writes ledger entry
        good_adj = client.post(
            "/api/inventory/adjust",
            headers=hdr,
            json={
                "stock_batch_id": batches[0]["id"],
                "qty_delta": -5,
                "tx_type": "damaged",
                "notes": "5 melted packs removed",
            },
        )
        assert good_adj.status_code == 200
        assert good_adj.json()["qty_remaining"] == 45

        txs = client.get(f"/api/inventory/transactions?product_id={prod['id']}", headers=hdr).json()
        assert len(txs) == 3  # 2 stock_in + 1 damaged
    finally:
        app.dependency_overrides.clear()
