import math
import os
import uuid
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional

from fastapi import status

from app.core.exceptions import AppException
from app.repositories.auth_repository import UserRecord
from app.repositories.catalog_repository import InventoryTxRecord, StockBatchRecord
from app.repositories.intelligence_repository import (
    BranchRecord,
    NotificationPreferenceRecord,
    NotificationRecord,
)
from app.schemas.intelligence import (
    BranchComparisonItem,
    BranchCreate,
    BranchResponse,
    BranchTransferRequest,
    CategoryDistributionItem,
    DailySalesPoint,
    DashboardResponse,
    DemandForecastResponse,
    ExcessiveInventoryItem,
    NotificationPreferenceItem,
    NotificationPreferencesUpdateRequest,
    NotificationResponse,
    NotificationScanSummary,
    PeriodSalesPoint,
    PrioritySellingBatchItem,
    ProductForecastItem,
    ProductMovementMetric,
    ProductProfitabilityItem,
    RecentTransactionSummary,
    ReorderRecommendation,
    StatusBreakdownItem,
)
from app.utils.notification_dispatcher import send_email_notification, send_whatsapp_notification


def _q2(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class IntelligenceService:
    """
    Domain Engine for:
    - Real-data Executive Dashboard KPIs, Charts & Business Insights (never fabricated)
    - Deterministic Reorder, Slow-Moving, Excessive-Stock & Priority-Batch Recommendations
    - Deduplicated Notification Scanner (In-App + SMTP/WhatsApp with preferences)
    - Multi-Branch Management & Inter-Branch FEFO Batch Transfers
    """

    def __init__(self, catalog_repo, sales_repo, intel_repo, auth_repo=None) -> None:
        self.catalog_repo = catalog_repo
        self.sales_repo = sales_repo
        self.intel_repo = intel_repo
        self.auth_repo = auth_repo

    def _require_shop(self, actor: UserRecord) -> str:
        if not actor.shop_id:
            raise AppException("Shop context required.", status_code=status.HTTP_403_FORBIDDEN)
        return actor.shop_id

    def get_dashboard(
        self,
        actor: UserRecord,
        branch_id: Optional[str] = None,
        as_of: Optional[date] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> DashboardResponse:
        shop_id = self._require_shop(actor)
        today = as_of or date.today()
        range_end = end_date
        range_start = start_date or ((end_date or today) - timedelta(days=30))

        products = self.catalog_repo.list_products(shop_id)
        categories = {c.id: c.name for c in self.catalog_repo.list_categories(shop_id)}
        batches = self.catalog_repo.list_batches(shop_id=shop_id, branch_id=branch_id)
        sales = self.sales_repo.list_sales(shop_id=shop_id, branch_id=branch_id)
        txs = self.catalog_repo.list_transactions(shop_id=shop_id, branch_id=branch_id)
        notifications = self.intel_repo.list_notifications(shop_id)

        stock_by_product = defaultdict(int)
        purchase_val_by_prod = defaultdict(Decimal)
        purchase_val = Decimal("0.00")
        selling_val = Decimal("0.00")
        expiring_soon_count = 0
        expired_count = 0
        fresh_count = 0
        expiry_loss = Decimal("0.00")
        at_risk_30d_val = Decimal("0.00")
        fresh_val = Decimal("0.00")
        priority_batches: List[PrioritySellingBatchItem] = []

        prod_map = {p.id: p for p in products}
        batch_cost_map = {b.id: b.purchase_price for b in batches}

        for b in batches:
            if b.qty_remaining <= 0:
                continue
            p = prod_map.get(b.product_id)
            if not p:
                continue
            cost_val = _q2(b.purchase_price * b.qty_remaining)
            if b.expiry_date is not None and b.expiry_date < today:
                expired_count += 1
                expiry_loss += cost_val
                continue
            if b.status != "active":
                continue

            stock_by_product[b.product_id] += b.qty_remaining
            purchase_val_by_prod[b.product_id] += cost_val
            purchase_val += cost_val
            selling_val += _q2(p.selling_price * b.qty_remaining)

            if b.expiry_date is not None:
                days_left = (b.expiry_date - today).days
                if days_left <= 30:
                    expiring_soon_count += 1
                    at_risk_30d_val += cost_val
                    if days_left <= 15:
                        priority_batches.append(
                            PrioritySellingBatchItem(
                                batch_id=b.id,
                                product_id=p.id,
                                product_name=p.name,
                                batch_number=b.batch_number,
                                qty_remaining=b.qty_remaining,
                                expiry_date=b.expiry_date,
                                days_until_expiry=days_left,
                            )
                        )
                else:
                    fresh_count += 1
                    fresh_val += cost_val
            else:
                fresh_count += 1
                fresh_val += cost_val

        priority_batches.sort(key=lambda item: item.days_until_expiry)

        low_stock_count = 0
        out_of_stock_count = 0
        healthy_stock_count = 0
        excessive_inventory: List[ExcessiveInventoryItem] = []

        for p in products:
            qty = stock_by_product[p.id]
            if qty == 0:
                out_of_stock_count += 1
            elif qty <= p.min_stock_threshold:
                low_stock_count += 1
            else:
                healthy_stock_count += 1

            if qty > p.max_stock_threshold:
                excess = qty - p.max_stock_threshold
                excessive_inventory.append(
                    ExcessiveInventoryItem(
                        product_id=p.id,
                        name=p.name,
                        sku=p.sku,
                        available_stock=qty,
                        max_stock_threshold=p.max_stock_threshold,
                        excess_units=excess,
                        immobilized_cost_value=_q2(p.purchase_price * excess),
                    )
                )

        damaged_loss = Decimal("0.00")
        for t in txs:
            if t.tx_type == "damaged" and t.qty_delta < 0:
                t_date = t.created_at.date()
                if t_date >= range_start and (range_end is None or t_date <= range_end):
                    unit_cost = batch_cost_map.get(t.stock_batch_id or "") or (
                        prod_map[t.product_id].purchase_price if t.product_id in prod_map else Decimal("0.00")
                    )
                    damaged_loss += unit_cost * abs(t.qty_delta)

        today_sales = Decimal("0.00")
        monthly_sales = Decimal("0.00")
        gross_profit = Decimal("0.00")
        daily_rev = defaultdict(lambda: [Decimal("0.00"), 0])
        weekly_rev = defaultdict(lambda: [Decimal("0.00"), 0])
        monthly_rev = defaultdict(lambda: [Decimal("0.00"), 0])
        units_sold_by_prod = defaultdict(int)
        rev_by_prod = defaultdict(Decimal)
        cogs_by_prod = defaultdict(Decimal)
        profit_by_prod = defaultdict(Decimal)

        for s in sales:
            s_date = s.created_at.date()
            if s_date == today or (as_of is not None and s_date == date.today()):
                today_sales += s.grand_total
            if s_date >= range_start and (range_end is None or s_date <= range_end):
                monthly_sales += s.grand_total
                d_key = s_date.isoformat()
                iso_year, iso_week, _ = s_date.isocalendar()
                w_key = f"{iso_year}-W{iso_week:02d}"
                m_key = s_date.strftime("%Y-%m")

                daily_rev[d_key][0] += s.grand_total
                daily_rev[d_key][1] += 1
                weekly_rev[w_key][0] += s.grand_total
                weekly_rev[w_key][1] += 1
                monthly_rev[m_key][0] += s.grand_total
                monthly_rev[m_key][1] += 1

                for item in s.items:
                    units_sold_by_prod[item.product_id] += item.quantity
                    rev_by_prod[item.product_id] += item.line_total
                    item_cogs = item.cost_price * item.quantity
                    item_profit = (item.unit_price - item.cost_price) * item.quantity - item.discount_amount
                    cogs_by_prod[item.product_id] += item_cogs
                    profit_by_prod[item.product_id] += item_profit
                    gross_profit += item_profit

        metrics = [
            ProductMovementMetric(
                product_id=p.id,
                name=p.name,
                sku=p.sku,
                units_sold=units_sold_by_prod[p.id],
                revenue=_q2(rev_by_prod[p.id]),
                available_stock=stock_by_product[p.id],
            )
            for p in products
        ]
        fast_movers = sorted([m for m in metrics if m.units_sold > 0], key=lambda m: m.units_sold, reverse=True)[:5]
        slow_movers = sorted(metrics, key=lambda m: (m.units_sold, -m.available_stock))[:5]
        zero_sales_list = [m for m in metrics if m.units_sold == 0]
        zero_sales_count = len(zero_sales_list)

        profitability: List[ProductProfitabilityItem] = []
        cat_agg = defaultdict(lambda: {"count": 0, "units": 0, "val": Decimal("0.00"), "rev": Decimal("0.00")})
        for p in products:
            cat_name = categories.get(p.category_id or "", "Uncategorized")
            cat_agg[cat_name]["count"] += 1
            cat_agg[cat_name]["units"] += stock_by_product[p.id]
            cat_agg[cat_name]["val"] += purchase_val_by_prod[p.id]
            cat_agg[cat_name]["rev"] += rev_by_prod[p.id]

            rev = _q2(rev_by_prod[p.id])
            cogs = _q2(cogs_by_prod[p.id])
            prof = _q2(profit_by_prod[p.id])
            margin = _q2((prof / rev) * Decimal("100")) if rev > 0 else Decimal("0.00")
            avg_stock = max(Decimal("1"), Decimal(stock_by_product[p.id] + units_sold_by_prod[p.id]) / Decimal("2"))
            turnover = _q2(Decimal(units_sold_by_prod[p.id]) / avg_stock)
            profitability.append(
                ProductProfitabilityItem(
                    product_id=p.id,
                    name=p.name,
                    sku=p.sku,
                    units_sold=units_sold_by_prod[p.id],
                    revenue=rev,
                    cogs=cogs,
                    gross_profit=prof,
                    margin_pct=margin,
                    stock_turnover=turnover,
                )
            )
        profitability.sort(key=lambda item: item.gross_profit, reverse=True)

        category_distribution = [
            CategoryDistributionItem(
                category_name=cname,
                product_count=vals["count"],
                stock_units=vals["units"],
                stock_value=_q2(vals["val"]),
                sales_revenue=_q2(vals["rev"]),
            )
            for cname, vals in sorted(cat_agg.items(), key=lambda kv: kv[1]["val"], reverse=True)
        ]

        stock_breakdown = [
            StatusBreakdownItem(status="Healthy", count=healthy_stock_count),
            StatusBreakdownItem(status="Low Stock", count=low_stock_count),
            StatusBreakdownItem(status="Out of Stock", count=out_of_stock_count),
        ]
        expiry_breakdown = [
            StatusBreakdownItem(status="Fresh (>30d)", count=fresh_count, value=_q2(fresh_val)),
            StatusBreakdownItem(status="Expiring ≤30d", count=expiring_soon_count, value=_q2(at_risk_30d_val)),
            StatusBreakdownItem(status="Expired", count=expired_count, value=_q2(expiry_loss)),
        ]

        recent_tx_summaries = [
            RecentTransactionSummary(
                id=t.id,
                product_name=prod_map[t.product_id].name if t.product_id in prod_map else "Product",
                tx_type=t.tx_type,
                qty_delta=t.qty_delta,
                balance_after=t.balance_after,
                notes=t.notes,
                created_at=t.created_at,
            )
            for t in txs[:8]
        ]

        recent_notifs = [
            NotificationResponse(
                id=n.id,
                shop_id=n.shop_id,
                branch_id=n.branch_id,
                notification_type=n.notification_type,
                severity=n.severity,
                title=n.title,
                message=n.message,
                dedup_key=n.dedup_key,
                is_read=n.is_read,
                created_at=n.created_at,
            )
            for n in notifications[:6]
        ]

        insights: List[str] = []
        if at_risk_30d_val > 0:
            insights.append(f"Your shop has ₹{_q2(at_risk_30d_val)} worth of inventory approaching expiry within 30 days.")
        if expiry_loss > 0:
            insights.append(f"₹{_q2(expiry_loss)} in expired batch cost requires shelf removal and write-off.")
        if zero_sales_count > 0:
            insights.append(f"{zero_sales_count} product(s) have not recorded a sale in the selected period.")
        if fast_movers:
            top = fast_movers[0]
            insights.append(f"Top seller: {top.name} ({top.units_sold} units sold, ₹{top.revenue} revenue).")
        if excessive_inventory:
            insights.append(f"{len(excessive_inventory)} SKU(s) exceed their maximum stock threshold.")

        return DashboardResponse(
            as_of_date=today,
            total_products=len(products),
            total_stock_quantity=sum(stock_by_product.values()),
            inventory_purchase_value=_q2(purchase_val),
            estimated_selling_value=_q2(selling_val),
            low_stock_count=low_stock_count,
            out_of_stock_count=out_of_stock_count,
            expiring_soon_count=expiring_soon_count,
            expired_count=expired_count,
            today_sales=_q2(today_sales),
            monthly_sales=_q2(monthly_sales),
            estimated_gross_profit=_q2(gross_profit),
            expiry_financial_loss=_q2(expiry_loss),
            damaged_stock_loss=_q2(damaged_loss),
            daily_sales_series=[
                DailySalesPoint(date=d, revenue=_q2(vals[0]), orders=vals[1])
                for d, vals in sorted(daily_rev.items())
            ],
            weekly_sales_series=[
                PeriodSalesPoint(label=w, revenue=_q2(vals[0]), orders=vals[1])
                for w, vals in sorted(weekly_rev.items())
            ],
            monthly_sales_series=[
                PeriodSalesPoint(label=m, revenue=_q2(vals[0]), orders=vals[1])
                for m, vals in sorted(monthly_rev.items())
            ],
            category_distribution=category_distribution,
            stock_status_breakdown=stock_breakdown,
            expiry_status_breakdown=expiry_breakdown,
            fast_moving_products=fast_movers,
            slow_moving_products=slow_movers,
            zero_sales_products=zero_sales_list[:10],
            product_profitability=profitability[:15],
            excessive_inventory=excessive_inventory,
            priority_selling_batches=priority_batches[:15],
            recent_transactions=recent_tx_summaries,
            recent_notifications=recent_notifs,
            business_insights=insights,
        )

    def get_reorder_recommendations(
        self, actor: UserRecord, branch_id: Optional[str] = None, as_of: Optional[date] = None
    ) -> List[ReorderRecommendation]:
        shop_id = self._require_shop(actor)
        today = as_of or date.today()
        window_start = today - timedelta(days=30)

        products = self.catalog_repo.list_products(shop_id)
        batches = self.catalog_repo.list_batches(shop_id=shop_id, branch_id=branch_id, status="active")
        sales = self.sales_repo.list_sales(shop_id=shop_id, branch_id=branch_id)
        suppliers = {s.id: s for s in self.catalog_repo.list_suppliers(shop_id)}

        stock_by_prod = defaultdict(int)
        for b in batches:
            if b.qty_remaining > 0 and (b.expiry_date is None or b.expiry_date >= today):
                stock_by_prod[b.product_id] += b.qty_remaining

        sold_30d = defaultdict(int)
        for s in sales:
            s_date = s.created_at.date()
            if s_date >= window_start:
                for item in s.items:
                    sold_30d[item.product_id] += item.quantity

        recs: List[ReorderRecommendation] = []
        for p in products:
            avail = stock_by_prod[p.id]
            avg_daily = _q2(Decimal(sold_30d[p.id]) / Decimal("30"))
            lead_time = suppliers[p.default_supplier_id].lead_time_days if p.default_supplier_id in suppliers else 3
            safety_stock = p.min_stock_threshold

            coverage: Optional[Decimal] = None
            if avg_daily > 0:
                coverage = _q2(Decimal(avail) / avg_daily)

            demand_target = math.ceil(float(avg_daily) * (lead_time + 14)) + safety_stock
            target_level = min(p.max_stock_threshold, max(safety_stock * 2, demand_target))
            order_qty = max(0, target_level - avail)

            needs_reorder = avail <= safety_stock or (coverage is not None and coverage <= Decimal(lead_time + 2))
            if not needs_reorder or order_qty <= 0:
                continue

            if avail == 0 or (coverage is not None and coverage <= Decimal(lead_time)):
                priority = "critical"
                reason = f"Stockout imminent (available {avail}, lead time {lead_time}d)."
            elif avail <= safety_stock:
                priority = "high"
                reason = f"Below minimum stock threshold ({avail} <= {safety_stock})."
            else:
                priority = "normal"
                reason = f"Estimated coverage ({coverage}d) approaching supplier lead time ({lead_time}d)."

            recs.append(
                ReorderRecommendation(
                    product_id=p.id,
                    name=p.name,
                    sku=p.sku,
                    available_stock=avail,
                    min_stock_threshold=safety_stock,
                    avg_daily_sales=avg_daily,
                    estimated_days_coverage=coverage,
                    lead_time_days=lead_time,
                    recommended_order_qty=order_qty,
                    priority=priority,
                    reason=reason,
                )
            )
        priority_rank = {"critical": 0, "high": 1, "normal": 2}
        return sorted(recs, key=lambda r: (priority_rank[r.priority], r.available_stock))

    def get_demand_forecast(
        self, actor: UserRecord, branch_id: Optional[str] = None, as_of: Optional[date] = None
    ) -> DemandForecastResponse:
        """
        Statistical demand forecasting, demand classification, anomaly detection,
        and MAE/RMSE backtest metrics using recorded daily sales (never alters deterministic stock rules).
        """
        shop_id = self._require_shop(actor)
        today = as_of or date.today()
        lookback = 30
        window_start = today - timedelta(days=lookback)

        products = self.catalog_repo.list_products(shop_id)
        sales = self.sales_repo.list_sales(shop_id=shop_id, branch_id=branch_id)

        daily_by_prod = defaultdict(lambda: defaultdict(int))
        for s in sales:
            s_date = s.created_at.date()
            if s_date >= window_start:
                for item in s.items:
                    daily_by_prod[item.product_id][s_date] += item.quantity

        items: List[ProductForecastItem] = []
        for p in products:
            series = [daily_by_prod[p.id].get(window_start + timedelta(days=offset), 0) for offset in range(lookback + 1)]
            total_units = sum(series)
            avg_daily = Decimal(total_units) / Decimal(len(series))

            if avg_daily >= Decimal("3"):
                demand_class = "fast"
            elif avg_daily >= Decimal("0.5"):
                demand_class = "steady"
            elif total_units > 0:
                demand_class = "slow"
            else:
                demand_class = "zero_demand"

            # Simple moving-average backtest (window=7) for MAE & RMSE
            mae_val: Optional[Decimal] = None
            rmse_val: Optional[Decimal] = None
            if total_units > 0 and len(series) >= 14:
                errors = []
                for idx in range(7, len(series)):
                    pred = sum(series[idx - 7 : idx]) / 7.0
                    errors.append(abs(series[idx] - pred))
                mae_val = _q2(Decimal(str(sum(errors) / len(errors))))
                rmse_val = _q2(Decimal(str(math.sqrt(sum(e * e for e in errors) / len(errors)))))

            # Weighted recent 7-day average vs 30-day average
            recent_7_avg = Decimal(sum(series[-7:])) / Decimal("7")
            blended_daily = (recent_7_avg * Decimal("0.6")) + (avg_daily * Decimal("0.4"))
            predicted_7d = _q2(blended_daily * Decimal("7"))

            # Z-score anomaly check on latest day
            mean_f = float(avg_daily)
            variance = sum((x - mean_f) ** 2 for x in series) / len(series)
            std_f = math.sqrt(variance)
            latest_val = series[-1]
            anomaly = std_f > 0 and latest_val > mean_f + 2.0 * std_f
            anomaly_note = (
                f"Spike detected ({latest_val} units vs {mean_f:.1f}/day avg)."
                if anomaly
                else None
            )

            items.append(
                ProductForecastItem(
                    product_id=p.id,
                    name=p.name,
                    sku=p.sku,
                    demand_class=demand_class,
                    predicted_next_7d_units=predicted_7d,
                    historical_daily_avg=_q2(avg_daily),
                    mae=mae_val,
                    rmse=rmse_val,
                    anomaly_detected=anomaly,
                    anomaly_note=anomaly_note,
                )
            )

        items.sort(key=lambda i: i.predicted_next_7d_units, reverse=True)
        return DemandForecastResponse(
            as_of_date=today,
            lookback_days=lookback,
            model_name="WeightedMovingAverage+ZScore",
            items=items,
        )

    # --- Deduplicated Notification Scanner & Preferences ---

    def _dispatch_external_alerts(
        self,
        actor: UserRecord,
        new_alerts: List[NotificationRecord],
        prefs_map: dict[str, NotificationPreferenceRecord],
    ) -> List[str]:
        channels = ["in_app"]
        if not new_alerts:
            return channels

        email_alerts = [
            n for n in new_alerts if prefs_map.get(n.notification_type, NotificationPreferenceRecord(actor.id, n.shop_id, n.notification_type)).email_enabled
        ]
        wa_alerts = [
            n for n in new_alerts if prefs_map.get(n.notification_type, NotificationPreferenceRecord(actor.id, n.shop_id, n.notification_type)).whatsapp_enabled
        ]

        if os.getenv("SMTP_HOST") and email_alerts:
            summary = "\n".join(f"- [{a.severity.upper()}] {a.title}: {a.message}" for a in email_alerts)
            if send_email_notification(actor.email, f"SmartRetail Alert Summary ({len(email_alerts)} new)", summary):
                channels.append("smtp_email")

        if os.getenv("WHATSAPP_API_TOKEN") and wa_alerts and actor.phone:
            summary = "\n".join(f"- {a.title}" for a in wa_alerts[:5])
            if send_whatsapp_notification(actor.phone, f"SmartRetail Alerts:\n{summary}"):
                channels.append("whatsapp")

        return channels

    def run_notification_scan(
        self, actor: UserRecord, as_of: Optional[date] = None
    ) -> NotificationScanSummary:
        shop_id = self._require_shop(actor)
        today = as_of or date.today()
        created = 0
        skipped = 0
        new_records: List[NotificationRecord] = []

        prefs_list = self.intel_repo.get_preferences(actor.id, shop_id)
        prefs_map = {p.notification_type: p for p in prefs_list}

        products = {p.id: p for p in self.catalog_repo.list_products(shop_id)}
        batches = self.catalog_repo.list_batches(shop_id=shop_id)
        branches = [branch for branch in self.intel_repo.list_branches(shop_id) if branch.is_active]
        stock_by_branch_product = defaultdict(int)

        for b in batches:
            if b.qty_remaining <= 0:
                continue
            p = products.get(b.product_id)
            if not p:
                continue
            if b.expiry_date is not None:
                days = (b.expiry_date - today).days
                if days < 0:
                    rec = NotificationRecord(
                        id=str(uuid.uuid4()), shop_id=shop_id, branch_id=b.branch_id,
                        notification_type="product_expired", severity="critical",
                        title=f"Expired batch: {p.name} ({b.batch_number})",
                        message=f"{b.qty_remaining} units expired on {b.expiry_date.isoformat()}. Blocked from POS.",
                        dedup_key=f"expired:{b.id}",
                    )
                    if self.intel_repo.create_notification_if_new(rec):
                        created += 1
                        new_records.append(rec)
                    else:
                        skipped += 1
                    continue
                elif days <= 30:
                    if days == 0:
                        bucket = "today"
                    elif days <= 3:
                        bucket = "3d"
                    elif days <= 7:
                        bucket = "7d"
                    elif days <= 15:
                        bucket = "15d"
                    else:
                        bucket = "30d"
                    rec = NotificationRecord(
                        id=str(uuid.uuid4()), shop_id=shop_id, branch_id=b.branch_id,
                        notification_type="expiry_warning", severity="warning" if days > 3 else "critical",
                        title=f"Expiring soon ({bucket}): {p.name}",
                        message=f"Batch {b.batch_number} ({b.qty_remaining} units) expires on {b.expiry_date.isoformat()}.",
                        dedup_key=f"expiry:{b.id}:{bucket}",
                    )
                    if self.intel_repo.create_notification_if_new(rec):
                        created += 1
                        new_records.append(rec)
                    else:
                        skipped += 1
            if (
                b.status == "active"
                and (b.expiry_date is None or b.expiry_date >= today)
            ):
                stock_by_branch_product[(b.branch_id, b.product_id)] += b.qty_remaining

        for p in products.values():
            product_branches = branches or [None]
            for branch in product_branches:
                branch_id = branch.id if branch else None
                qty = stock_by_branch_product[(branch_id, p.id)]
                branch_label = f" at {branch.name}" if branch else ""
                branch_key = branch_id or "shop"
                if qty == 0:
                    rec = NotificationRecord(
                        id=str(uuid.uuid4()), shop_id=shop_id, branch_id=branch_id,
                        notification_type="out_of_stock", severity="critical",
                        title=f"Out of stock: {p.name}{branch_label}",
                        message=f"{p.name} ({p.sku}) has 0 sellable units available{branch_label}.",
                        dedup_key=f"oos:{p.id}:{branch_key}:{today.isoformat()}",
                    )
                elif qty <= p.min_stock_threshold:
                    rec = NotificationRecord(
                        id=str(uuid.uuid4()), shop_id=shop_id, branch_id=branch_id,
                        notification_type="low_stock", severity="warning",
                        title=f"Low stock: {p.name}{branch_label}",
                        message=f"{p.name} has {qty} units left (minimum threshold {p.min_stock_threshold}){branch_label}.",
                        dedup_key=f"low_stock:{p.id}:{branch_key}:{today.isoformat()}",
                    )
                else:
                    continue
                if self.intel_repo.create_notification_if_new(rec):
                    created += 1
                    new_records.append(rec)
                else:
                    skipped += 1

        channels = self._dispatch_external_alerts(actor, new_records, prefs_map)
        return NotificationScanSummary(
            created_count=created, skipped_duplicates=skipped, channels_dispatched=channels
        )

    def get_notification_preferences(self, actor: UserRecord) -> List[NotificationPreferenceItem]:
        shop_id = self._require_shop(actor)
        rows = self.intel_repo.get_preferences(actor.id, shop_id)
        return [
            NotificationPreferenceItem(
                notification_type=r.notification_type,
                in_app_enabled=r.in_app_enabled,
                email_enabled=r.email_enabled,
                whatsapp_enabled=r.whatsapp_enabled,
            )
            for r in rows
        ]

    def update_notification_preferences(
        self, actor: UserRecord, payload: NotificationPreferencesUpdateRequest
    ) -> List[NotificationPreferenceItem]:
        shop_id = self._require_shop(actor)
        recs = [
            NotificationPreferenceRecord(
                user_id=actor.id,
                shop_id=shop_id,
                notification_type=item.notification_type,
                in_app_enabled=item.in_app_enabled,
                email_enabled=item.email_enabled,
                whatsapp_enabled=item.whatsapp_enabled,
            )
            for item in payload.preferences
        ]
        saved = self.intel_repo.upsert_preferences(actor.id, shop_id, recs)
        return [
            NotificationPreferenceItem(
                notification_type=r.notification_type,
                in_app_enabled=r.in_app_enabled,
                email_enabled=r.email_enabled,
                whatsapp_enabled=r.whatsapp_enabled,
            )
            for r in saved
        ]

    def list_notifications(self, actor: UserRecord, unread_only: bool = False) -> List[NotificationResponse]:
        shop_id = self._require_shop(actor)
        return [
            NotificationResponse(
                id=n.id, shop_id=n.shop_id, branch_id=n.branch_id,
                notification_type=n.notification_type, severity=n.severity,
                title=n.title, message=n.message, dedup_key=n.dedup_key,
                is_read=n.is_read, created_at=n.created_at,
            )
            for n in self.intel_repo.list_notifications(shop_id, unread_only=unread_only)
        ]

    def mark_notification_read(self, actor: UserRecord, notification_id: str) -> NotificationResponse:
        shop_id = self._require_shop(actor)
        n = self.intel_repo.mark_read(shop_id, notification_id)
        if not n:
            raise AppException("Notification not found.", status_code=status.HTTP_404_NOT_FOUND)
        return NotificationResponse(
            id=n.id, shop_id=n.shop_id, branch_id=n.branch_id,
            notification_type=n.notification_type, severity=n.severity,
            title=n.title, message=n.message, dedup_key=n.dedup_key,
            is_read=n.is_read, created_at=n.created_at,
        )

    def mark_all_read(self, actor: UserRecord) -> dict:
        shop_id = self._require_shop(actor)
        return {"updated_count": self.intel_repo.mark_all_read(shop_id)}

    # --- Multi-Branch Management & Transfers ---

    def create_branch(self, actor: UserRecord, payload: BranchCreate) -> BranchResponse:
        shop_id = self._require_shop(actor)
        existing = self.intel_repo.list_branches(shop_id)
        if any(b.code.upper() == payload.code.strip().upper() for b in existing):
            raise AppException("Branch code already exists.", status_code=status.HTTP_409_CONFLICT)
        rec = BranchRecord(
            id=str(uuid.uuid4()), shop_id=shop_id, name=payload.name.strip(),
            code=payload.code.strip().upper(), address=payload.address, phone=payload.phone,
            is_main=False, is_active=True,
        )
        saved = self.intel_repo.create_branch(rec)
        return BranchResponse(**saved.__dict__)

    def list_branches(self, actor: UserRecord) -> List[BranchResponse]:
        shop_id = self._require_shop(actor)
        return [BranchResponse(**b.__dict__) for b in self.intel_repo.list_branches(shop_id)]

    def transfer_stock_between_branches(
        self, actor: UserRecord, payload: BranchTransferRequest
    ) -> dict:
        shop_id = self._require_shop(actor)
        source_batch = self.catalog_repo.get_batch(shop_id, payload.source_batch_id)
        if not source_batch:
            raise AppException("Source stock batch not found.", status_code=status.HTTP_404_NOT_FOUND)
        target_branch = self.intel_repo.get_branch(shop_id, payload.target_branch_id)
        if not target_branch:
            raise AppException("Target branch not found.", status_code=status.HTTP_404_NOT_FOUND)
        if source_batch.branch_id == target_branch.id:
            raise AppException("Source and target branch must be different.", status_code=status.HTTP_400_BAD_REQUEST)
        if source_batch.qty_remaining < payload.quantity:
            raise AppException("Insufficient batch quantity for transfer.", status_code=status.HTTP_400_BAD_REQUEST)

        source_batch.qty_remaining -= payload.quantity
        if source_batch.qty_remaining == 0:
            source_batch.status = "depleted"
        self.catalog_repo.save_batch(source_batch)

        dest_batch = StockBatchRecord(
            id=str(uuid.uuid4()),
            shop_id=shop_id,
            branch_id=target_branch.id,
            product_id=source_batch.product_id,
            supplier_id=source_batch.supplier_id,
            batch_number=f"{source_batch.batch_number}-TRF-{uuid.uuid4().hex[:4].upper()}",
            qty_received=payload.quantity,
            qty_remaining=payload.quantity,
            purchase_date=source_batch.purchase_date,
            mfg_date=source_batch.mfg_date,
            expiry_date=source_batch.expiry_date,
            purchase_price=source_batch.purchase_price,
            status=source_batch.status if source_batch.status != "depleted" else "active",
        )
        self.catalog_repo.save_batch(dest_batch)

        transfer_ref = str(uuid.uuid4())
        self.catalog_repo.add_transaction(
            InventoryTxRecord(
                id=str(uuid.uuid4()), shop_id=shop_id, branch_id=source_batch.branch_id,
                product_id=source_batch.product_id, stock_batch_id=source_batch.id,
                actor_user_id=actor.id, tx_type="transfer_out", qty_delta=-payload.quantity,
                balance_after=source_batch.qty_remaining, reference_type="branch_transfer",
                reference_id=transfer_ref, notes=payload.notes,
            )
        )
        self.catalog_repo.add_transaction(
            InventoryTxRecord(
                id=str(uuid.uuid4()), shop_id=shop_id, branch_id=target_branch.id,
                product_id=dest_batch.product_id, stock_batch_id=dest_batch.id,
                actor_user_id=actor.id, tx_type="transfer_in", qty_delta=payload.quantity,
                balance_after=dest_batch.qty_remaining, reference_type="branch_transfer",
                reference_id=transfer_ref, notes=payload.notes,
            )
        )
        return {
            "transfer_id": transfer_ref,
            "source_batch_remaining": source_batch.qty_remaining,
            "destination_batch_id": dest_batch.id,
            "destination_branch_id": target_branch.id,
            "quantity_transferred": payload.quantity,
            "preserved_expiry_date": dest_batch.expiry_date.isoformat() if dest_batch.expiry_date else None,
        }

    def compare_branches(self, actor: UserRecord) -> List[BranchComparisonItem]:
        shop_id = self._require_shop(actor)
        branches = self.intel_repo.list_branches(shop_id)
        today = date.today()
        results: List[BranchComparisonItem] = []

        for br in branches:
            batches = self.catalog_repo.list_batches(shop_id=shop_id, branch_id=br.id, status="active")
            active_units = 0
            inv_val = Decimal("0.00")
            for b in batches:
                if b.qty_remaining > 0 and (b.expiry_date is None or b.expiry_date >= today):
                    active_units += b.qty_remaining
                    inv_val += b.purchase_price * b.qty_remaining
            sales = self.sales_repo.list_sales(shop_id=shop_id, branch_id=br.id)
            total_rev = sum((s.grand_total for s in sales), Decimal("0.00"))
            results.append(
                BranchComparisonItem(
                    branch_id=br.id,
                    branch_name=br.name,
                    branch_code=br.code,
                    active_stock_units=active_units,
                    inventory_purchase_value=_q2(inv_val),
                    total_sales_revenue=_q2(total_rev),
                    sales_count=len(sales),
                )
            )
        return results
