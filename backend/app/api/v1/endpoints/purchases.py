from typing import List
from fastapi import APIRouter, Depends, status

from app.api.deps import get_catalog_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.catalog import (
    PurchaseOrderCreate,
    PurchaseOrderResponse,
    ReceivePurchaseOrderRequest,
)
from app.services.catalog_service import CatalogService

router = APIRouter()


@router.get("", response_model=List[PurchaseOrderResponse])
def list_purchase_orders(
    current_user: UserRecord = Depends(require_permissions("purchases:manage")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[PurchaseOrderResponse]:
    return service.list_purchase_orders(current_user)


@router.post("", response_model=PurchaseOrderResponse, status_code=status.HTTP_201_CREATED)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    current_user: UserRecord = Depends(require_permissions("purchases:manage")),
    service: CatalogService = Depends(get_catalog_service),
) -> PurchaseOrderResponse:
    return service.create_purchase_order(current_user, payload)


@router.post("/{po_id}/receive")
def receive_purchase_order(
    po_id: str,
    payload: ReceivePurchaseOrderRequest,
    current_user: UserRecord = Depends(require_permissions("purchases:manage")),
    service: CatalogService = Depends(get_catalog_service),
) -> dict:
    return service.receive_purchase_order(current_user, po_id, payload)
