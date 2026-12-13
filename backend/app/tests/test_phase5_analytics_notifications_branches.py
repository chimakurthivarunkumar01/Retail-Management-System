from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.deps import (
    get_auth_service,
    get_catalog_service,
    get_intelligence_service,
    get_operations_service,
)
from app.main import app
from app.repositories.auth_repository import InMemoryAuthRepository
from app.repositories.catalog_repository import InMemoryCatalogRepository
from app.repositories.intelligence_repository import InMemoryIntelligenceRepository
from app.repositories.sales_repository import InMemorySalesRepository
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.intelligence_service import IntelligenceService
from app.services.operations_service import OperationsService


def _setup_client():
    auth_repo = InMemoryAuthRepository()
    catalog_repo = InMemoryCatalogRepository()
    sales_repo = InMemorySalesRepository()
    intel_repo = InMemoryIntelligenceRepository(auth_repo=auth_repo)

    app.dependency_overrides[get_auth_service] = lambda: AuthService(auth_repo)
    app.dependency_overrides[get_catalog_service] = lambda: CatalogService(catalog_repo)
    app.dependency_overrides[get_operations_service] = lambda: OperationsService(
        catalog_repo, sales_repo
    )
    app.dependency_overrides[get_intelligence_service] = lambda: IntelligenceService(
        catalog_repo, sales_repo, intel_repo
    )
    return TestClient(app)


def test_dashboard_reorder_notifications_and_branch_transfer() -> None:
    client = _setup_client()
    try:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Retail Owner",
                "email": "intel@freshmart.in",
                "password": "StrongPassword123!",
                "shop_name": "FreshMart Intelligence",
                "branch_name": "Main Branch",
            },
        ).json()
        hdr = {"Authorization": f"Bearer {reg['access_token']}"}

        # Add product + stock batch + checkout to generate real analytics
        prod = client.post(
            "/api/products",
            headers=hdr,
            json={
                "name": "Five Star Chocolate",
                "sku": "CHOC-5STAR",
                "purchase_price": "14.00",
                "selling_price": "20.00",
                "min_stock_threshold": 30,
                "max_stock_threshold": 150,
            },
        ).json()

        batch = client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "BATCH-DEC",
                "qty_received": 50,
                "purchase_date": "2026-12-01",
                "expiry_date": "2026-12-10",
                "purchase_price": "14.00",
            },
        ).json()

        # Sell 30 units -> 20 remaining (below min 30), gross profit = 30 * (20 - 14) = ₹180.00
        sale = client.post(
            "/api/billing/checkout?as_of_date=2026-12-04",
            headers=hdr,
            json={
                "items": [{"product_id": prod["id"], "quantity": 30}],
                "payments": [{"method": "upi", "amount": "600.00"}],
            },
        )
        assert sale.status_code == 201, sale.text

        # 1. Dashboard KPIs grounded in real data
        dash = client.get("/api/analytics/dashboard?as_of_date=2026-12-04", headers=hdr)
        assert dash.status_code == 200, dash.text
        d = dash.json()
        assert d["total_products"] == 1
        assert d["total_stock_quantity"] == 20
        assert d["low_stock_count"] == 1
        assert d["expiring_soon_count"] == 1
        assert Decimal(str(d["estimated_gross_profit"])) == Decimal("180.00")
        assert len(d["business_insights"]) >= 1

        # 2. Deterministic reorder recommendation
        recs = client.get("/api/alerts/reorder-recommendations?as_of_date=2026-12-04", headers=hdr)
        assert recs.status_code == 200
        r_list = recs.json()
        assert len(r_list) == 1
        assert r_list[0]["sku"] == "CHOC-5STAR"
        assert r_list[0]["recommended_order_qty"] > 0

        # 3. Deduplicated notification scan (first scan creates alerts; second scan skips all duplicates)
        scan1 = client.post("/api/notifications/scan?as_of_date=2026-12-04", headers=hdr).json()
        assert scan1["created_count"] == 2  # 1 expiry_warning + 1 low_stock
        assert scan1["skipped_duplicates"] == 0

        scan2 = client.post("/api/notifications/scan?as_of_date=2026-12-04", headers=hdr).json()
        assert scan2["created_count"] == 0
        assert scan2["skipped_duplicates"] == 2

        notifs = client.get("/api/notifications?unread_only=true", headers=hdr).json()
        assert len(notifs) == 2
        assert client.post("/api/notifications/mark-all-read", headers=hdr).json()["updated_count"] == 2

        # 4. Multi-branch creation & inter-branch FEFO transfer preserving expiry_date
        br2 = client.post(
            "/api/branches",
            headers=hdr,
            json={"name": "Jubilee Hills Branch", "code": "JH-02", "address": "Road No 36"},
        )
        assert br2.status_code == 201, br2.text
        br2_id = br2.json()["id"]

        trf = client.post(
            "/api/branches/transfer",
            headers=hdr,
            json={
                "source_batch_id": batch["id"],
                "target_branch_id": br2_id,
                "quantity": 8,
                "notes": "Rebalance stock to Jubilee Hills",
            },
        )
        assert trf.status_code == 200, trf.text
        trf_data = trf.json()
        assert trf_data["source_batch_remaining"] == 12
        assert trf_data["preserved_expiry_date"] == "2026-12-10"

        # Branch comparison shows both branches accurately
        cmp = client.get("/api/branches/comparison", headers=hdr)
        assert cmp.status_code == 200
        by_code = {b["branch_code"]: b for b in cmp.json()}
        assert by_code["MAIN"]["active_stock_units"] == 12
        assert by_code["JH-02"]["active_stock_units"] == 8
    finally:
        app.dependency_overrides.clear()


def test_notification_scan_alerts_per_branch_instead_of_combining_stock() -> None:
    client = _setup_client()
    try:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Branch Owner",
                "email": "branch-alerts@freshmart.in",
                "password": "StrongPassword123!",
                "shop_name": "FreshMart Branch Alerts",
                "branch_name": "Main Branch",
            },
        ).json()
        headers = {"Authorization": f"Bearer {reg['access_token']}"}
        product = client.post(
            "/api/products",
            headers=headers,
            json={
                "name": "Branch Stock Chocolate",
                "sku": "BRANCH-CHOC",
                "purchase_price": "10.00",
                "selling_price": "15.00",
                "min_stock_threshold": 3,
            },
        ).json()
        client.post(
            "/api/batches/stock-in",
            headers=headers,
            json={
                "product_id": product["id"],
                "batch_number": "MAIN-CHOC",
                "qty_received": 10,
                "purchase_date": "2026-12-05",
                "purchase_price": "10.00",
            },
        )
        empty_branch = client.post(
            "/api/branches",
            headers=headers,
            json={"name": "Downtown Branch", "code": "DT-02"},
        )
        assert empty_branch.status_code == 201, empty_branch.text

        scan = client.post(
            "/api/notifications/scan?as_of_date=2026-12-05",
            headers=headers,
        )
        assert scan.status_code == 200, scan.text
        notifications = client.get("/api/notifications", headers=headers).json()
        out_of_stock = [row for row in notifications if row["notification_type"] == "out_of_stock"]
        assert len(out_of_stock) == 1
        assert out_of_stock[0]["branch_id"] == empty_branch.json()["id"]
        assert "Downtown Branch" in out_of_stock[0]["title"]
    finally:
        app.dependency_overrides.clear()
