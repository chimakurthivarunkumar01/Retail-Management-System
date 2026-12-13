from typing import List, Optional
from fastapi import APIRouter, Body, Depends, File, Response, UploadFile, status

from app.api.deps import get_catalog_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.catalog import (
    CsvImportSummary,
    ProductCreate,
    ProductPriceHistoryResponse,
    ProductResponse,
    ProductUpdate,
)
from app.services.catalog_service import CatalogService

router = APIRouter()


@router.get("", response_model=List[ProductResponse])
def list_products(
    q: Optional[str] = None,
    category_id: Optional[str] = None,
    brand_id: Optional[str] = None,
    product_status: Optional[str] = None,
    branch_id: Optional[str] = None,
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[ProductResponse]:
    return service.list_products(
        current_user,
        q=q,
        category_id=category_id,
        brand_id=brand_id,
        product_status=product_status,
        branch_id=branch_id,
    )


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    current_user: UserRecord = Depends(require_permissions("products:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> ProductResponse:
    return service.create_product(current_user, payload)


@router.get("/barcode/{barcode}", response_model=ProductResponse)
def lookup_by_barcode(
    barcode: str,
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> ProductResponse:
    return service.get_product_by_barcode(current_user, barcode)


@router.post("/import-csv", response_model=CsvImportSummary)
def import_products_csv(
    csv_content: str = Body(..., media_type="text/plain"),
    current_user: UserRecord = Depends(require_permissions("products:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> CsvImportSummary:
    return service.import_products_csv(current_user, csv_content)


@router.post("/import-xlsx", response_model=CsvImportSummary)
async def import_products_xlsx(
    file: UploadFile = File(...),
    current_user: UserRecord = Depends(require_permissions("products:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> CsvImportSummary:
    data = await file.read()
    return service.import_products_xlsx(current_user, data)


@router.get("/export-csv")
def export_products_csv(
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> Response:
    csv_data = service.export_products_csv(current_user)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="smartretail-products.csv"'},
    )


@router.get("/export-xlsx")
def export_products_xlsx(
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> Response:
    xlsx_data = service.export_products_xlsx(current_user)
    return Response(
        content=xlsx_data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="smartretail-products.xlsx"'},
    )


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: str,
    payload: ProductUpdate,
    current_user: UserRecord = Depends(require_permissions("products:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> ProductResponse:
    return service.update_product(current_user, product_id, payload)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: str,
    current_user: UserRecord = Depends(require_permissions("products:write")),
    service: CatalogService = Depends(get_catalog_service),
) -> None:
    service.delete_product(current_user, product_id)


@router.get("/{product_id}/price-history", response_model=List[ProductPriceHistoryResponse])
def get_price_history(
    product_id: str,
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: CatalogService = Depends(get_catalog_service),
) -> List[ProductPriceHistoryResponse]:
    return service.list_price_history(current_user, product_id)
