import uuid
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Base
from app.models.tenancy import Role, User
from app.models.inventory import InventoryTransaction, StockBatch
from app.models.sales import Sale
from app.repositories.auth_repository import SQLAlchemyAuthRepository
from app.repositories.sales_repository import SQLAlchemySalesRepository
from app.repositories.sqlalchemy_catalog_repository import SQLAlchemyCatalogRepository
from app.services.operations_service import OperationsService
from app.schemas.operations import CartItemInput, CheckoutRequest, PaymentInput


def _setup_sqlite_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app), TestingSessionLocal


def test_sqlalchemy_end_to_end_shops_customers_exports_and_super_admin() -> None:
    client, SessionMaker = _setup_sqlite_client()
    try:
        # 1. Register owner via SQLAlchemy repositories
        reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "Aarav Sharma",
                "email": "aarav@freshmart-sq.in",
                "password": "StrongPassword123!",
                "shop_name": "FreshMart SQL",
                "branch_name": "Main Hub",
            },
        )
        assert reg.status_code == 201, reg.text
        token = reg.json()["access_token"]
        hdr = {"Authorization": f"Bearer {token}"}

        # Shop profile & update
        shop_res = client.get("/api/shops/current", headers=hdr)
        assert shop_res.status_code == 200
        shop_slug = shop_res.json()["slug"]
        upd_shop = client.patch(
            "/api/shops/current",
            headers=hdr,
            json={"phone": "+91-9000000001", "address": "100 Jubilee Hills"},
        )
        assert upd_shop.status_code == 200
        assert upd_shop.json()["phone"] == "+91-9000000001"

        # Profile update & session management
        me_upd = client.patch("/api/auth/me", headers=hdr, json={"full_name": "Aarav S."})
        assert me_upd.status_code == 200
        assert me_upd.json()["full_name"] == "Aarav S."

        sessions = client.get("/api/auth/sessions", headers=hdr)
        assert sessions.status_code == 200
        assert len(sessions.json()) >= 1

        # Create & update staff user
        staff = client.post(
            "/api/users",
            headers=hdr,
            json={
                "full_name": "Billing Clerk",
                "email": "clerk@freshmart-sq.in",
                "password": "ClerkPassword123!",
                "role_name": "billing_staff",
            },
        )
        assert staff.status_code == 201
        staff_id = staff.json()["id"]
        staff_upd = client.patch(
            f"/api/users/{staff_id}",
            headers=hdr,
            json={"role_name": "inventory_staff", "is_active": True},
        )
        assert staff_upd.status_code == 200
        assert staff_upd.json()["role"] == "inventory_staff"

        # Category, Supplier (create + update + compare), Product
        cat = client.post("/api/categories", headers=hdr, json={"name": "Chocolates"}).json()
        sup = client.post(
            "/api/suppliers",
            headers=hdr,
            json={"name": "Metro Supply", "company_name": "Metro Corp", "lead_time_days": 2},
        ).json()
        sup_upd = client.patch(
            f"/api/suppliers/{sup['id']}",
            headers=hdr,
            json={"lead_time_days": 4, "email": "orders@metro.in"},
        )
        assert sup_upd.status_code == 200
        assert sup_upd.json()["lead_time_days"] == 4

        prod = client.post(
            "/api/products",
            headers=hdr,
            json={
                "name": "Five Star Chocolate",
                "sku": "CHOC-5STAR-SQ",
                "barcode": "8901233999111",
                "category_id": cat["id"],
                "default_supplier_id": sup["id"],
                "purchase_price": "14.00",
                "selling_price": "20.00",
                "tax_rate": "5.00",
                "min_stock_threshold": 15,
                "max_stock_threshold": 40,
                "aisle_location": "Aisle 1",
            },
        ).json()

        # Stock-in & duplicate batch rejection (409)
        today = date.today()
        b1 = client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "supplier_id": sup["id"],
                "batch_number": "SQ-BATCH-1",
                "qty_received": 50,
                "purchase_date": today.isoformat(),
                "expiry_date": (today + timedelta(days=12)).isoformat(),
                "purchase_price": "14.00",
            },
        )
        assert b1.status_code == 201
        dup_b = client.post(
            "/api/batches/stock-in",
            headers=hdr,
            json={
                "product_id": prod["id"],
                "batch_number": "SQ-BATCH-1",
                "qty_received": 10,
                "purchase_date": today.isoformat(),
                "purchase_price": "14.00",
            },
        )
        assert dup_b.status_code == 409

        # Damaged stock adjustment
        adj = client.post(
            "/api/inventory/adjust",
            headers=hdr,
            json={
                "stock_batch_id": b1.json()["id"],
                "qty_delta": -2,
                "tx_type": "damaged",
                "notes": "Crushed wrapper during handling",
            },
        )
        assert adj.status_code == 200

        # Customer create & POS sale + PDF invoice
        cust = client.post(
            "/api/customers",
            headers=hdr,
            json={"full_name": "Priya Verma", "phone": "+91-9999988888"},
        )
        assert cust.status_code == 201

        sale = client.post(
            "/api/billing/checkout",
            headers=hdr,
            json={
                "customer_id": cust.json()["id"],
                "items": [{"product_id": prod["id"], "quantity": 5}],
                "payments": [{"method": "upi", "amount": "105.00"}],
            },
        )
        assert sale.status_code == 201, sale.text
        sale_id = sale.json()["id"]

        pdf_inv = client.get(f"/api/sales/{sale_id}/invoice-pdf", headers=hdr)
        assert pdf_inv.status_code == 200
        assert pdf_inv.headers["content-type"] == "application/pdf"
        assert pdf_inv.content.startswith(b"%PDF-1.4")

        # Public customer-safe availability lookup (no auth, no sensitive fields)
        pub = client.get(f"/api/customers/public/{shop_slug}/availability?q=Five")
        assert pub.status_code == 200
        pub_body = pub.json()
        assert pub_body["shop_name"] == "FreshMart SQL"
        assert len(pub_body["items"]) == 1
        assert pub_body["items"][0]["available_quantity"] == 43
        assert "purchase_price" not in str(pub_body)

        # Customer requests persist through the production SQLAlchemy repository.
        logged_request = client.post(
            "/api/customer-requests",
            headers=hdr,
            json={"product_name": "Seasonal Gift Box"},
        )
        assert logged_request.status_code == 201, logged_request.text
        request_history = client.get("/api/customer-requests", headers=hdr)
        assert request_history.status_code == 200
        assert request_history.json()[0]["id"] == logged_request.json()["id"]
        assert request_history.json()[0]["product_name"] == "Seasonal Gift Box"

        # Dashboard enriched charts + Notification scan (15d bucket) & preferences
        dash = client.get(
            f"/api/analytics/dashboard?start_date={(today - timedelta(days=7)).isoformat()}&end_date={today.isoformat()}",
            headers=hdr,
        )
        assert dash.status_code == 200
        d = dash.json()
        assert len(d["category_distribution"]) >= 1
        assert len(d["stock_status_breakdown"]) == 3
        assert len(d["expiry_status_breakdown"]) == 3
        assert Decimal(str(d["damaged_stock_loss"])) == Decimal("28.00")
        assert len(d["excessive_inventory"]) == 1  # 43 > max_stock_threshold 40
        assert len(d["priority_selling_batches"]) == 1  # 12 days left <= 15

        scan = client.post("/api/notifications/scan", headers=hdr)
        assert scan.status_code == 200
        assert scan.json()["created_count"] >= 1

        prefs = client.put(
            "/api/notifications/preferences",
            headers=hdr,
            json={
                "preferences": [
                    {
                        "notification_type": "expiry_warning",
                        "in_app_enabled": True,
                        "email_enabled": False,
                        "whatsapp_enabled": True,
                    }
                ]
            },
        )
        assert prefs.status_code == 200

        # Supplier comparison & Demand forecast + Product XLSX
        sup_cmp = client.get("/api/suppliers/comparison", headers=hdr)
        assert sup_cmp.status_code == 200
        assert sup_cmp.json()[0]["supplied_products_count"] == 1

        fc = client.get("/api/analytics/forecast", headers=hdr)
        assert fc.status_code == 200
        assert fc.json()["items"][0]["sku"] == "CHOC-5STAR-SQ"

        pxlsx = client.get("/api/products/export-xlsx", headers=hdr)
        assert pxlsx.status_code == 200
        assert pxlsx.content.startswith(b"PK")

        # All 9 reports in JSON, CSV, XLSX, PDF
        for rtype in (
            "inventory",
            "expiry",
            "sales",
            "purchase",
            "supplier",
            "low_stock",
            "profit_loss",
            "damaged_stock",
            "stock_movement",
        ):
            r_json = client.get(f"/api/reports/{rtype}", headers=hdr)
            assert r_json.status_code == 200, f"{rtype}: {r_json.text}"

        r_xlsx = client.get("/api/reports/inventory?export_format=xlsx", headers=hdr)
        assert r_xlsx.status_code == 200
        assert r_xlsx.content.startswith(b"PK")

        r_pdf = client.get("/api/reports/inventory?export_format=pdf", headers=hdr)
        assert r_pdf.status_code == 200
        assert r_pdf.content.startswith(b"%PDF-1.4")

        # Super Admin against real SQLAlchemy DB
        db = SessionMaker()
        try:
            sa_role = db.query(Role).filter(Role.name == "super_admin").first()
            if not sa_role:
                sa_role = Role(name="super_admin", description="Super Admin")
                db.add(sa_role)
                db.flush()
            sa_user = User(
                id=uuid.uuid4(),
                role_id=sa_role.id,
                full_name="Platform Admin",
                email="sa@smartretail.io",
                password_hash=hash_password("SuperAdmin123!"),
                is_active=True,
            )
            db.add(sa_user)
            db.commit()
            sa_id = str(sa_user.id)
        finally:
            db.close()

        sa_token = create_access_token(subject=sa_id, role="super_admin", shop_id=None, branch_id=None)
        sa_hdr = {"Authorization": f"Bearer {sa_token}"}

        ov = client.get("/api/admin/overview", headers=sa_hdr)
        assert ov.status_code == 200
        assert ov.json()["platform_metrics"]["total_registered_shops"] == 1
        assert ov.json()["platform_metrics"]["total_registered_users"] == 3

        shops = client.get("/api/admin/shops", headers=sa_hdr)
        assert shops.status_code == 200
        assert len(shops.json()) == 1

        logs = client.get("/api/admin/audit-logs", headers=sa_hdr)
        assert logs.status_code == 200
        assert len(logs.json()) >= 1
    finally:
        app.dependency_overrides.clear()


def test_sqlalchemy_checkout_failure_rolls_back_stock_and_inventory_ledger() -> None:
    client, SessionMaker = _setup_sqlite_client()
    try:
        registration = client.post(
            "/api/auth/register",
            json={
                "full_name": "Rollback Owner",
                "email": "rollback@freshmart-sq.in",
                "password": "StrongPassword123!",
                "shop_name": "FreshMart Rollback",
                "branch_name": "Main Branch",
            },
        )
        assert registration.status_code == 201, registration.text
        headers = {"Authorization": f"Bearer {registration.json()['access_token']}"}

        product = client.post(
            "/api/products",
            headers=headers,
            json={
                "name": "Rollback Chocolate",
                "sku": "ROLLBACK-CHOC",
                "purchase_price": "10.00",
                "selling_price": "15.00",
            },
        ).json()
        batch_response = client.post(
            "/api/batches/stock-in",
            headers=headers,
            json={
                "product_id": product["id"],
                "batch_number": "ROLLBACK-BATCH",
                "qty_received": 10,
                "purchase_date": date.today().isoformat(),
                "purchase_price": "10.00",
            },
        )
        assert batch_response.status_code == 201, batch_response.text

        db = SessionMaker()
        try:
            actor = SQLAlchemyAuthRepository(db).get_user_by_email("rollback@freshmart-sq.in")
            assert actor is not None
            sales_repo = SQLAlchemySalesRepository(db)

            def fail_to_save_sale(*args, **kwargs):
                raise RuntimeError("Injected sale persistence failure")

            sales_repo.save_sale = fail_to_save_sale
            service = OperationsService(SQLAlchemyCatalogRepository(db), sales_repo)
            initial_ledger_count = db.query(InventoryTransaction).count()

            with pytest.raises(RuntimeError, match="Injected sale persistence failure"):
                service.checkout_pos(
                    actor,
                    CheckoutRequest(
                        items=[CartItemInput(product_id=product["id"], quantity=3)],
                        payments=[PaymentInput(method="cash", amount=Decimal("45.00"))],
                    ),
                )

            db.expire_all()
            saved_batch = db.query(StockBatch).filter(StockBatch.id == uuid.UUID(batch_response.json()["id"])).one()
            assert saved_batch.qty_remaining == 10
            assert db.query(InventoryTransaction).count() == initial_ledger_count
            assert db.query(Sale).count() == 0
        finally:
            db.close()
    finally:
        app.dependency_overrides.clear()
