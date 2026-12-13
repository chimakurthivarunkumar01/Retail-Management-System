"""
Standalone demo data seed script for SmartRetail.
Strictly separated from production application code.

Usage:
    cd backend
    python3 -m scripts.seed_demo
"""
from datetime import date, timedelta
from decimal import Decimal

from app.core.database import SessionLocal
from app.repositories.auth_repository import SQLAlchemyAuthRepository
from app.repositories.sales_repository import SQLAlchemySalesRepository
from app.repositories.sqlalchemy_catalog_repository import SQLAlchemyCatalogRepository
from app.schemas.auth import RegisterOwnerRequest
from app.schemas.catalog import CategoryCreate, ProductCreate, StockBatchCreate, SupplierCreate
from app.schemas.operations import CartItemInput, CheckoutRequest, PaymentInput
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.operations_service import OperationsService


def seed_demo() -> None:
    if SessionLocal is None:
        raise RuntimeError("Install requirements.txt and configure DATABASE_URL before seeding.")

    db = SessionLocal()
    try:
        auth_repo = SQLAlchemyAuthRepository(db)
        catalog_repo = SQLAlchemyCatalogRepository(db)
        sales_repo = SQLAlchemySalesRepository(db)

        auth_service = AuthService(auth_repo)
        catalog_service = CatalogService(catalog_repo)
        ops_service = OperationsService(catalog_repo, sales_repo)

        demo_email = "owner@freshmart-demo.in"
        existing = auth_repo.get_user_by_email(demo_email)
        if existing:
            print("Demo shop already seeded. Skipping.")
            return

        reg = auth_service.register_owner(
            RegisterOwnerRequest(
                full_name="Aarav Sharma",
                email=demo_email,
                password="DemoPassword123!",
                shop_name="FreshMart Superstore (Demo)",
                business_type="supermarket",
                branch_name="Banjara Hills Main",
            )
        )
        owner = auth_repo.get_user_by_email(demo_email)
        assert owner is not None

        cat_snacks = catalog_service.create_category(owner, CategoryCreate(name="Chocolates & Snacks"))
        cat_dairy = catalog_service.create_category(owner, CategoryCreate(name="Dairy & Fresh"))
        sup = catalog_service.create_supplier(
            owner,
            SupplierCreate(
                name="Metro FMCG Distributors",
                company_name="Metro Supply Pvt Ltd",
                lead_time_days=2,
            ),
        )

        p_5star = catalog_service.create_product(
            owner,
            ProductCreate(
                name="Five Star Chocolate 40g",
                sku="CHOC-5STAR-40",
                barcode="8901233001122",
                category_id=cat_snacks.id,
                default_supplier_id=sup.id,
                purchase_price=Decimal("14.00"),
                selling_price=Decimal("20.00"),
                tax_rate=Decimal("5.00"),
                min_stock_threshold=20,
                aisle_location="Aisle 2 - Shelf B",
            ),
        )
        p_paneer = catalog_service.create_product(
            owner,
            ProductCreate(
                name="Amul Fresh Paneer 200g",
                sku="DAIRY-PANEER-200",
                barcode="8901262010092",
                category_id=cat_dairy.id,
                default_supplier_id=sup.id,
                purchase_price=Decimal("74.00"),
                selling_price=Decimal("95.00"),
                tax_rate=Decimal("5.00"),
                min_stock_threshold=15,
                aisle_location="Chiller 1",
            ),
        )

        today = date.today()
        # Two independent expiry batches for Five Star Chocolate
        catalog_service.create_stock_batch(
            owner,
            StockBatchCreate(
                product_id=p_5star.id,
                supplier_id=sup.id,
                batch_number="5STAR-BATCH-A",
                qty_received=50,
                purchase_date=today - timedelta(days=10),
                expiry_date=today + timedelta(days=6),
                purchase_price=Decimal("14.00"),
            ),
        )
        catalog_service.create_stock_batch(
            owner,
            StockBatchCreate(
                product_id=p_5star.id,
                supplier_id=sup.id,
                batch_number="5STAR-BATCH-B",
                qty_received=100,
                purchase_date=today - timedelta(days=2),
                expiry_date=today + timedelta(days=24),
                purchase_price=Decimal("14.50"),
            ),
        )
        # Expiring + Expired batches for Paneer
        catalog_service.create_stock_batch(
            owner,
            StockBatchCreate(
                product_id=p_paneer.id,
                supplier_id=sup.id,
                batch_number="PAN-EXPIRED",
                qty_received=8,
                purchase_date=today - timedelta(days=15),
                expiry_date=today - timedelta(days=2),
                purchase_price=Decimal("74.00"),
            ),
        )
        catalog_service.create_stock_batch(
            owner,
            StockBatchCreate(
                product_id=p_paneer.id,
                supplier_id=sup.id,
                batch_number="PAN-FRESH",
                qty_received=12,
                purchase_date=today,
                expiry_date=today + timedelta(days=5),
                purchase_price=Decimal("74.00"),
            ),
        )

        # Record a demo FEFO checkout
        ops_service.checkout_pos(
            owner,
            CheckoutRequest(
                items=[CartItemInput(product_id=p_5star.id, quantity=12)],
                payments=[PaymentInput(method="upi", amount=Decimal("252.00"), reference_code="DEMO-UPI-01")],
            ),
        )
        print(f"Seeded SmartRetail Demo Shop! Login: {demo_email} / DemoPassword123!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo()
