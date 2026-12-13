from typing import List
from fastapi import APIRouter, Depends, status

from app.api.deps import get_catalog_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.catalog import (
    SupplierComparisonItem,
    SupplierCreate,
    SupplierResponse,
    SupplierUpdate,
)
from app.services.catalog_service import CatalogService

router = APIRouter()


@router.get("", response_model=List[SupplierResponse])
def list_suppliers(
    current_user: UserRecord = Depends(require_permissions("suppliers:manage")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[SupplierResponse]:
    return service.list_suppliers(current_user)


@router.post("", response_model=SupplierResponse, status_code=status.HTTP_201_CREATED)
def create_supplier(
    payload: SupplierCreate,
    current_user: UserRecord = Depends(require_permissions("suppliers:manage")),
    service: CatalogService = Depends(get_catalog_service),
) -> SupplierResponse:
    return service.create_supplier(current_user, payload)


@router.get("/comparison", response_model=List[SupplierComparisonItem])
def compare_suppliers(
    current_user: UserRecord = Depends(require_permissions("suppliers:manage")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[SupplierComparisonItem]:
    return service.compare_suppliers(current_user)


@router.patch("/{supplier_id}", response_model=SupplierResponse)
def update_supplier(
    supplier_id: str,
    payload: SupplierUpdate,
    current_user: UserRecord = Depends(require_permissions("suppliers:manage")),
    service: CatalogService = Depends(get_catalog_service),
) -> SupplierResponse:
    return service.update_supplier(current_user, supplier_id, payload)
