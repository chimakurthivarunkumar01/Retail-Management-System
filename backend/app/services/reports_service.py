import csv
import io
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional

from fastapi import status

from app.core.exceptions import AppException
from app.repositories.auth_repository import UserRecord
from app.utils.export_utils import rows_to_pdf_bytes, rows_to_xlsx_bytes


def _q2(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class ReportsService:
    """Generates CSV, Excel (.xlsx), PDF, and JSON operational & financial reports."""

    def __init__(self, catalog_repo, sales_repo) -> None:
        self.catalog_repo = catalog_repo
        self.sales_repo = sales_repo

    def _require_shop(self, actor: UserRecord) -> str:
        if not actor.shop_id:
            raise AppException("Shop context required.", status_code=status.HTTP_403_FORBIDDEN)
        return actor.shop_id

    def build_report_rows(
        self,
        actor: UserRecord,
        report_type: str,
        as_of: Optional[date] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        category_id: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        shop_id = self._require_shop(actor)
        today = as_of or date.today()
        all_products = self.catalog_repo.list_products(shop_id)
        products = [p for p in all_products if not category_id or p.category_id == category_id]
        prod_map = {p.id: p for p in products}
        all_prod_map = {p.id: p for p in all_products}

        batches = self.catalog_repo.list_batches(shop_id=shop_id)
        if category_id:
            batches = [b for b in batches if b.product_id in prod_map]

        sales = self.sales_repo.list_sales(shop_id=shop_id)
        if start_date:
            sales = [s for s in sales if s.created_at.date() >= start_date]
        if end_date:
            sales = [s for s in sales if s.created_at.date() <= end_date]

        if report_type == "inventory":
            rows = []
            for p in products:
                active_qty = sum(
                    b.qty_remaining
                    for b in batches
                    if b.product_id == p.id
                    and b.status == "active"
                    and (b.expiry_date is None or b.expiry_date >= today)
                )
                rows.append({
                    "sku": p.sku,
                    "product_name": p.name,
                    "unit": p.unit,
                    "available_stock": str(active_qty),
                    "min_threshold": str(p.min_stock_threshold),
                    "purchase_price": str(p.purchase_price),
                    "selling_price": str(p.selling_price),
                    "inventory_cost_value": str(_q2(p.purchase_price * active_qty)),
                    "estimated_selling_value": str(_q2(p.selling_price * active_qty)),
                })
            return rows

        if report_type == "expiry":
            rows = []
            for b in batches:
                if b.expiry_date is None or b.qty_remaining <= 0:
                    continue
                if start_date and b.expiry_date < start_date:
                    continue
                if end_date and b.expiry_date > end_date:
                    continue
                p = prod_map.get(b.product_id)
                days = (b.expiry_date - today).days
                rows.append({
                    "sku": p.sku if p else "",
                    "product_name": p.name if p else "",
                    "batch_number": b.batch_number,
                    "expiry_date": b.expiry_date.isoformat(),
                    "days_until_expiry": str(days),
                    "qty_remaining": str(b.qty_remaining),
                    "at_risk_cost_value": str(_q2(b.purchase_price * b.qty_remaining)),
                    "status": "expired" if days < 0 else b.status,
                })
            return rows

        if report_type == "sales":
            rows = []
            for s in sales:
                items = [i for i in s.items if not category_id or i.product_id in prod_map]
                if category_id and not items:
                    continue
                rows.append({
                    "invoice_number": s.invoice_number,
                    "date": s.created_at.date().isoformat(),
                    "subtotal": str(s.subtotal),
                    "discount_total": str(s.discount_total),
                    "tax_total": str(s.tax_total),
                    "grand_total": str(s.grand_total),
                    "payment_status": s.payment_status,
                })
            return rows

        if report_type == "purchase":
            orders = self.catalog_repo.list_purchase_orders(shop_id)
            if start_date:
                orders = [o for o in orders if o.order_date >= start_date]
            if end_date:
                orders = [o for o in orders if o.order_date <= end_date]
            suppliers = {s.id: s.name for s in self.catalog_repo.list_suppliers(shop_id)}
            return [
                {
                    "po_number": o.po_number,
                    "supplier": suppliers.get(o.supplier_id, o.supplier_id),
                    "order_date": o.order_date.isoformat(),
                    "status": o.status,
                    "total_amount": str(_q2(o.total_amount)),
                    "invoice_number": o.invoice_number or "",
                }
                for o in orders
            ]

        if report_type == "supplier":
            suppliers = self.catalog_repo.list_suppliers(shop_id)
            orders = self.catalog_repo.list_purchase_orders(shop_id)
            rows = []
            for s in suppliers:
                sup_orders = [o for o in orders if o.supplier_id == s.id]
                total_spend = sum((o.total_amount for o in sup_orders), Decimal("0.00"))
                rows.append({
                    "supplier_name": s.name,
                    "company_name": s.company_name or "",
                    "lead_time_days": str(s.lead_time_days),
                    "total_orders": str(len(sup_orders)),
                    "total_spend": str(_q2(total_spend)),
                    "email": s.email or "",
                    "phone": s.phone or "",
                })
            return rows

        if report_type == "low_stock":
            rows = []
            for p in products:
                active_qty = sum(
                    b.qty_remaining
                    for b in batches
                    if b.product_id == p.id
                    and b.status == "active"
                    and (b.expiry_date is None or b.expiry_date >= today)
                )
                if active_qty <= p.min_stock_threshold:
                    rows.append({
                        "sku": p.sku,
                        "product_name": p.name,
                        "available_stock": str(active_qty),
                        "min_threshold": str(p.min_stock_threshold),
                        "deficit": str(max(0, p.min_stock_threshold - active_qty)),
                    })
            return rows

        if report_type == "profit_loss":
            if category_id:
                revenue = sum(
                    (
                        item.unit_price * item.quantity - item.discount_amount
                        for sale in sales
                        for item in sale.items
                        if item.product_id in prod_map
                    ),
                    Decimal("0.00"),
                )
            else:
                revenue = sum(
                    (s.subtotal - s.discount_total for s in sales), Decimal("0.00")
                )
            cogs = Decimal("0.00")
            for s in sales:
                for item in s.items:
                    if not category_id or item.product_id in prod_map:
                        cogs += item.cost_price * item.quantity
            expiry_loss = sum(
                (
                    b.purchase_price * b.qty_remaining
                    for b in batches
                    if b.qty_remaining > 0 and b.expiry_date is not None and b.expiry_date < today
                ),
                Decimal("0.00"),
            )
            gross_profit = revenue - cogs
            net_after_expiry = gross_profit - expiry_loss
            return [{
                "as_of_date": today.isoformat(),
                "total_revenue": str(_q2(revenue)),
                "cost_of_goods_sold": str(_q2(cogs)),
                "estimated_gross_profit": str(_q2(gross_profit)),
                "expired_inventory_loss": str(_q2(expiry_loss)),
                "net_margin_after_expiry_loss": str(_q2(net_after_expiry)),
            }]

        if report_type == "damaged_stock":
            txs = self.catalog_repo.list_transactions(shop_id)
            batch_map = {b.id: b for b in batches}
            rows = []
            for t in txs:
                if t.tx_type != "damaged":
                    continue
                if category_id and t.product_id not in prod_map:
                    continue
                t_date = t.created_at.date()
                if start_date and t_date < start_date:
                    continue
                if end_date and t_date > end_date:
                    continue
                p = all_prod_map.get(t.product_id)
                b = batch_map.get(t.stock_batch_id or "")
                unit_cost = b.purchase_price if b else (p.purchase_price if p else Decimal("0.00"))
                loss_val = _q2(unit_cost * abs(t.qty_delta))
                rows.append({
                    "timestamp": t.created_at.isoformat(),
                    "sku": p.sku if p else "",
                    "product_name": p.name if p else "",
                    "batch_number": b.batch_number if b else "",
                    "qty_damaged": str(abs(t.qty_delta)),
                    "estimated_loss": str(loss_val),
                    "notes": t.notes or "",
                })
            return rows

        if report_type == "stock_movement":
            txs = self.catalog_repo.list_transactions(shop_id)
            rows = []
            for t in txs:
                if category_id and t.product_id not in prod_map:
                    continue
                t_date = t.created_at.date()
                if start_date and t_date < start_date:
                    continue
                if end_date and t_date > end_date:
                    continue
                p = all_prod_map.get(t.product_id)
                rows.append({
                    "timestamp": t.created_at.isoformat(),
                    "product_id": t.product_id,
                    "product_name": p.name if p else "",
                    "tx_type": t.tx_type,
                    "qty_delta": str(t.qty_delta),
                    "balance_after": str(t.balance_after),
                    "notes": t.notes or "",
                })
            return rows

        raise AppException(
            f"Unsupported report type '{report_type}'.",
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_REPORT_TYPE",
        )

    def to_csv(self, rows: List[Dict[str, str]]) -> str:
        if not rows:
            return ""
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
        return buf.getvalue()

    def to_xlsx(self, rows: List[Dict[str, str]], sheet_name: str = "Report") -> bytes:
        return rows_to_xlsx_bytes(rows, sheet_name=sheet_name)

    def to_pdf(self, title: str, rows: List[Dict[str, str]]) -> bytes:
        return rows_to_pdf_bytes(title, rows)
