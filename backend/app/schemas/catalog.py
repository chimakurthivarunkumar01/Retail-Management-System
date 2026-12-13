from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None


class CategoryResponse(BaseModel):
    id: str
    shop_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime


class BrandCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: Optional[str] = None


class BrandResponse(BaseModel):
    id: str
    shop_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    sku: str = Field(..., min_length=1, max_length=80)
    barcode: Optional[str] = Field(default=None, max_length=120)
    image_url: Optional[str] = Field(default=None, max_length=500)
    category_id: Optional[str] = None
    brand_id: Optional[str] = None
    default_supplier_id: Optional[str] = None
    description: Optional[str] = None
    purchase_price: Decimal = Field(..., ge=0)
    selling_price: Decimal = Field(..., ge=0)
    tax_rate: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    unit: str = Field(default="pcs", max_length=32)
    min_stock_threshold: int = Field(default=10, ge=0)
    max_stock_threshold: int = Field(default=200, ge=1)
    aisle_location: Optional[str] = Field(default=None, max_length=80)
    status: str = Field(default="active", pattern="^(active|inactive|discontinued)$")


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    barcode: Optional[str] = Field(default=None, max_length=120)
    image_url: Optional[str] = Field(default=None, max_length=500)
    category_id: Optional[str] = None
    brand_id: Optional[str] = None
    default_supplier_id: Optional[str] = None
    description: Optional[str] = None
    purchase_price: Optional[Decimal] = Field(default=None, ge=0)
    selling_price: Optional[Decimal] = Field(default=None, ge=0)
    tax_rate: Optional[Decimal] = Field(default=None, ge=0, le=100)
    unit: Optional[str] = Field(default=None, max_length=32)
    min_stock_threshold: Optional[int] = Field(default=None, ge=0)
    max_stock_threshold: Optional[int] = Field(default=None, ge=1)
    aisle_location: Optional[str] = Field(default=None, max_length=80)
    status: Optional[str] = Field(default=None, pattern="^(active|inactive|discontinued)$")
    price_change_reason: Optional[str] = Field(default=None, max_length=255)


class ProductResponse(BaseModel):
    id: str
    shop_id: str
    name: str
    sku: str
    barcode: Optional[str] = None
    image_url: Optional[str] = None
    category_id: Optional[str] = None
    brand_id: Optional[str] = None
    default_supplier_id: Optional[str] = None
    description: Optional[str] = None
    purchase_price: Decimal
    selling_price: Decimal
    tax_rate: Decimal
    unit: str
    min_stock_threshold: int
    max_stock_threshold: int
    aisle_location: Optional[str] = None
    status: str
    available_stock: int = 0
    created_at: datetime


class ProductPriceHistoryResponse(BaseModel):
    id: str
    product_id: str
    old_purchase_price: Decimal
    new_purchase_price: Decimal
    old_selling_price: Decimal
    new_selling_price: Decimal
    reason: Optional[str] = None
    created_at: datetime


class CsvImportSummary(BaseModel):
    imported_count: int
    skipped_count: int
    errors: List[str]


class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    company_name: Optional[str] = Field(default=None, max_length=160)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=255)
    address: Optional[str] = None
    lead_time_days: int = Field(default=3, ge=0, le=365)


class SupplierUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    company_name: Optional[str] = Field(default=None, max_length=160)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=255)
    address: Optional[str] = None
    lead_time_days: Optional[int] = Field(default=None, ge=0, le=365)


class SupplierResponse(BaseModel):
    id: str
    shop_id: str
    name: str
    company_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: int
    created_at: datetime


class SupplierComparisonItem(BaseModel):
    supplier_id: str
    name: str
    company_name: Optional[str] = None
    lead_time_days: int
    total_orders: int
    total_spend: Decimal
    supplied_products_count: int


class PurchaseOrderItemCreate(BaseModel):
    product_id: str
    qty_ordered: int = Field(..., gt=0)
    unit_cost: Decimal = Field(..., ge=0)


class PurchaseOrderCreate(BaseModel):
    supplier_id: str
    branch_id: Optional[str] = None
    po_number: str = Field(..., min_length=2, max_length=60)
    order_date: date
    expected_date: Optional[date] = None
    invoice_number: Optional[str] = None
    notes: Optional[str] = None
    items: List[PurchaseOrderItemCreate]


class PurchaseOrderItemResponse(BaseModel):
    id: str
    product_id: str
    qty_ordered: int
    qty_received: int
    unit_cost: Decimal


class PurchaseOrderResponse(BaseModel):
    id: str
    shop_id: str
    branch_id: str
    supplier_id: str
    po_number: str
    status: str
    order_date: date
    expected_date: Optional[date] = None
    total_amount: Decimal
    invoice_number: Optional[str] = None
    notes: Optional[str] = None
    items: List[PurchaseOrderItemResponse]
    created_at: datetime


class ReceiveItemInput(BaseModel):
    purchase_item_id: str
    qty_received: int = Field(..., gt=0)
    batch_number: str = Field(..., min_length=1, max_length=80)
    mfg_date: Optional[date] = None
    expiry_date: Optional[date] = None


class ReceivePurchaseOrderRequest(BaseModel):
    received_date: date
    invoice_number: Optional[str] = None
    items: List[ReceiveItemInput]


class StockBatchCreate(BaseModel):
    product_id: str
    branch_id: Optional[str] = None
    supplier_id: Optional[str] = None
    batch_number: str = Field(..., min_length=1, max_length=80)
    qty_received: int = Field(..., gt=0)
    purchase_date: date
    mfg_date: Optional[date] = None
    expiry_date: Optional[date] = None
    purchase_price: Decimal = Field(..., ge=0)


class StockBatchResponse(BaseModel):
    id: str
    shop_id: str
    branch_id: str
    product_id: str
    supplier_id: Optional[str] = None
    purchase_order_id: Optional[str] = None
    batch_number: str
    qty_received: int
    qty_remaining: int
    purchase_date: date
    mfg_date: Optional[date] = None
    expiry_date: Optional[date] = None
    purchase_price: Decimal
    status: str
    created_at: datetime


class StockAdjustmentRequest(BaseModel):
    stock_batch_id: str
    qty_delta: int = Field(..., description="Positive to add, negative to deduct")
    tx_type: str = Field(
        default="adjustment",
        pattern="^(adjustment|damaged|return_in|expired_writeoff)$",
    )
    notes: str = Field(..., min_length=3, max_length=300)


class InventoryTransactionResponse(BaseModel):
    id: str
    shop_id: str
    branch_id: str
    product_id: str
    stock_batch_id: Optional[str] = None
    actor_user_id: Optional[str] = None
    tx_type: str
    qty_delta: int
    balance_after: int
    reference_type: Optional[str] = None
    reference_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
