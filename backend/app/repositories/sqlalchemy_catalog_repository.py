from datetime import date
from decimal import Decimal
from typing import List, Optional
import uuid

from app.repositories.catalog_repository import (
    BrandRecord,
    CategoryRecord,
    InventoryTxRecord,
    PriceHistoryRecord,
    ProductRecord,
    PurchaseItemRecord,
    PurchaseOrderRecord,
    StockBatchRecord,
    SupplierRecord,
)


class SQLAlchemyCatalogRepository:
    """Production PostgreSQL repository for catalog, purchasing, and FEFO stock batches."""

    def __init__(self, db) -> None:
        self.db = db

    def create_category(self, shop_id: str, name: str, description: Optional[str]) -> CategoryRecord:
        from app.models.catalog import Category

        row = Category(shop_id=uuid.UUID(shop_id), name=name.strip(), description=description)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return CategoryRecord(
            id=str(row.id), shop_id=str(row.shop_id), name=row.name,
            description=row.description, created_at=row.created_at,
        )

    def list_categories(self, shop_id: str) -> List[CategoryRecord]:
        from sqlalchemy import select
        from app.models.catalog import Category

        rows = self.db.scalars(
            select(Category).where(Category.shop_id == uuid.UUID(shop_id), Category.deleted_at.is_(None))
        ).all()
        return [
            CategoryRecord(
                id=str(r.id), shop_id=str(r.shop_id), name=r.name,
                description=r.description, created_at=r.created_at,
            )
            for r in rows
        ]

    def create_brand(self, shop_id: str, name: str, description: Optional[str]) -> BrandRecord:
        from app.models.catalog import Brand

        row = Brand(shop_id=uuid.UUID(shop_id), name=name.strip(), description=description)
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return BrandRecord(
            id=str(row.id), shop_id=str(row.shop_id), name=row.name,
            description=row.description, created_at=row.created_at,
        )

    def list_brands(self, shop_id: str) -> List[BrandRecord]:
        from sqlalchemy import select
        from app.models.catalog import Brand

        rows = self.db.scalars(
            select(Brand).where(Brand.shop_id == uuid.UUID(shop_id), Brand.deleted_at.is_(None))
        ).all()
        return [
            BrandRecord(
                id=str(r.id), shop_id=str(r.shop_id), name=r.name,
                description=r.description, created_at=r.created_at,
            )
            for r in rows
        ]

    def _to_product(self, r) -> ProductRecord:
        return ProductRecord(
            id=str(r.id),
            shop_id=str(r.shop_id),
            name=r.name,
            sku=r.sku,
            barcode=r.barcode,
            image_url=r.image_url,
            category_id=str(r.category_id) if r.category_id else None,
            brand_id=str(r.brand_id) if r.brand_id else None,
            default_supplier_id=str(r.default_supplier_id) if r.default_supplier_id else None,
            description=r.description,
            purchase_price=Decimal(r.purchase_price),
            selling_price=Decimal(r.selling_price),
            tax_rate=Decimal(r.tax_rate),
            unit=r.unit,
            min_stock_threshold=r.min_stock_threshold,
            max_stock_threshold=r.max_stock_threshold,
            aisle_location=r.aisle_location,
            status=r.status,
            deleted_at=r.deleted_at,
            created_at=r.created_at,
        )

    def get_product_by_sku(self, shop_id: str, sku: str) -> Optional[ProductRecord]:
        from sqlalchemy import func, select
        from app.models.catalog import Product

        row = self.db.scalar(
            select(Product).where(
                Product.shop_id == uuid.UUID(shop_id),
                func.upper(Product.sku) == sku.strip().upper(),
                Product.deleted_at.is_(None),
            )
        )
        return self._to_product(row) if row else None

    def get_product_by_barcode(self, shop_id: str, barcode: str) -> Optional[ProductRecord]:
        from sqlalchemy import select
        from app.models.catalog import Product

        row = self.db.scalar(
            select(Product).where(
                Product.shop_id == uuid.UUID(shop_id),
                Product.barcode == barcode.strip(),
                Product.deleted_at.is_(None),
            )
        )
        return self._to_product(row) if row else None

    def get_product(self, shop_id: str, product_id: str) -> Optional[ProductRecord]:
        from sqlalchemy import select
        from app.models.catalog import Product

        row = self.db.scalar(
            select(Product).where(
                Product.shop_id == uuid.UUID(shop_id),
                Product.id == uuid.UUID(product_id),
                Product.deleted_at.is_(None),
            )
        )
        return self._to_product(row) if row else None

    def save_product(self, p: ProductRecord) -> ProductRecord:
        from sqlalchemy import select
        from app.models.catalog import Product

        row = self.db.scalar(select(Product).where(Product.id == uuid.UUID(p.id)))
        if row is None:
            row = Product(
                id=uuid.UUID(p.id),
                shop_id=uuid.UUID(p.shop_id),
                name=p.name,
                sku=p.sku,
                barcode=p.barcode,
                image_url=p.image_url,
                category_id=uuid.UUID(p.category_id) if p.category_id else None,
                brand_id=uuid.UUID(p.brand_id) if p.brand_id else None,
                default_supplier_id=uuid.UUID(p.default_supplier_id) if p.default_supplier_id else None,
                description=p.description,
                purchase_price=p.purchase_price,
                selling_price=p.selling_price,
                tax_rate=p.tax_rate,
                unit=p.unit,
                min_stock_threshold=p.min_stock_threshold,
                max_stock_threshold=p.max_stock_threshold,
                aisle_location=p.aisle_location,
                status=p.status,
                deleted_at=p.deleted_at,
            )
            self.db.add(row)
        else:
            row.name = p.name
            row.barcode = p.barcode
            row.image_url = p.image_url
            row.category_id = uuid.UUID(p.category_id) if p.category_id else None
            row.brand_id = uuid.UUID(p.brand_id) if p.brand_id else None
            row.default_supplier_id = uuid.UUID(p.default_supplier_id) if p.default_supplier_id else None
            row.description = p.description
            row.purchase_price = p.purchase_price
            row.selling_price = p.selling_price
            row.tax_rate = p.tax_rate
            row.unit = p.unit
            row.min_stock_threshold = p.min_stock_threshold
            row.max_stock_threshold = p.max_stock_threshold
            row.aisle_location = p.aisle_location
            row.status = p.status
            row.deleted_at = p.deleted_at
        self.db.commit()
        self.db.refresh(row)
        return self._to_product(row)

    def list_products(self, shop_id: str) -> List[ProductRecord]:
        from sqlalchemy import select
        from app.models.catalog import Product

        rows = self.db.scalars(
            select(Product).where(Product.shop_id == uuid.UUID(shop_id), Product.deleted_at.is_(None))
        ).all()
        return [self._to_product(r) for r in rows]

    def add_price_history(self, rec: PriceHistoryRecord) -> PriceHistoryRecord:
        from app.models.catalog import ProductPriceHistory

        row = ProductPriceHistory(
            id=uuid.UUID(rec.id),
            shop_id=uuid.UUID(rec.shop_id),
            product_id=uuid.UUID(rec.product_id),
            changed_by_user_id=uuid.UUID(rec.changed_by_user_id) if rec.changed_by_user_id else None,
            old_purchase_price=rec.old_purchase_price,
            new_purchase_price=rec.new_purchase_price,
            old_selling_price=rec.old_selling_price,
            new_selling_price=rec.new_selling_price,
            reason=rec.reason,
        )
        self.db.add(row)
        self.db.commit()
        return rec

    def list_price_history(self, shop_id: str, product_id: str) -> List[PriceHistoryRecord]:
        from sqlalchemy import select
        from app.models.catalog import ProductPriceHistory

        rows = self.db.scalars(
            select(ProductPriceHistory).where(
                ProductPriceHistory.shop_id == uuid.UUID(shop_id),
                ProductPriceHistory.product_id == uuid.UUID(product_id),
            )
        ).all()
        return [
            PriceHistoryRecord(
                id=str(r.id), shop_id=str(r.shop_id), product_id=str(r.product_id),
                changed_by_user_id=str(r.changed_by_user_id) if r.changed_by_user_id else None,
                old_purchase_price=Decimal(r.old_purchase_price),
                new_purchase_price=Decimal(r.new_purchase_price),
                old_selling_price=Decimal(r.old_selling_price),
                new_selling_price=Decimal(r.new_selling_price),
                reason=r.reason, created_at=r.created_at,
            )
            for r in rows
        ]

    def create_supplier(self, rec: SupplierRecord) -> SupplierRecord:
        from app.models.purchasing import Supplier

        row = Supplier(
            id=uuid.UUID(rec.id), shop_id=uuid.UUID(rec.shop_id), name=rec.name,
            company_name=rec.company_name, phone=rec.phone, email=rec.email,
            address=rec.address, lead_time_days=rec.lead_time_days,
        )
        self.db.add(row)
        self.db.commit()
        return rec

    def update_supplier(self, rec: SupplierRecord) -> SupplierRecord:
        from sqlalchemy import select
        from app.models.purchasing import Supplier

        row = self.db.scalar(
            select(Supplier).where(
                Supplier.shop_id == uuid.UUID(rec.shop_id),
                Supplier.id == uuid.UUID(rec.id),
                Supplier.deleted_at.is_(None),
            )
        )
        if row:
            row.name = rec.name
            row.company_name = rec.company_name
            row.phone = rec.phone
            row.email = rec.email
            row.address = rec.address
            row.lead_time_days = rec.lead_time_days
            self.db.commit()
        return rec

    def get_supplier(self, shop_id: str, supplier_id: str) -> Optional[SupplierRecord]:
        from sqlalchemy import select
        from app.models.purchasing import Supplier

        r = self.db.scalar(
            select(Supplier).where(
                Supplier.shop_id == uuid.UUID(shop_id),
                Supplier.id == uuid.UUID(supplier_id),
                Supplier.deleted_at.is_(None),
            )
        )
        if not r:
            return None
        return SupplierRecord(
            id=str(r.id), shop_id=str(r.shop_id), name=r.name, company_name=r.company_name,
            phone=r.phone, email=r.email, address=r.address, lead_time_days=r.lead_time_days,
            created_at=r.created_at,
        )

    def list_suppliers(self, shop_id: str) -> List[SupplierRecord]:
        from sqlalchemy import select
        from app.models.purchasing import Supplier

        rows = self.db.scalars(
            select(Supplier).where(Supplier.shop_id == uuid.UUID(shop_id), Supplier.deleted_at.is_(None))
        ).all()
        return [
            SupplierRecord(
                id=str(r.id), shop_id=str(r.shop_id), name=r.name, company_name=r.company_name,
                phone=r.phone, email=r.email, address=r.address, lead_time_days=r.lead_time_days,
                created_at=r.created_at,
            )
            for r in rows
        ]

    def save_purchase_order(self, po: PurchaseOrderRecord) -> PurchaseOrderRecord:
        from sqlalchemy import select
        from app.models.purchasing import PurchaseItem, PurchaseOrder

        row = self.db.scalar(select(PurchaseOrder).where(PurchaseOrder.id == uuid.UUID(po.id)))
        if row is None:
            row = PurchaseOrder(
                id=uuid.UUID(po.id), shop_id=uuid.UUID(po.shop_id),
                branch_id=uuid.UUID(po.branch_id), supplier_id=uuid.UUID(po.supplier_id),
                created_by_user_id=uuid.UUID(po.created_by_user_id) if po.created_by_user_id else None,
                po_number=po.po_number, status=po.status, order_date=po.order_date,
                expected_date=po.expected_date, total_amount=po.total_amount,
                invoice_number=po.invoice_number, notes=po.notes,
            )
            self.db.add(row)
            self.db.flush()
            for item in po.items:
                self.db.add(
                    PurchaseItem(
                        id=uuid.UUID(item.id), shop_id=uuid.UUID(item.shop_id),
                        purchase_order_id=row.id, product_id=uuid.UUID(item.product_id),
                        qty_ordered=item.qty_ordered, qty_received=item.qty_received,
                        unit_cost=item.unit_cost,
                    )
                )
        else:
            row.status = po.status
            row.invoice_number = po.invoice_number
            for item in po.items:
                db_item = self.db.scalar(select(PurchaseItem).where(PurchaseItem.id == uuid.UUID(item.id)))
                if db_item:
                    db_item.qty_received = item.qty_received
        self.db.commit()
        return po

    def get_purchase_order(self, shop_id: str, po_id: str) -> Optional[PurchaseOrderRecord]:
        from sqlalchemy import select
        from app.models.purchasing import PurchaseItem, PurchaseOrder

        row = self.db.scalar(
            select(PurchaseOrder).where(
                PurchaseOrder.shop_id == uuid.UUID(shop_id), PurchaseOrder.id == uuid.UUID(po_id)
            )
        )
        if not row:
            return None
        items = self.db.scalars(
            select(PurchaseItem).where(PurchaseItem.purchase_order_id == row.id)
        ).all()
        return PurchaseOrderRecord(
            id=str(row.id), shop_id=str(row.shop_id), branch_id=str(row.branch_id),
            supplier_id=str(row.supplier_id),
            created_by_user_id=str(row.created_by_user_id) if row.created_by_user_id else None,
            po_number=row.po_number, status=row.status, order_date=row.order_date,
            expected_date=row.expected_date, total_amount=Decimal(row.total_amount),
            invoice_number=row.invoice_number, notes=row.notes, created_at=row.created_at,
            items=[
                PurchaseItemRecord(
                    id=str(i.id), shop_id=str(i.shop_id), purchase_order_id=str(i.purchase_order_id),
                    product_id=str(i.product_id), qty_ordered=i.qty_ordered,
                    qty_received=i.qty_received, unit_cost=Decimal(i.unit_cost),
                )
                for i in items
            ],
        )

    def list_purchase_orders(self, shop_id: str) -> List[PurchaseOrderRecord]:
        from sqlalchemy import select
        from app.models.purchasing import PurchaseOrder

        rows = self.db.scalars(
            select(PurchaseOrder).where(PurchaseOrder.shop_id == uuid.UUID(shop_id))
        ).all()
        return [po for r in rows if (po := self.get_purchase_order(shop_id, str(r.id))) is not None]

    def save_batch(self, b: StockBatchRecord, *, auto_commit: bool = True) -> StockBatchRecord:
        from sqlalchemy import select
        from app.models.inventory import StockBatch

        row = self.db.scalar(select(StockBatch).where(StockBatch.id == uuid.UUID(b.id)))
        if row is None:
            row = StockBatch(
                id=uuid.UUID(b.id), shop_id=uuid.UUID(b.shop_id), branch_id=uuid.UUID(b.branch_id),
                product_id=uuid.UUID(b.product_id),
                supplier_id=uuid.UUID(b.supplier_id) if b.supplier_id else None,
                purchase_order_id=uuid.UUID(b.purchase_order_id) if b.purchase_order_id else None,
                batch_number=b.batch_number, qty_received=b.qty_received,
                qty_remaining=b.qty_remaining, purchase_date=b.purchase_date,
                mfg_date=b.mfg_date, expiry_date=b.expiry_date,
                purchase_price=b.purchase_price, status=b.status,
            )
            self.db.add(row)
        else:
            row.qty_remaining = b.qty_remaining
            row.status = b.status
        if auto_commit:
            self.db.commit()
        else:
            self.db.flush()
        return b

    def get_batch(self, shop_id: str, batch_id: str) -> Optional[StockBatchRecord]:
        from sqlalchemy import select
        from app.models.inventory import StockBatch

        r = self.db.scalar(
            select(StockBatch).where(
                StockBatch.shop_id == uuid.UUID(shop_id), StockBatch.id == uuid.UUID(batch_id)
            )
        )
        if not r:
            return None
        return StockBatchRecord(
            id=str(r.id), shop_id=str(r.shop_id), branch_id=str(r.branch_id),
            product_id=str(r.product_id),
            supplier_id=str(r.supplier_id) if r.supplier_id else None,
            purchase_order_id=str(r.purchase_order_id) if r.purchase_order_id else None,
            batch_number=r.batch_number, qty_received=r.qty_received, qty_remaining=r.qty_remaining,
            purchase_date=r.purchase_date, mfg_date=r.mfg_date, expiry_date=r.expiry_date,
            purchase_price=Decimal(r.purchase_price), status=r.status, created_at=r.created_at,
        )

    def list_batches(
        self,
        shop_id: str,
        branch_id: Optional[str] = None,
        product_id: Optional[str] = None,
        status: Optional[str] = None,
        for_update: bool = False,
    ) -> List[StockBatchRecord]:
        from sqlalchemy import select
        from app.models.inventory import StockBatch

        stmt = select(StockBatch).where(StockBatch.shop_id == uuid.UUID(shop_id))
        if branch_id:
            stmt = stmt.where(StockBatch.branch_id == uuid.UUID(branch_id))
        if product_id:
            stmt = stmt.where(StockBatch.product_id == uuid.UUID(product_id))
        if status:
            stmt = stmt.where(StockBatch.status == status)
        if for_update:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        rows = self.db.scalars(stmt).all()
        recs = [
            StockBatchRecord(
                id=str(r.id), shop_id=str(r.shop_id), branch_id=str(r.branch_id),
                product_id=str(r.product_id),
                supplier_id=str(r.supplier_id) if r.supplier_id else None,
                purchase_order_id=str(r.purchase_order_id) if r.purchase_order_id else None,
                batch_number=r.batch_number, qty_received=r.qty_received, qty_remaining=r.qty_remaining,
                purchase_date=r.purchase_date, mfg_date=r.mfg_date, expiry_date=r.expiry_date,
                purchase_price=Decimal(r.purchase_price), status=r.status, created_at=r.created_at,
            )
            for r in rows
        ]
        return sorted(recs, key=lambda b: (b.expiry_date is None, b.expiry_date or date.max, b.created_at))

    def add_transaction(self, tx: InventoryTxRecord, *, auto_commit: bool = True) -> InventoryTxRecord:
        from app.models.inventory import InventoryTransaction

        row = InventoryTransaction(
            id=uuid.UUID(tx.id), shop_id=uuid.UUID(tx.shop_id), branch_id=uuid.UUID(tx.branch_id),
            product_id=uuid.UUID(tx.product_id),
            stock_batch_id=uuid.UUID(tx.stock_batch_id) if tx.stock_batch_id else None,
            actor_user_id=uuid.UUID(tx.actor_user_id) if tx.actor_user_id else None,
            tx_type=tx.tx_type, qty_delta=tx.qty_delta, balance_after=tx.balance_after,
            reference_type=tx.reference_type,
            reference_id=uuid.UUID(tx.reference_id) if tx.reference_id else None,
            notes=tx.notes,
        )
        self.db.add(row)
        if auto_commit:
            self.db.commit()
        else:
            self.db.flush()
        return tx

    def list_transactions(
        self, shop_id: str, product_id: Optional[str] = None, branch_id: Optional[str] = None
    ) -> List[InventoryTxRecord]:
        from sqlalchemy import select
        from app.models.inventory import InventoryTransaction

        stmt = select(InventoryTransaction).where(InventoryTransaction.shop_id == uuid.UUID(shop_id))
        if product_id:
            stmt = stmt.where(InventoryTransaction.product_id == uuid.UUID(product_id))
        if branch_id:
            stmt = stmt.where(InventoryTransaction.branch_id == uuid.UUID(branch_id))
        rows = self.db.scalars(stmt.order_by(InventoryTransaction.created_at.desc())).all()
        return [
            InventoryTxRecord(
                id=str(r.id), shop_id=str(r.shop_id), branch_id=str(r.branch_id),
                product_id=str(r.product_id),
                stock_batch_id=str(r.stock_batch_id) if r.stock_batch_id else None,
                actor_user_id=str(r.actor_user_id) if r.actor_user_id else None,
                tx_type=r.tx_type, qty_delta=r.qty_delta, balance_after=r.balance_after,
                reference_type=r.reference_type,
                reference_id=str(r.reference_id) if r.reference_id else None,
                notes=r.notes, created_at=r.created_at,
            )
            for r in rows
        ]
