from typing import Callable, Iterable

from fastapi import Depends, Header, status

from app.core.database import get_db
from app.core.exceptions import AppException
from app.core.security import ROLE_PERMISSIONS, decode_access_token
from app.repositories.auth_repository import SQLAlchemyAuthRepository, UserRecord
from app.repositories.intelligence_repository import SQLAlchemyIntelligenceRepository
from app.repositories.sales_repository import SQLAlchemySalesRepository
from app.repositories.sqlalchemy_catalog_repository import SQLAlchemyCatalogRepository
from app.services.auth_service import AuthService
from app.services.catalog_service import CatalogService
from app.services.intelligence_service import IntelligenceService
from app.services.operations_service import OperationsService
from app.services.reports_service import ReportsService


def get_auth_service(db=Depends(get_db)) -> AuthService:
    return AuthService(SQLAlchemyAuthRepository(db))


def get_catalog_service(db=Depends(get_db)) -> CatalogService:
    return CatalogService(SQLAlchemyCatalogRepository(db))


def get_operations_service(db=Depends(get_db)) -> OperationsService:
    return OperationsService(
        SQLAlchemyCatalogRepository(db),
        SQLAlchemySalesRepository(db),
        SQLAlchemyAuthRepository(db),
    )


def get_intelligence_service(db=Depends(get_db)) -> IntelligenceService:
    return IntelligenceService(
        SQLAlchemyCatalogRepository(db),
        SQLAlchemySalesRepository(db),
        SQLAlchemyIntelligenceRepository(db),
        SQLAlchemyAuthRepository(db),
    )


def get_reports_service(db=Depends(get_db)) -> ReportsService:
    return ReportsService(SQLAlchemyCatalogRepository(db), SQLAlchemySalesRepository(db))


def get_current_user(
    authorization: str | None = Header(default=None),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserRecord:
    if not authorization or not authorization.startswith("Bearer "):
        raise AppException(
            "Missing or invalid Authorization header.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="UNAUTHORIZED",
        )
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_access_token(token)
    except ValueError as exc:
        raise AppException(
            str(exc),
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="INVALID_TOKEN",
        ) from exc

    user = auth_service.repo.get_user_by_id(payload["sub"])
    if user is None or not user.is_active:
        raise AppException(
            "Authenticated user not found or inactive.",
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="UNAUTHORIZED",
        )
    return user


def require_permissions(*required_permissions: str) -> Callable:
    def _guard(current_user: UserRecord = Depends(get_current_user)) -> UserRecord:
        user_perms = ROLE_PERMISSIONS.get(current_user.role_name, frozenset())
        missing = [p for p in required_permissions if p not in user_perms]
        if missing:
            raise AppException(
                "Insufficient permissions for this action.",
                status_code=status.HTTP_403_FORBIDDEN,
                error_code="FORBIDDEN",
            )
        return current_user

    return _guard


def require_roles(allowed_roles: Iterable[str]) -> Callable:
    allowed = frozenset(allowed_roles)

    def _guard(current_user: UserRecord = Depends(get_current_user)) -> UserRecord:
        if current_user.role_name not in allowed:
            raise AppException(
                "Role not authorized for this resource.",
                status_code=status.HTTP_403_FORBIDDEN,
                error_code="FORBIDDEN",
            )
        return current_user

    return _guard
