from typing import List, Optional
from fastapi import APIRouter, Depends, status

from app.api.deps import get_catalog_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.catalog import (
    InventoryTransactionResponse,
    StockAdjustmentRequest,
    StockBatchCreate,
    StockBatchResponse,
)
from app.services.catalog_service import CatalogService

batches_router = APIRouter()
inventory_router = APIRouter()


@batches_router.get("", response_model=List[StockBatchResponse])
def list_batches(
    product_id: Optional[str] = None,
    branch_id: Optional[str] = None,
    batch_status: Optional[str] = None,
    current_user: UserRecord = Depends(require_permissions("inventory:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[StockBatchResponse]:
    return service.list_batches(
        current_user, product_id=product_id, branch_id=branch_id, batch_status=batch_status
    )


@batches_router.post("/stock-in", response_model=StockBatchResponse, status_code=status.HTTP_201_CREATED)
def stock_in_batch(
    payload: StockBatchCreate,
    current_user: UserRecord = Depends(require_permissions("inventory:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> StockBatchResponse:
    return service.create_stock_batch(current_user, payload)


@inventory_router.post("/adjust", response_model=StockBatchResponse)
def adjust_stock(
    payload: StockAdjustmentRequest,
    current_user: UserRecord = Depends(require_permissions("inventory:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> StockBatchResponse:
    return service.adjust_stock(current_user, payload)


@inventory_router.get("/transactions", response_model=List[InventoryTransactionResponse])
def list_transactions(
    product_id: Optional[str] = None,
    branch_id: Optional[str] = None,
    current_user: UserRecord = Depends(require_permissions("inventory:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[InventoryTransactionResponse]:
    return service.list_transactions(current_user, product_id=product_id, branch_id=branch_id)
