from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, Field


class DailySalesPoint(BaseModel):
    date: str
    revenue: Decimal
    orders: int


class PeriodSalesPoint(BaseModel):
    label: str
    revenue: Decimal
    orders: int


class CategoryDistributionItem(BaseModel):
    category_name: str
    product_count: int
    stock_units: int
    stock_value: Decimal
    sales_revenue: Decimal


class StatusBreakdownItem(BaseModel):
    status: str
    count: int
    value: Decimal = Decimal("0.00")


class ProductMovementMetric(BaseModel):
    product_id: str
    name: str
    sku: str
    units_sold: int
    revenue: Decimal
    available_stock: int


class ProductProfitabilityItem(BaseModel):
    product_id: str
    name: str
    sku: str
    units_sold: int
    revenue: Decimal
    cogs: Decimal
    gross_profit: Decimal
    margin_pct: Decimal
    stock_turnover: Decimal


class ExcessiveInventoryItem(BaseModel):
    product_id: str
    name: str
    sku: str
    available_stock: int
    max_stock_threshold: int
    excess_units: int
    immobilized_cost_value: Decimal


class PrioritySellingBatchItem(BaseModel):
    batch_id: str
    product_id: str
    product_name: str
    batch_number: str
    qty_remaining: int
    expiry_date: date
    days_until_expiry: int


class RecentTransactionSummary(BaseModel):
    id: str
    product_name: str
    tx_type: str
    qty_delta: int
    balance_after: int
    notes: Optional[str] = None
    created_at: datetime


class NotificationResponse(BaseModel):
    id: str
    shop_id: str
    branch_id: Optional[str] = None
    notification_type: str
    severity: str
    title: str
    message: str
    dedup_key: str
    is_read: bool
    created_at: datetime


class DashboardResponse(BaseModel):
    as_of_date: date
    total_products: int
    total_stock_quantity: int
    inventory_purchase_value: Decimal
    estimated_selling_value: Decimal
    low_stock_count: int
    out_of_stock_count: int
    expiring_soon_count: int
    expired_count: int
    today_sales: Decimal
    monthly_sales: Decimal
    estimated_gross_profit: Decimal
    expiry_financial_loss: Decimal
    damaged_stock_loss: Decimal = Decimal("0.00")
    daily_sales_series: List[DailySalesPoint]
    weekly_sales_series: List[PeriodSalesPoint] = []
    monthly_sales_series: List[PeriodSalesPoint] = []
    category_distribution: List[CategoryDistributionItem] = []
    stock_status_breakdown: List[StatusBreakdownItem] = []
    expiry_status_breakdown: List[StatusBreakdownItem] = []
    fast_moving_products: List[ProductMovementMetric]
    slow_moving_products: List[ProductMovementMetric]
    zero_sales_products: List[ProductMovementMetric] = []
    product_profitability: List[ProductProfitabilityItem] = []
    excessive_inventory: List[ExcessiveInventoryItem] = []
    priority_selling_batches: List[PrioritySellingBatchItem] = []
    recent_transactions: List[RecentTransactionSummary] = []
    recent_notifications: List[NotificationResponse] = []
    business_insights: List[str]


class ReorderRecommendation(BaseModel):
    product_id: str
    name: str
    sku: str
    available_stock: int
    min_stock_threshold: int
    avg_daily_sales: Decimal
    estimated_days_coverage: Optional[Decimal] = None
    lead_time_days: int
    recommended_order_qty: int
    priority: str  # critical, high, normal
    reason: str


class ProductForecastItem(BaseModel):
    product_id: str
    name: str
    sku: str
    demand_class: str  # fast, steady, slow, zero_demand
    predicted_next_7d_units: Decimal
    historical_daily_avg: Decimal
    mae: Optional[Decimal] = None
    rmse: Optional[Decimal] = None
    anomaly_detected: bool = False
    anomaly_note: Optional[str] = None


class DemandForecastResponse(BaseModel):
    as_of_date: date
    lookback_days: int
    model_name: str
    items: List[ProductForecastItem]


class NotificationScanSummary(BaseModel):
    created_count: int
    skipped_duplicates: int
    channels_dispatched: List[str]


class NotificationPreferenceItem(BaseModel):
    notification_type: str
    in_app_enabled: bool = True
    email_enabled: bool = True
    whatsapp_enabled: bool = False


class NotificationPreferencesUpdateRequest(BaseModel):
    preferences: List[NotificationPreferenceItem]


class BranchCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=140)
    code: str = Field(..., min_length=2, max_length=40)
    address: Optional[str] = None
    phone: Optional[str] = None


class BranchResponse(BaseModel):
    id: str
    shop_id: str
    name: str
    code: str
    address: Optional[str] = None
    phone: Optional[str] = None
    is_main: bool
    is_active: bool


class BranchTransferRequest(BaseModel):
    source_batch_id: str
    target_branch_id: str
    quantity: int = Field(..., gt=0)
    notes: Optional[str] = Field(default="Inter-branch stock transfer", max_length=300)


class BranchComparisonItem(BaseModel):
    branch_id: str
    branch_name: str
    branch_code: str
    active_stock_units: int
    inventory_purchase_value: Decimal
    total_sales_revenue: Decimal
    sales_count: int
