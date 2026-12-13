import uuid
from datetime import date, datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.api.deps import (
    get_auth_service,
    get_reports_service,
    require_permissions,
    require_roles,
)
from app.core.exceptions import AppException
from app.repositories.auth_repository import AuditLogRecord, UserRecord
from app.schemas.auth import AuditLogResponse
from app.services.auth_service import AuthService
from app.services.reports_service import ReportsService

reports_router = APIRouter()
admin_router = APIRouter()


class ToggleStatusRequest(BaseModel):
    is_active: bool


@reports_router.get("/audit-logs/shop", response_model=List[AuditLogResponse])
def shop_audit_logs(
    limit: int = 100,
    current_user: UserRecord = Depends(require_permissions("reports:export")),
    auth_service: AuthService = Depends(get_auth_service),
) -> List[AuditLogResponse]:
    if not current_user.shop_id:
        raise AppException("Shop context required.", status_code=status.HTTP_403_FORBIDDEN)
    logs = auth_service.repo.list_audit_logs(shop_id=current_user.shop_id, limit=min(limit, 250))
    return [
        AuditLogResponse(
            id=l.id,
            shop_id=l.shop_id,
            actor_user_id=l.actor_user_id,
            action=l.action,
            resource_type=l.resource_type,
            resource_id=l.resource_id,
            before_json=l.before_json,
            after_json=l.after_json,
            created_at=l.created_at,
        )
        for l in logs
    ]


@reports_router.get("/{report_type}")
def generate_report(
    report_type: str,
    export_format: str = "json",
    as_of_date: Optional[date] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    category_id: Optional[str] = None,
    current_user: UserRecord = Depends(require_permissions("reports:export")),
    service: ReportsService = Depends(get_reports_service),
):
    rows = service.build_report_rows(
        current_user,
        report_type,
        as_of=as_of_date,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
    )
    fmt = export_format.lower()
    if fmt == "csv":
        csv_text = service.to_csv(rows)
        return Response(
            content=csv_text,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="smartretail-{report_type}.csv"'},
        )
    if fmt in ("xlsx", "excel"):
        xlsx_bytes = service.to_xlsx(rows, sheet_name=report_type.title())
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="smartretail-{report_type}.xlsx"'},
        )
    if fmt == "pdf":
        pdf_bytes = service.to_pdf(f"SmartRetail Report - {report_type.replace('_', ' ').title()}", rows)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="smartretail-{report_type}.pdf"'},
        )
    return {
        "report_type": report_type,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "row_count": len(rows),
        "rows": rows,
    }


@admin_router.get("/overview")
def super_admin_overview(
    _admin: UserRecord = Depends(require_roles(["super_admin"])),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    """
    Platform-level metrics only. Never exposes private shop customer data,
    supplier details, or internal purchase pricing.
    """
    stats = auth_service.repo.get_platform_stats()
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "platform_metrics": {
            **stats,
            "data_isolation_policy": "strict_shop_tenant_scoping",
        },
    }


@admin_router.get("/shops")
def list_platform_shops(
    _admin: UserRecord = Depends(require_roles(["super_admin"])),
    auth_service: AuthService = Depends(get_auth_service),
) -> list:
    shops = auth_service.repo.list_all_shops()
    users = auth_service.repo.list_all_users()
    return [
        {
            "id": s.id,
            "name": s.name,
            "slug": s.slug,
            "business_type": s.business_type,
            "is_active": s.is_active,
            "user_count": sum(1 for u in users if u.shop_id == s.id),
            "created_at": s.created_at.isoformat(),
        }
        for s in shops
    ]


@admin_router.patch("/shops/{shop_id}/status")
def toggle_shop_status(
    shop_id: str,
    payload: ToggleStatusRequest,
    admin: UserRecord = Depends(require_roles(["super_admin"])),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    updated = auth_service.repo.set_shop_active(shop_id, payload.is_active)
    if not updated:
        raise AppException("Shop not found.", status_code=status.HTTP_404_NOT_FOUND)
    auth_service.repo.add_audit_log(
        AuditLogRecord(
            id=str(uuid.uuid4()),
            shop_id=updated.id,
            actor_user_id=admin.id,
            action="admin_shop_status_changed",
            resource_type="shop",
            resource_id=updated.id,
            after_json={"is_active": updated.is_active},
        )
    )
    return {"id": updated.id, "name": updated.name, "is_active": updated.is_active}


@admin_router.get("/users")
def list_platform_users(
    _admin: UserRecord = Depends(require_roles(["super_admin"])),
    auth_service: AuthService = Depends(get_auth_service),
) -> list:
    users = auth_service.repo.list_all_users()
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role_name,
            "shop_id": u.shop_id,
            "shop_name": u.shop_name,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@admin_router.patch("/users/{user_id}/status")
def toggle_user_status(
    user_id: str,
    payload: ToggleStatusRequest,
    admin: UserRecord = Depends(require_roles(["super_admin"])),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    if user_id == admin.id and not payload.is_active:
        raise AppException("Cannot deactivate your own Super Admin account.", status_code=status.HTTP_400_BAD_REQUEST)
    updated = auth_service.repo.set_user_active(user_id, payload.is_active)
    if not updated:
        raise AppException("User not found.", status_code=status.HTTP_404_NOT_FOUND)
    if not payload.is_active:
        auth_service.repo.revoke_all_user_refresh_tokens(updated.id)
    auth_service.repo.add_audit_log(
        AuditLogRecord(
            id=str(uuid.uuid4()),
            shop_id=updated.shop_id,
            actor_user_id=admin.id,
            action="admin_user_status_changed",
            resource_type="user",
            resource_id=updated.id,
            after_json={"is_active": updated.is_active},
        )
    )
    return {"id": updated.id, "email": updated.email, "is_active": updated.is_active}


@admin_router.get("/audit-logs", response_model=List[AuditLogResponse])
def list_platform_audit_logs(
    limit: int = 100,
    _admin: UserRecord = Depends(require_roles(["super_admin"])),
    auth_service: AuthService = Depends(get_auth_service),
) -> List[AuditLogResponse]:
    logs = auth_service.repo.list_audit_logs(limit=min(limit, 300))
    return [
        AuditLogResponse(
            id=l.id,
            shop_id=l.shop_id,
            actor_user_id=l.actor_user_id,
            action=l.action,
            resource_type=l.resource_type,
            resource_id=l.resource_id,
            before_json=l.before_json,
            after_json=l.after_json,
            created_at=l.created_at,
        )
        for l in logs
    ]
