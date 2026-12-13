from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, Response, status

from app.api.deps import get_operations_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.operations import (
    CheckoutRequest,
    CustomerCreate,
    CustomerRequestCreate,
    CustomerRequestResponse,
    CustomerResponse,
    ExpirySummaryResponse,
    ProductAvailabilityResponse,
    PublicShopAvailabilityResponse,
    SaleResponse,
    SaleReturnRequest,
    SaleReturnResponse,
)
from app.services.operations_service import OperationsService

billing_router = APIRouter()
sales_router = APIRouter()
expiry_router = APIRouter()
customers_router = APIRouter()
customer_requests_router = APIRouter()


@billing_router.post("/checkout", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
def pos_checkout(
    payload: CheckoutRequest,
    as_of_date: Optional[date] = None,
    current_user: UserRecord = Depends(require_permissions("billing:operate")),
    service: OperationsService = Depends(get_operations_service),
) -> SaleResponse:
    return service.checkout_pos(current_user, payload, as_of=as_of_date)


@sales_router.get("", response_model=List[SaleResponse])
def list_sales(
    branch_id: Optional[str] = None,
    current_user: UserRecord = Depends(require_permissions("sales:read")),
    service: OperationsService = Depends(get_operations_service),
) -> List[SaleResponse]:
    return service.list_sales(current_user, branch_id=branch_id)


@sales_router.get("/{sale_id}", response_model=SaleResponse)
def get_sale(
    sale_id: str,
    current_user: UserRecord = Depends(require_permissions("sales:read")),
    service: OperationsService = Depends(get_operations_service),
) -> SaleResponse:
    return service.get_sale(current_user, sale_id)


@sales_router.get("/{sale_id}/invoice-pdf")
def download_sale_invoice_pdf(
    sale_id: str,
    current_user: UserRecord = Depends(require_permissions("sales:read")),
    service: OperationsService = Depends(get_operations_service),
) -> Response:
    inv_no, pdf_bytes = service.generate_sale_invoice_pdf(current_user, sale_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{inv_no}.pdf"'},
    )


@sales_router.post("/{sale_id}/returns", response_model=SaleReturnResponse, status_code=status.HTTP_201_CREATED)
def create_sale_return(
    sale_id: str,
    payload: SaleReturnRequest,
    as_of_date: Optional[date] = None,
    current_user: UserRecord = Depends(require_permissions("billing:operate")),
    service: OperationsService = Depends(get_operations_service),
) -> SaleReturnResponse:
    return service.process_return(current_user, sale_id, payload, as_of=as_of_date)


@expiry_router.get("/summary", response_model=ExpirySummaryResponse)
def expiry_summary(
    as_of_date: Optional[date] = None,
    branch_id: Optional[str] = None,
    current_user: UserRecord = Depends(require_permissions("inventory:read")),
    service: OperationsService = Depends(get_operations_service),
) -> ExpirySummaryResponse:
    return service.get_expiry_summary(current_user, as_of=as_of_date, branch_id=branch_id)


@expiry_router.post("/write-off/{batch_id}")
def write_off_batch(
    batch_id: str,
    current_user: UserRecord = Depends(require_permissions("expiry:manage")),
    service: OperationsService = Depends(get_operations_service),
) -> dict:
    return service.write_off_expired_batch(current_user, batch_id)


@customers_router.get("", response_model=List[CustomerResponse])
def list_customers(
    q: Optional[str] = None,
    current_user: UserRecord = Depends(require_permissions("sales:read")),
    service: OperationsService = Depends(get_operations_service),
) -> List[CustomerResponse]:
    return service.list_customers(current_user, q=q)


@customers_router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    current_user: UserRecord = Depends(require_permissions("billing:operate")),
    service: OperationsService = Depends(get_operations_service),
) -> CustomerResponse:
    return service.create_customer(current_user, payload)


@customers_router.get("/availability", response_model=List[ProductAvailabilityResponse])
def search_product_availability(
    q: Optional[str] = None,
    branch_id: Optional[str] = None,
    as_of_date: Optional[date] = None,
    current_user: UserRecord = Depends(require_permissions("products:read")),
    service: OperationsService = Depends(get_operations_service),
) -> List[ProductAvailabilityResponse]:
    return service.search_availability(current_user, q=q, branch_id=branch_id, as_of=as_of_date)


@customers_router.get("/public/{shop_slug}/availability", response_model=PublicShopAvailabilityResponse)
def public_product_availability(
    shop_slug: str,
    q: Optional[str] = None,
    as_of_date: Optional[date] = None,
    service: OperationsService = Depends(get_operations_service),
) -> PublicShopAvailabilityResponse:
    return service.search_public_availability(shop_slug, q=q, as_of=as_of_date)


@customer_requests_router.post("", response_model=CustomerRequestResponse, status_code=status.HTTP_201_CREATED)
def create_customer_request(
    payload: CustomerRequestCreate,
    current_user: UserRecord = Depends(require_permissions("billing:operate")),
    service: OperationsService = Depends(get_operations_service),
) -> CustomerRequestResponse:
    return service.create_customer_request(current_user, payload)


@customer_requests_router.get("", response_model=List[CustomerRequestResponse])
def list_customer_requests(
    current_user: UserRecord = Depends(require_permissions("sales:read")),
    service: OperationsService = Depends(get_operations_service),
) -> List[CustomerRequestResponse]:
    return service.list_customer_requests(current_user)
