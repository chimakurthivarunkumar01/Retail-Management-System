"""
Background scheduler for automated SmartRetail expiry and low-stock monitoring.
Runs via APScheduler in-process (or can be dispatched by Celery Beat in multi-worker deployments).
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def run_scheduled_scan_once() -> None:
    """Execute deduplicated expiry & low-stock alert scan for all active shops."""
    from app.core.database import SessionLocal
    from app.repositories.auth_repository import SQLAlchemyAuthRepository
    from app.repositories.intelligence_repository import SQLAlchemyIntelligenceRepository
    from app.repositories.sales_repository import SQLAlchemySalesRepository
    from app.repositories.sqlalchemy_catalog_repository import SQLAlchemyCatalogRepository
    from app.services.intelligence_service import IntelligenceService

    if SessionLocal is None:
        return

    db = SessionLocal()
    try:
        auth_repo = SQLAlchemyAuthRepository(db)
        catalog_repo = SQLAlchemyCatalogRepository(db)
        sales_repo = SQLAlchemySalesRepository(db)
        intel_repo = SQLAlchemyIntelligenceRepository(db)
        intel_service = IntelligenceService(catalog_repo, sales_repo, intel_repo, auth_repo)

        shops = [s for s in auth_repo.list_all_shops() if s.is_active]
        for shop in shops:
            users = auth_repo.list_users_by_shop(shop.id)
            owner = next((u for u in users if u.role_name == "shop_owner" and u.is_active), None)
            actor = owner or (users[0] if users else None)
            if actor:
                intel_service.run_notification_scan(actor)
    except Exception as exc:
        logger.warning("Scheduled scan skipped or failed: %s", exc)
    finally:
        db.close()


def start_background_scheduler() -> Optional[object]:
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
    except ImportError:
        logger.info("APScheduler not installed; background jobs will run via API trigger.")
        return None

    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        run_scheduled_scan_once,
        trigger="interval",
        hours=6,
        id="smartretail_expiry_stock_scan",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler
