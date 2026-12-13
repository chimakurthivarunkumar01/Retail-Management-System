from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    categories,
    health,
    intelligence,
    inventory,
    operations,
    products,
    purchases,
    reports_admin,
    shops,
    suppliers,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users & Staff"])
api_router.include_router(shops.router, prefix="/shops", tags=["Shop Settings"])
api_router.include_router(categories.router, prefix="/categories", tags=["Categories & Brands"])
api_router.include_router(products.router, prefix="/products", tags=["Products"])
api_router.include_router(suppliers.router, prefix="/suppliers", tags=["Suppliers"])
api_router.include_router(purchases.router, prefix="/purchases", tags=["Purchase Orders"])
api_router.include_router(inventory.batches_router, prefix="/batches", tags=["Stock Batches"])
api_router.include_router(inventory.inventory_router, prefix="/inventory", tags=["Inventory Ledger"])
api_router.include_router(operations.billing_router, prefix="/billing", tags=["POS Billing"])
api_router.include_router(operations.sales_router, prefix="/sales", tags=["Sales & Returns"])
api_router.include_router(operations.expiry_router, prefix="/expiry", tags=["Smart Expiry Center"])
api_router.include_router(operations.customers_router, prefix="/customers", tags=["Customer Availability"])
api_router.include_router(operations.customer_requests_router, prefix="/customer-requests", tags=["Customer Requests"])
api_router.include_router(intelligence.analytics_router, prefix="/analytics", tags=["Analytics & Dashboard"])
api_router.include_router(intelligence.alerts_router, prefix="/alerts", tags=["Reorder Alerts"])
api_router.include_router(intelligence.notifications_router, prefix="/notifications", tags=["Notification Center"])
api_router.include_router(intelligence.branches_router, prefix="/branches", tags=["Multi-Branch"])
api_router.include_router(reports_admin.reports_router, prefix="/reports", tags=["Reports & Exports"])
api_router.include_router(reports_admin.admin_router, prefix="/admin", tags=["Super Admin"])
