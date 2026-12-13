from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, status

from app.api.deps import get_intelligence_service, require_permissions
from app.repositories.auth_repository import UserRecord
from app.schemas.intelligence import (
    BranchComparisonItem,
    BranchCreate,
    BranchResponse,
    BranchTransferRequest,
    DashboardResponse,
    DemandForecastResponse,
    NotificationPreferenceItem,
    NotificationPreferencesUpdateRequest,
    NotificationResponse,
    NotificationScanSummary,
    ReorderRecommendation,
)
from app.services.intelligence_service import IntelligenceService

analytics_router = APIRouter()
alerts_router = APIRouter()
notifications_router = APIRouter()
branches_router = APIRouter()


@analytics_router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    branch_id: Optional[str] = None,
    as_of_date: Optional[date] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: UserRecord = Depends(require_permissions("analytics:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> DashboardResponse:
    return service.get_dashboard(
        current_user,
        branch_id=branch_id,
        as_of=as_of_date,
        start_date=start_date,
        end_date=end_date,
    )


@analytics_router.get("/forecast", response_model=DemandForecastResponse)
def get_demand_forecast(
    branch_id: Optional[str] = None,
    as_of_date: Optional[date] = None,
    current_user: UserRecord = Depends(require_permissions("analytics:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> DemandForecastResponse:
    return service.get_demand_forecast(current_user, branch_id=branch_id, as_of=as_of_date)


@alerts_router.get("/reorder-recommendations", response_model=List[ReorderRecommendation])
def get_reorder_recommendations(
    branch_id: Optional[str] = None,
    as_of_date: Optional[date] = None,
    current_user: UserRecord = Depends(require_permissions("inventory:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> List[ReorderRecommendation]:
    return service.get_reorder_recommendations(current_user, branch_id=branch_id, as_of=as_of_date)


@notifications_router.get("", response_model=List[NotificationResponse])
def list_notifications(
    unread_only: bool = False,
    current_user: UserRecord = Depends(require_permissions("notifications:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> List[NotificationResponse]:
    return service.list_notifications(current_user, unread_only=unread_only)


@notifications_router.get("/preferences", response_model=List[NotificationPreferenceItem])
def get_notification_preferences(
    current_user: UserRecord = Depends(require_permissions("notifications:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> List[NotificationPreferenceItem]:
    return service.get_notification_preferences(current_user)


@notifications_router.put("/preferences", response_model=List[NotificationPreferenceItem])
def update_notification_preferences(
    payload: NotificationPreferencesUpdateRequest,
    current_user: UserRecord = Depends(require_permissions("notifications:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> List[NotificationPreferenceItem]:
    return service.update_notification_preferences(current_user, payload)


@notifications_router.post("/scan", response_model=NotificationScanSummary)
def trigger_notification_scan(
    as_of_date: Optional[date] = None,
    current_user: UserRecord = Depends(require_permissions("notifications:manage")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> NotificationScanSummary:
    return service.run_notification_scan(current_user, as_of=as_of_date)


@notifications_router.patch("/{notification_id}/read", response_model=NotificationResponse)
def mark_notification_read(
    notification_id: str,
    current_user: UserRecord = Depends(require_permissions("notifications:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> NotificationResponse:
    return service.mark_notification_read(current_user, notification_id)


@notifications_router.post("/mark-all-read")
def mark_all_notifications_read(
    current_user: UserRecord = Depends(require_permissions("notifications:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> dict:
    return service.mark_all_read(current_user)


@branches_router.get("", response_model=List[BranchResponse])
def list_branches(
    current_user: UserRecord = Depends(require_permissions("inventory:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> List[BranchResponse]:
    return service.list_branches(current_user)


@branches_router.post("", response_model=BranchResponse, status_code=status.HTTP_201_CREATED)
def create_branch(
    payload: BranchCreate,
    current_user: UserRecord = Depends(require_permissions("branches:manage")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> BranchResponse:
    return service.create_branch(current_user, payload)


@branches_router.post("/transfer")
def transfer_stock(
    payload: BranchTransferRequest,
    current_user: UserRecord = Depends(require_permissions("inventory:write")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> dict:
    return service.transfer_stock_between_branches(current_user, payload)


@branches_router.get("/comparison", response_model=List[BranchComparisonItem])
def compare_branches(
    current_user: UserRecord = Depends(require_permissions("analytics:read")),
    service: IntelligenceService = Depends(get_intelligence_service),
) -> List[BranchComparisonItem]:
    return service.compare_branches(current_user)
