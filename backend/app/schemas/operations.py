from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field


class CartItemInput(BaseModel):
    product_id: str
    quantity: int = Field(..., gt=0)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)


class PaymentInput(BaseModel):
    method: str = Field(..., pattern="^(cash|upi|card|wallet)$")
    amount: Decimal = Field(..., gt=0)
    reference_code: Optional[str] = Field(default=None, max_length=120)


class CheckoutRequest(BaseModel):
    branch_id: Optional[str] = None
    customer_id: Optional[str] = None
    items: List[CartItemInput]
    payments: List[PaymentInput]


class SaleItemResponse(BaseModel):
    id: str
    product_id: str
    product_name: str
    stock_batch_id: str
    batch_number: str
    batch_expiry_date: Optional[date] = None
    quantity: int
    unit_price: Decimal
    cost_price: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    line_total: Decimal


class PaymentResponse(BaseModel):
    id: str
    method: str
    amount: Decimal
    reference_code: Optional[str] = None


class SaleResponse(BaseModel):
    id: str
    shop_id: str
    branch_id: str
    invoice_number: str
    subtotal: Decimal
    discount_total: Decimal
    tax_total: Decimal
    grand_total: Decimal
    payment_status: str
    status: str
    items: List[SaleItemResponse]
    payments: List[PaymentResponse]
    low_stock_alerts: List[str] = []
    created_at: datetime


class SaleReturnRequest(BaseModel):
    sale_item_id: str
    quantity: int = Field(..., gt=0)
    restock_batch: bool = True
    reason: str = Field(..., min_length=3, max_length=300)


class SaleReturnResponse(BaseModel):
    id: str
    sale_id: str
    sale_item_id: str
    quantity: int
    refund_amount: Decimal
    restock_batch: bool
    reason: Optional[str] = None
    created_at: datetime


class ExpiryBatchItem(BaseModel):
    batch_id: str
    product_id: str
    product_name: str
    sku: str
    batch_number: str
    qty_remaining: int
    expiry_date: date
    days_until_expiry: int
    bucket: str  # expired, today, 3d, 7d, 15d, 30d
    at_risk_cost_value: Decimal
    recommendation: str


class ExpirySummaryResponse(BaseModel):
    as_of_date: date
    expired_batches_count: int
    expiring_soon_batches_count: int
    expired_financial_loss: Decimal
    at_risk_30d_value: Decimal
    batches: List[ExpiryBatchItem]


class ProductAvailabilityAlternative(BaseModel):
    product_id: str
    name: str
    selling_price: Decimal
    unit: str
    image_url: Optional[str] = None
    aisle_location: Optional[str] = None
    available_quantity: int


class ProductAvailabilityResponse(BaseModel):
    """Strict customer-safe payload: never exposes purchase_price or supplier details."""

    product_id: str
    name: str
    selling_price: Decimal
    unit: str
    image_url: Optional[str] = None
    aisle_location: Optional[str] = None
    available_quantity: int
    availability_status: str  # available, low_stock, out_of_stock, temporarily_unavailable
    alternatives: List[ProductAvailabilityAlternative] = Field(default_factory=list)


class PublicShopAvailabilityResponse(BaseModel):
    shop_name: str
    shop_slug: str
    items: List[ProductAvailabilityResponse]


class CustomerCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=140)
    phone: Optional[str] = Field(default=None, max_length=32)
    email: Optional[str] = Field(default=None, max_length=255)


class CustomerResponse(BaseModel):
    id: str
    shop_id: str
    full_name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    created_at: datetime


class CustomerRequestCreate(BaseModel):
    product_name: str = Field(..., min_length=1, max_length=200, pattern=r".*\S.*")


class CustomerRequestResponse(BaseModel):
    id: str
    shop_id: str
    product_name: str
    requested_at: datetime
