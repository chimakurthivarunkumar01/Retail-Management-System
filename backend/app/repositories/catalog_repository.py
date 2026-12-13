from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional
import uuid


@dataclass
class CategoryRecord:
    id: str
    shop_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class BrandRecord:
    id: str
    shop_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class ProductRecord:
    id: str
    shop_id: str
    name: str
    sku: str
    purchase_price: Decimal
    selling_price: Decimal
    tax_rate: Decimal = Decimal("0.00")
    unit: str = "pcs"
    min_stock_threshold: int = 10
    max_stock_threshold: int = 200
    barcode: Optional[str] = None
    image_url: Optional[str] = None
    category_id: Optional[str] = None
    brand_id: Optional[str] = None
    default_supplier_id: Optional[str] = None
    description: Optional[str] = None
    aisle_location: Optional[str] = None
    status: str = "active"
    deleted_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class PriceHistoryRecord:
    id: str
    shop_id: str
    product_id: str
    changed_by_user_id: Optional[str]
    old_purchase_price: Decimal
    new_purchase_price: Decimal
    old_selling_price: Decimal
    new_selling_price: Decimal
    reason: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class SupplierRecord:
    id: str
    shop_id: str
    name: str
    company_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: int = 3
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class PurchaseItemRecord:
    id: str
    shop_id: str
    purchase_order_id: str
    product_id: str
    qty_ordered: int
    qty_received: int
    unit_cost: Decimal


@dataclass
class PurchaseOrderRecord:
    id: str
    shop_id: str
    branch_id: str
    supplier_id: str
    created_by_user_id: Optional[str]
    po_number: str
    status: str
    order_date: date
    expected_date: Optional[date]
    total_amount: Decimal
    invoice_number: Optional[str] = None
    notes: Optional[str] = None
    items: List[PurchaseItemRecord] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class StockBatchRecord:
    id: str
    shop_id: str
    branch_id: str
    product_id: str
    batch_number: str
    qty_received: int
    qty_remaining: int
    purchase_date: date
    purchase_price: Decimal
    supplier_id: Optional[str] = None
    purchase_order_id: Optional[str] = None
    mfg_date: Optional[date] = None
    expiry_date: Optional[date] = None
    status: str = "active"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class InventoryTxRecord:
    id: str
    shop_id: str
    branch_id: str
    product_id: str
    stock_batch_id: Optional[str]
    actor_user_id: Optional[str]
    tx_type: str
    qty_delta: int
    balance_after: int
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class InMemoryCatalogRepository:
    """In-memory repository used for isolated automated testing."""

    def __init__(self) -> None:
        self.categories: Dict[str, CategoryRecord] = {}
        self.brands: Dict[str, BrandRecord] = {}
        self.products: Dict[str, ProductRecord] = {}
        self.price_history: List[PriceHistoryRecord] = []
        self.suppliers: Dict[str, SupplierRecord] = {}
        self.purchase_orders: Dict[str, PurchaseOrderRecord] = {}
        self.batches: Dict[str, StockBatchRecord] = {}
        self.transactions: List[InventoryTxRecord] = []

    def create_category(self, shop_id: str, name: str, description: Optional[str]) -> CategoryRecord:
        rec = CategoryRecord(id=str(uuid.uuid4()), shop_id=shop_id, name=name.strip(), description=description)
        self.categories[rec.id] = rec
        return rec

    def list_categories(self, shop_id: str) -> List[CategoryRecord]:
        return [c for c in self.categories.values() if c.shop_id == shop_id]

    def create_brand(self, shop_id: str, name: str, description: Optional[str]) -> BrandRecord:
        rec = BrandRecord(id=str(uuid.uuid4()), shop_id=shop_id, name=name.strip(), description=description)
        self.brands[rec.id] = rec
        return rec

    def list_brands(self, shop_id: str) -> List[BrandRecord]:
        return [b for b in self.brands.values() if b.shop_id == shop_id]

    def get_product_by_sku(self, shop_id: str, sku: str) -> Optional[ProductRecord]:
        key = sku.strip().upper()
        for p in self.products.values():
            if p.shop_id == shop_id and p.deleted_at is None and p.sku.upper() == key:
                return p
        return None

    def get_product_by_barcode(self, shop_id: str, barcode: str) -> Optional[ProductRecord]:
        key = barcode.strip()
        for p in self.products.values():
            if p.shop_id == shop_id and p.deleted_at is None and p.barcode == key:
                return p
        return None

    def get_product(self, shop_id: str, product_id: str) -> Optional[ProductRecord]:
        p = self.products.get(product_id)
        if p and p.shop_id == shop_id and p.deleted_at is None:
            return p
        return None

    def save_product(self, product: ProductRecord) -> ProductRecord:
        self.products[product.id] = product
        return product

    def list_products(self, shop_id: str) -> List[ProductRecord]:
        return [p for p in self.products.values() if p.shop_id == shop_id and p.deleted_at is None]

    def add_price_history(self, rec: PriceHistoryRecord) -> PriceHistoryRecord:
        self.price_history.append(rec)
        return rec

    def list_price_history(self, shop_id: str, product_id: str) -> List[PriceHistoryRecord]:
        return [h for h in self.price_history if h.shop_id == shop_id and h.product_id == product_id]

    def create_supplier(self, rec: SupplierRecord) -> SupplierRecord:
        self.suppliers[rec.id] = rec
        return rec

    def update_supplier(self, rec: SupplierRecord) -> SupplierRecord:
        self.suppliers[rec.id] = rec
        return rec

    def get_supplier(self, shop_id: str, supplier_id: str) -> Optional[SupplierRecord]:
        s = self.suppliers.get(supplier_id)
        return s if s and s.shop_id == shop_id else None

    def list_suppliers(self, shop_id: str) -> List[SupplierRecord]:
        return [s for s in self.suppliers.values() if s.shop_id == shop_id]

    def save_purchase_order(self, po: PurchaseOrderRecord) -> PurchaseOrderRecord:
        self.purchase_orders[po.id] = po
        return po

    def get_purchase_order(self, shop_id: str, po_id: str) -> Optional[PurchaseOrderRecord]:
        po = self.purchase_orders.get(po_id)
        return po if po and po.shop_id == shop_id else None

    def list_purchase_orders(self, shop_id: str) -> List[PurchaseOrderRecord]:
        return [po for po in self.purchase_orders.values() if po.shop_id == shop_id]

    def save_batch(self, batch: StockBatchRecord, *, auto_commit: bool = True) -> StockBatchRecord:
        self.batches[batch.id] = batch
        return batch

    def add_transaction(self, tx: InventoryTxRecord, *, auto_commit: bool = True) -> InventoryTxRecord:
        self.transactions.append(tx)
        return tx

    def get_batch(self, shop_id: str, batch_id: str) -> Optional[StockBatchRecord]:
        b = self.batches.get(batch_id)
        return b if b and b.shop_id == shop_id else None

    def list_batches(
        self,
        shop_id: str,
        branch_id: Optional[str] = None,
        product_id: Optional[str] = None,
        status: Optional[str] = None,
        for_update: bool = False,
    ) -> List[StockBatchRecord]:
        results = [b for b in self.batches.values() if b.shop_id == shop_id]
        if branch_id:
            results = [b for b in results if b.branch_id == branch_id]
        if product_id:
            results = [b for b in results if b.product_id == product_id]
        if status:
            results = [b for b in results if b.status == status]
        # FEFO order: earliest expiry_date first, non-expiring batches last
        return sorted(results, key=lambda b: (b.expiry_date is None, b.expiry_date or date.max, b.created_at))

    def list_transactions(
        self, shop_id: str, product_id: Optional[str] = None, branch_id: Optional[str] = None
    ) -> List[InventoryTxRecord]:
        txs = [t for t in self.transactions if t.shop_id == shop_id]
        if product_id:
            txs = [t for t in txs if t.product_id == product_id]
        if branch_id:
            txs = [t for t in txs if t.branch_id == branch_id]
        return sorted(txs, key=lambda t: t.created_at, reverse=True)
