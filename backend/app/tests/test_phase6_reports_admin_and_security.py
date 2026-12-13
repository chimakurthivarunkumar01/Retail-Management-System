from decimal import Decimal
from fastapi.testclient import TestClient

from app.api.deps import (
    get_auth_service,
    get_catalog_service,
    get_operations_service,
    get_reports_service,
)
from app.core.security import create_access_token, hash_password
from app.main import app
from app.repositories.auth_repository import InMemoryAuthRepository, UserRecord
from app.repositories.catalog_repository import InMemoryCatalogRepository
from app.repositories.sales_repository import InMemorySalesRepository
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.operations_service import OperationsService
from app.services.reports_service import ReportsService


def _setup():
    auth_repo = InMemoryAuthRepository()
    catalog_repo = InMemoryCatalogRepository()
    sales_repo = InMemorySalesRepository()

    app.dependency_overrides[get_auth_service] = lambda: AuthService(auth_repo)
    app.dependency_overrides[get_catalog_service] = lambda: CatalogService(catalog_repo)
    app.dependency_overrides[get_operations_service] = lambda: OperationsService(
        catalog_repo, sales_repo
    )
    app.dependency_overrides[get_reports_service] = lambda: ReportsService(
        catalog_repo, sales_repo
    )
    return TestClient(app), auth_repo


def test_reports_csv_json_super_admin_guard_and_rate_limit_headers() -> None:
    client, auth_repo = _setup()
    try:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Report Owner",
                "email": "reports@freshmart.in",
                "password": "StrongPassword123!",
                "shop_name": "FreshMart Reports",
            },
        ).json()
        hdr = {"Authorization": f"Bearer {reg['access_token']}"}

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
        client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "RPT-B1",
                "qty_received": 15,
                "purchase_date": "2026-12-01",
                "expiry_date": "2026-12-12",
                "purchase_price": "14.00",
            },
        )
        client.post(
            "/api/billing/checkout?as_of_date=2026-12-04",
            headers=hdr,
            json={
                "items": [{"product_id": prod["id"], "quantity": 5}],
                "payments": [{"method": "cash", "amount": "100.00"}],
            },
        )

        # Verify all 6 report types in JSON and CSV
        for rtype in ("inventory", "expiry", "sales", "low_stock", "profit_loss", "stock_movement"):
            r_json = client.get(f"/api/reports/{rtype}?as_of_date=2026-12-04", headers=hdr)
            assert r_json.status_code == 200, r_json.text
            assert r_json.json()["row_count"] >= 1
            assert "X-RateLimit-Limit" in r_json.headers

            r_csv = client.get(
                f"/api/reports/{rtype}?export_format=csv&as_of_date=2026-12-04", headers=hdr
            )
            assert r_csv.status_code == 200
            assert "text/csv" in r_csv.headers["content-type"]

        # Shop Owner denied Super Admin overview
        forbidden_admin = client.get("/api/admin/overview", headers=hdr)
        assert forbidden_admin.status_code == 403

        # Seed Super Admin and verify controlled platform-only overview
        sa_id = "00000000-0000-0000-0000-000000000001"
        auth_repo.users[sa_id] = UserRecord(
            id=sa_id,
            full_name="Platform Super Admin",
            email="superadmin@smartretail.io",
            password_hash=hash_password("AdminPass123!"),
            role_name="super_admin",
            shop_id=None,
            shop_name=None,
            branch_id=None,
        )
        sa_token = create_access_token(subject=sa_id, role="super_admin", shop_id=None, branch_id=None)
        ok_admin = client.get(
            "/api/admin/overview", headers={"Authorization": f"Bearer {sa_token}"}
        )
        assert ok_admin.status_code == 200
        body = ok_admin.json()
        assert body["platform_metrics"]["total_registered_shops"] == 1
        assert "purchase_price" not in str(body)
    finally:
        app.dependency_overrides.clear()


def test_category_profit_loss_uses_only_category_revenue_and_excludes_tax() -> None:
    client, _ = _setup()
    try:
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Profit Owner",
                "email": "category-profit@freshmart.in",
                "password": "StrongPassword123!",
                "shop_name": "FreshMart Category Profit",
            },
        ).json()
        headers = {"Authorization": f"Bearer {reg['access_token']}"}
        first_category = client.post(
            "/api/categories", headers=headers, json={"name": "Chocolate"}
        ).json()
        second_category = client.post(
            "/api/categories", headers=headers, json={"name": "Dairy"}
        ).json()

        created_products = []
        for name, sku, category_id, cost, price in (
            ("Chocolate Bar", "PROFIT-CHOC", first_category["id"], "10.00", "20.00"),
            ("Milk Pack", "PROFIT-MILK", second_category["id"], "50.00", "100.00"),
        ):
            product = client.post(
                "/api/products",
                headers=headers,
                json={
                    "name": name,
                    "sku": sku,
                    "category_id": category_id,
                    "purchase_price": cost,
                    "selling_price": price,
                    "tax_rate": "10.00",
                },
            ).json()
            created_products.append(product)
            stock = client.post(
                "/api/batches/stock-in",
                headers=headers,
                json={
                    "product_id": product["id"],
                    "batch_number": f"{sku}-BATCH",
                    "qty_received": 5,
                    "purchase_date": "2026-12-05",
                    "purchase_price": cost,
                },
            )
            assert stock.status_code == 201, stock.text

        sale = client.post(
            "/api/billing/checkout",
            headers=headers,
            json={
                "items": [
                    {"product_id": product["id"], "quantity": 1}
                    for product in created_products
                ],
                "payments": [{"method": "cash", "amount": "132.00"}],
            },
        )
        assert sale.status_code == 201, sale.text

        report = client.get(
            f"/api/reports/profit_loss?category_id={first_category['id']}",
            headers=headers,
        )
        assert report.status_code == 200, report.text
        row = report.json()["rows"][0]
        assert Decimal(row["total_revenue"]) == Decimal("20.00")
        assert Decimal(row["cost_of_goods_sold"]) == Decimal("10.00")
        assert Decimal(row["estimated_gross_profit"]) == Decimal("10.00")
    finally:
        app.dependency_overrides.clear()
