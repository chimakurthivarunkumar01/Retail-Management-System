from typing import List
from fastapi import APIRouter, Depends, status

from app.api.deps import get_catalog_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.catalog import BrandCreate, BrandResponse, CategoryCreate, CategoryResponse
from app.services.catalog_service import CatalogService

router = APIRouter()


@router.get("", response_model=List[CategoryResponse])
def list_categories(
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[CategoryResponse]:
    return service.list_categories(current_user)


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    current_user: UserRecord = Depends(require_permissions("products:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> CategoryResponse:
    return service.create_category(current_user, payload)


@router.get("/brands", response_model=List[BrandResponse])
def list_brands(
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[BrandResponse]:
    return service.list_brands(current_user)


@router.post("/brands", response_model=BrandResponse, status_code=status.HTTP_201_CREATED)
def create_brand(
    payload: BrandCreate,
    current_user: UserRecord = Depends(require_permissions("products:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> BrandResponse:
    return service.create_brand(current_user, payload)
