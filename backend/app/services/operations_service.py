from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional, Tuple
import uuid

from fastapi import status

from app.core.exceptions import AppException
from app.repositories.auth_repository import UserRecord
from app.repositories.catalog_repository import InventoryTxRecord, StockBatchRecord
from app.repositories.sales_repository import (
    CustomerRecord,
    CustomerRequestRecord,
    PaymentRecord,
    SaleItemRecord,
    SaleRecord,
    SaleReturnRecord,
)
from app.schemas.operations import (
    CheckoutRequest,
    CustomerCreate,
    CustomerRequestCreate,
    CustomerRequestResponse,
    CustomerResponse,
    ExpiryBatchItem,
    ExpirySummaryResponse,
    PaymentResponse,
    ProductAvailabilityResponse,
    ProductAvailabilityAlternative,
    PublicShopAvailabilityResponse,
    SaleItemResponse,
    SaleResponse,
    SaleReturnRequest,
    SaleReturnResponse,
)
from app.utils.export_utils import lines_to_pdf_bytes


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class OperationsService:
    """
    Deterministic domain engine for:
    1. FEFO POS Billing & Returns (strictly blocks expired batches)
    2. Smart Expiry Management (30/15/7/3/0-day thresholds + loss calculation)
    3. Customer-safe Product Availability Lookup
    """

    def __init__(self, catalog_repo, sales_repo, auth_repo=None) -> None:
        self.catalog_repo = catalog_repo
        self.sales_repo = sales_repo
        self.auth_repo = auth_repo

    def _require_shop(self, actor: UserRecord) -> str:
        if not actor.shop_id:
            raise AppException("Shop context required.", status_code=status.HTTP_403_FORBIDDEN)
        return actor.shop_id

    def _sync_expired_batches(
        self, shop_id: str, as_of: date, *, auto_commit: bool = True
    ) -> List[StockBatchRecord]:
        """Automatically marks any batch past expiry_date as expired/unavailable."""
        all_batches = self.catalog_repo.list_batches(shop_id=shop_id)
        for batch in all_batches:
            if (
                batch.expiry_date is not None
                and batch.expiry_date < as_of
                and batch.status == "active"
            ):
                batch.status = "expired"
                self.catalog_repo.save_batch(batch, auto_commit=auto_commit)
        return all_batches

    def _to_sale_response(
        self, sale: SaleRecord, low_stock_alerts: Optional[List[str]] = None
    ) -> SaleResponse:
        return SaleResponse(
            id=sale.id,
            shop_id=sale.shop_id,
            branch_id=sale.branch_id,
            invoice_number=sale.invoice_number,
            subtotal=sale.subtotal,
            discount_total=sale.discount_total,
            tax_total=sale.tax_total,
            grand_total=sale.grand_total,
            payment_status=sale.payment_status,
            status=sale.status,
            items=[
                SaleItemResponse(
                    id=i.id, product_id=i.product_id, product_name=i.product_name,
                    stock_batch_id=i.stock_batch_id, batch_number=i.batch_number,
                    batch_expiry_date=i.batch_expiry_date, quantity=i.quantity,
                    unit_price=i.unit_price, cost_price=i.cost_price,
                    discount_amount=i.discount_amount, tax_amount=i.tax_amount,
                    line_total=i.line_total,
                )
                for i in sale.items
            ],
            payments=[
                PaymentResponse(
                    id=p.id, method=p.method, amount=p.amount, reference_code=p.reference_code
                )
                for p in sale.payments
            ],
            low_stock_alerts=low_stock_alerts or [],
            created_at=sale.created_at,
        )

    def checkout_pos(
        self, actor: UserRecord, payload: CheckoutRequest, as_of: Optional[date] = None
    ) -> SaleResponse:
        db = getattr(self.catalog_repo, "db", None)
        try:
            response = self._checkout_pos(
                actor,
                payload,
                as_of=as_of,
                auto_commit=False,
                lock_batches=db is not None,
            )
            if db is not None:
                db.commit()
            return response
        except Exception:
            if db is not None:
                db.rollback()
            raise

    def _checkout_pos(
        self,
        actor: UserRecord,
        payload: CheckoutRequest,
        as_of: Optional[date],
        *,
        auto_commit: bool,
        lock_batches: bool,
    ) -> SaleResponse:
        shop_id = self._require_shop(actor)
        branch_id = payload.branch_id or actor.branch_id
        if not branch_id:
            raise AppException("Branch ID is required for POS checkout.", status_code=status.HTTP_400_BAD_REQUEST)
        if not payload.items:
            raise AppException("Cart cannot be empty.", status_code=status.HTTP_400_BAD_REQUEST)
        if not payload.payments:
            raise AppException("At least one payment method is required.", status_code=status.HTTP_400_BAD_REQUEST)

        today = as_of or date.today()
        self._sync_expired_batches(shop_id, today, auto_commit=auto_commit)

        # Phase 1: Validate & compute FEFO allocation plan before mutating any batch (atomic guarantee)
        planned_allocations: List[Tuple] = []
        subtotal = Decimal("0.00")
        discount_total = Decimal("0.00")
        tax_total = Decimal("0.00")
        sale_id = str(uuid.uuid4())
        batches_by_product = {}
        remaining_by_batch = {}

        products_by_id = {}
        for product_id in sorted({line.product_id for line in payload.items}):
            product = self.catalog_repo.get_product(shop_id, product_id)
            if not product or product.status != "active":
                raise AppException(
                    f"Product {product_id} is unavailable.",
                    status_code=status.HTTP_404_NOT_FOUND,
                    error_code="PRODUCT_UNAVAILABLE",
                )
            products_by_id[product_id] = product

        for product_id in sorted(products_by_id):
            batches_by_product[product_id] = self.catalog_repo.list_batches(
                shop_id=shop_id,
                branch_id=branch_id,
                product_id=product_id,
                status="active",
                for_update=lock_batches,
            )

        for cart_line in payload.items:
            product = products_by_id[cart_line.product_id]

            # Fetch FEFO-ordered active non-expired batches with remaining stock
            candidate_batches = [
                batch
                for batch in batches_by_product[product.id]
                if remaining_by_batch.get(batch.id, batch.qty_remaining) > 0
                and (batch.expiry_date is None or batch.expiry_date >= today)
            ]
            total_sellable = sum(
                remaining_by_batch.get(batch.id, batch.qty_remaining)
                for batch in candidate_batches
            )
            if total_sellable < cart_line.quantity:
                raise AppException(
                    f"Insufficient non-expired stock for '{product.name}'. "
                    f"Requested {cart_line.quantity}, sellable {total_sellable}.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    error_code="INSUFFICIENT_NON_EXPIRED_STOCK",
                )

            remaining_to_allocate = cart_line.quantity
            line_discount_remaining = cart_line.discount_amount

            for batch in candidate_batches:
                if remaining_to_allocate <= 0:
                    break
                batch_available = remaining_by_batch.get(batch.id, batch.qty_remaining)
                take = min(batch_available, remaining_to_allocate)
                # Pro-rate line discount proportionally across split FEFO batches
                if remaining_to_allocate == take:
                    batch_discount = _q2(line_discount_remaining)
                else:
                    ratio = Decimal(take) / Decimal(cart_line.quantity)
                    batch_discount = _q2(cart_line.discount_amount * ratio)
                line_discount_remaining -= batch_discount

                gross = _q2(product.selling_price * take)
                taxable = max(Decimal("0.00"), gross - batch_discount)
                tax_amt = _q2(taxable * (product.tax_rate / Decimal("100")))
                line_total = _q2(taxable + tax_amt)

                subtotal += gross
                discount_total += batch_discount
                tax_total += tax_amt

                planned_allocations.append((
                    product,
                    batch,
                    take,
                    batch_discount,
                    tax_amt,
                    line_total,
                ))
                remaining_by_batch[batch.id] = batch_available - take
                remaining_to_allocate -= take

        grand_total = _q2(subtotal - discount_total + tax_total)
        total_paid = _q2(sum((p.amount for p in payload.payments), Decimal("0.00")))
        if total_paid < grand_total:
            raise AppException(
                f"Payment amount ({total_paid}) is less than grand total ({grand_total}).",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INSUFFICIENT_PAYMENT",
            )

        # Phase 2: Commit FEFO deductions, ledger entries, and sale record
        invoice_number = f"INV-{today.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        sale_items: List[SaleItemRecord] = []
        low_stock_alerts: List[str] = []
        checked_products = set()

        for product, batch, take, batch_discount, tax_amt, line_total in planned_allocations:
            batch.qty_remaining -= take
            if batch.qty_remaining == 0:
                batch.status = "depleted"
            self.catalog_repo.save_batch(batch, auto_commit=auto_commit)

            self.catalog_repo.add_transaction(
                InventoryTxRecord(
                    id=str(uuid.uuid4()),
                    shop_id=shop_id,
                    branch_id=branch_id,
                    product_id=product.id,
                    stock_batch_id=batch.id,
                    actor_user_id=actor.id,
                    tx_type="sale",
                    qty_delta=-take,
                    balance_after=batch.qty_remaining,
                    reference_type="sale",
                    reference_id=sale_id,
                    notes=f"FEFO sale {invoice_number} from batch {batch.batch_number}",
                ),
                auto_commit=auto_commit,
            )
            sale_items.append(
                SaleItemRecord(
                    id=str(uuid.uuid4()),
                    sale_id=sale_id,
                    shop_id=shop_id,
                    product_id=product.id,
                    product_name=product.name,
                    stock_batch_id=batch.id,
                    batch_number=batch.batch_number,
                    batch_expiry_date=batch.expiry_date,
                    quantity=take,
                    unit_price=product.selling_price,
                    cost_price=batch.purchase_price,
                    discount_amount=batch_discount,
                    tax_amount=tax_amt,
                    line_total=line_total,
                )
            )

            checked_products.add(product.id)

        for prod_id in checked_products:
            product = self.catalog_repo.get_product(shop_id, prod_id)
            if not product:
                continue
            active_rem = sum(
                b.qty_remaining
                for b in self.catalog_repo.list_batches(
                    shop_id=shop_id, branch_id=branch_id, product_id=product.id, status="active"
                )
                if b.expiry_date is None or b.expiry_date >= today
            )
            if active_rem == 0:
                low_stock_alerts.append(f"OUT OF STOCK: {product.name} has 0 sellable units.")
            elif active_rem <= product.min_stock_threshold:
                low_stock_alerts.append(
                    f"LOW STOCK: {product.name} ({active_rem} left, min {product.min_stock_threshold})."
                )

        payments = [
            PaymentRecord(
                id=str(uuid.uuid4()),
                sale_id=sale_id,
                shop_id=shop_id,
                method=p.method,
                amount=_q2(p.amount),
                reference_code=p.reference_code,
            )
            for p in payload.payments
        ]
        sale = SaleRecord(
            id=sale_id,
            shop_id=shop_id,
            branch_id=branch_id,
            customer_id=payload.customer_id,
            cashier_user_id=actor.id,
            invoice_number=invoice_number,
            subtotal=_q2(subtotal),
            discount_total=_q2(discount_total),
            tax_total=_q2(tax_total),
            grand_total=grand_total,
            payment_status="paid",
            status="completed",
            items=sale_items,
            payments=payments,
        )
        self.sales_repo.save_sale(sale, auto_commit=auto_commit)
        return self._to_sale_response(sale, low_stock_alerts=low_stock_alerts)

    def list_sales(self, actor: UserRecord, branch_id: Optional[str] = None) -> List[SaleResponse]:
        shop_id = self._require_shop(actor)
        return [self._to_sale_response(s) for s in self.sales_repo.list_sales(shop_id, branch_id=branch_id)]

    def get_sale(self, actor: UserRecord, sale_id: str) -> SaleResponse:
        shop_id = self._require_shop(actor)
        sale = self.sales_repo.get_sale(shop_id, sale_id)
        if not sale:
            raise AppException("Sale not found.", status_code=status.HTTP_404_NOT_FOUND)
        return self._to_sale_response(sale)

    def process_return(
        self, actor: UserRecord, sale_id: str, payload: SaleReturnRequest, as_of: Optional[date] = None
    ) -> SaleReturnResponse:
        shop_id = self._require_shop(actor)
        today = as_of or date.today()
        sale = self.sales_repo.get_sale(shop_id, sale_id)
        if not sale:
            raise AppException("Sale not found.", status_code=status.HTTP_404_NOT_FOUND)

        item = next((i for i in sale.items if i.id == payload.sale_item_id), None)
        if not item:
            raise AppException("Sale item not found.", status_code=status.HTTP_404_NOT_FOUND)

        already_returned = sum(
            r.quantity for r in self.sales_repo.list_returns_for_item(shop_id, item.id)
        )
        if payload.quantity > (item.quantity - already_returned):
            raise AppException(
                "Return quantity exceeds remaining returnable quantity.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="EXCEEDS_SOLD_QTY",
            )

        unit_net = _q2(item.line_total / Decimal(item.quantity))
        refund_amount = _q2(unit_net * payload.quantity)

        restocked = False
        if payload.restock_batch:
            batch = self.catalog_repo.get_batch(shop_id, item.stock_batch_id)
            if batch and (batch.expiry_date is None or batch.expiry_date >= today):
                batch.qty_remaining += payload.quantity
                if batch.status == "depleted":
                    batch.status = "active"
                self.catalog_repo.save_batch(batch)
                self.catalog_repo.add_transaction(
                    InventoryTxRecord(
                        id=str(uuid.uuid4()),
                        shop_id=shop_id,
                        branch_id=batch.branch_id,
                        product_id=batch.product_id,
                        stock_batch_id=batch.id,
                        actor_user_id=actor.id,
                        tx_type="return_in",
                        qty_delta=payload.quantity,
                        balance_after=batch.qty_remaining,
                        reference_type="sale_return",
                        reference_id=sale.id,
                        notes=f"Customer return: {payload.reason}",
                    )
                )
                restocked = True

        rec = SaleReturnRecord(
            id=str(uuid.uuid4()),
            shop_id=shop_id,
            sale_id=sale.id,
            sale_item_id=item.id,
            processed_by_user_id=actor.id,
            quantity=payload.quantity,
            refund_amount=refund_amount,
            restock_batch=restocked,
            reason=payload.reason,
        )
        self.sales_repo.save_return(rec)
        return SaleReturnResponse(
            id=rec.id, sale_id=rec.sale_id, sale_item_id=rec.sale_item_id,
            quantity=rec.quantity, refund_amount=rec.refund_amount,
            restock_batch=rec.restock_batch, reason=rec.reason, created_at=rec.created_at,
        )

    # --- Smart Expiry Management ---

    def get_expiry_summary(
        self, actor: UserRecord, as_of: Optional[date] = None, branch_id: Optional[str] = None
    ) -> ExpirySummaryResponse:
        shop_id = self._require_shop(actor)
        today = as_of or date.today()
        self._sync_expired_batches(shop_id, today)

        batches = self.catalog_repo.list_batches(shop_id=shop_id, branch_id=branch_id)
        items: List[ExpiryBatchItem] = []
        expired_loss = Decimal("0.00")
        at_risk_30d = Decimal("0.00")
        expired_count = 0
        expiring_count = 0

        for b in batches:
            if b.expiry_date is None or b.qty_remaining <= 0:
                continue
            days = (b.expiry_date - today).days
            if days > 30:
                continue
            product = self.catalog_repo.get_product(shop_id, b.product_id)
            if not product:
                continue
            cost_val = _q2(b.purchase_price * b.qty_remaining)

            if days < 0:
                bucket = "expired"
                expired_count += 1
                expired_loss += cost_val
                recommendation = "Remove from shelf immediately; blocked from POS billing."
            elif days == 0:
                bucket = "today"
                expiring_count += 1
                at_risk_30d += cost_val
                recommendation = "Expires today: inspect quality before selling or remove from shelf."
            elif days <= 3:
                bucket = "3d"
                expiring_count += 1
                at_risk_30d += cost_val
                recommendation = "Urgent FEFO priority; review whether promotional markdown is safe for this item."
            elif days <= 7:
                bucket = "7d"
                expiring_count += 1
                at_risk_30d += cost_val
                recommendation = "Prioritize front-of-shelf placement; evaluate safe clearance options."
            elif days <= 15:
                bucket = "15d"
                expiring_count += 1
                at_risk_30d += cost_val
                recommendation = "Monitor sell-through velocity and pause new reorders."
            else:
                bucket = "30d"
                expiring_count += 1
                at_risk_30d += cost_val
                recommendation = "Upcoming 30-day expiry window; track under FEFO rotation."

            items.append(
                ExpiryBatchItem(
                    batch_id=b.id,
                    product_id=product.id,
                    product_name=product.name,
                    sku=product.sku,
                    batch_number=b.batch_number,
                    qty_remaining=b.qty_remaining,
                    expiry_date=b.expiry_date,
                    days_until_expiry=days,
                    bucket=bucket,
                    at_risk_cost_value=cost_val,
                    recommendation=recommendation,
                )
            )

        return ExpirySummaryResponse(
            as_of_date=today,
            expired_batches_count=expired_count,
            expiring_soon_batches_count=expiring_count,
            expired_financial_loss=_q2(expired_loss),
            at_risk_30d_value=_q2(at_risk_30d),
            batches=items,
        )

    def write_off_expired_batch(self, actor: UserRecord, batch_id: str) -> dict:
        shop_id = self._require_shop(actor)
        batch = self.catalog_repo.get_batch(shop_id, batch_id)
        if not batch:
            raise AppException("Batch not found.", status_code=status.HTTP_404_NOT_FOUND)
        removed_qty = batch.qty_remaining
        batch.qty_remaining = 0
        batch.status = "expired"
        self.catalog_repo.save_batch(batch)
        if removed_qty > 0:
            self.catalog_repo.add_transaction(
                InventoryTxRecord(
                    id=str(uuid.uuid4()),
                    shop_id=shop_id,
                    branch_id=batch.branch_id,
                    product_id=batch.product_id,
                    stock_batch_id=batch.id,
                    actor_user_id=actor.id,
                    tx_type="expired_writeoff",
                    qty_delta=-removed_qty,
                    balance_after=0,
                    reference_type="expiry_writeoff",
                    reference_id=batch.id,
                    notes=f"Expired batch {batch.batch_number} removed from shelf",
                )
            )
        return {"batch_id": batch.id, "written_off_qty": removed_qty, "status": "expired"}

    # --- Customer & Staff Availability Search ---

    def _compute_availability_for_shop(
        self, shop_id: str, q: Optional[str] = None, branch_id: Optional[str] = None, as_of: Optional[date] = None
    ) -> List[ProductAvailabilityResponse]:
        today = as_of or date.today()
        self._sync_expired_batches(shop_id, today)

        products = self.catalog_repo.list_products(shop_id)
        if q:
            needle = q.strip().lower()
            products = [
                p for p in products
                if needle in p.name.lower() or needle in p.sku.lower() or (p.barcode and needle in p.barcode.lower())
            ]

        results: List[ProductAvailabilityResponse] = []
        for p in products:
            if p.status != "active":
                avail_qty = 0
                avail_status = "temporarily_unavailable"
            else:
                batches = self.catalog_repo.list_batches(
                    shop_id=shop_id, branch_id=branch_id, product_id=p.id, status="active"
                )
                avail_qty = sum(
                    b.qty_remaining for b in batches if b.expiry_date is None or b.expiry_date >= today
                )
                if avail_qty == 0:
                    avail_status = "out_of_stock"
                elif avail_qty <= p.min_stock_threshold:
                    avail_status = "low_stock"
                else:
                    avail_status = "available"

            results.append(
                ProductAvailabilityResponse(
                    product_id=p.id,
                    name=p.name,
                    selling_price=p.selling_price,
                    unit=p.unit,
                    image_url=p.image_url,
                    aisle_location=p.aisle_location,
                    available_quantity=avail_qty,
                    availability_status=avail_status,
                )
            )
            if q:
                all_products = self.catalog_repo.list_products(shop_id)
                products_by_id = {product.id: product for product in products}
                for result in results:
                    if result.availability_status != "out_of_stock":
                        continue
                    searched_product = products_by_id.get(result.product_id)
                    if not searched_product or not searched_product.category_id:
                        continue

                    for candidate in all_products:
                        if (
                            candidate.id == searched_product.id
                            or candidate.category_id != searched_product.category_id
                            or candidate.status != "active"
                        ):
                            continue
                        batches = self.catalog_repo.list_batches(
                            shop_id=shop_id,
                            branch_id=branch_id,
                            product_id=candidate.id,
                            status="active",
                        )
                        available_quantity = sum(
                            batch.qty_remaining
                            for batch in batches
                            if batch.expiry_date is None or batch.expiry_date >= today
                        )
                        if available_quantity <= 0:
                            continue
                        result.alternatives.append(
                            ProductAvailabilityAlternative(
                                product_id=candidate.id,
                                name=candidate.name,
                                selling_price=candidate.selling_price,
                                unit=candidate.unit,
                                image_url=candidate.image_url,
                                aisle_location=candidate.aisle_location,
                                available_quantity=available_quantity,
                            )
                        )
                        if len(result.alternatives) == 5:
                            break
        return results

    def search_availability(
        self, actor: UserRecord, q: Optional[str] = None, branch_id: Optional[str] = None, as_of: Optional[date] = None
    ) -> List[ProductAvailabilityResponse]:
        """Returns ONLY customer-safe fields—never supplier details or purchase cost."""
        shop_id = self._require_shop(actor)
        return self._compute_availability_for_shop(shop_id, q=q, branch_id=branch_id, as_of=as_of)

    def search_public_availability(
        self, shop_slug: str, q: Optional[str] = None, as_of: Optional[date] = None
    ) -> PublicShopAvailabilityResponse:
        if not self.auth_repo:
            raise AppException("Public availability service unavailable.", status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
        shop = self.auth_repo.get_shop_by_slug(shop_slug)
        if not shop:
            raise AppException("Store not found.", status_code=status.HTTP_404_NOT_FOUND)
        items = self._compute_availability_for_shop(shop.id, q=q, as_of=as_of)
        return PublicShopAvailabilityResponse(shop_name=shop.name, shop_slug=shop.slug, items=items)

    def create_customer(self, actor: UserRecord, payload: CustomerCreate) -> CustomerResponse:
        shop_id = self._require_shop(actor)
        rec = CustomerRecord(
            id=str(uuid.uuid4()),
            shop_id=shop_id,
            full_name=payload.full_name.strip(),
            phone=payload.phone.strip() if payload.phone else None,
            email=payload.email.strip().lower() if payload.email else None,
        )
        saved = self.sales_repo.save_customer(rec)
        return CustomerResponse(**saved.__dict__)

    def list_customers(self, actor: UserRecord, q: Optional[str] = None) -> List[CustomerResponse]:
        shop_id = self._require_shop(actor)
        rows = self.sales_repo.list_customers(shop_id)
        if q:
            needle = q.strip().lower()
            rows = [
                c for c in rows
                if needle in c.full_name.lower() or (c.phone and needle in c.phone.lower())
            ]
        return [CustomerResponse(**c.__dict__) for c in rows]

    def create_customer_request(
        self, actor: UserRecord, payload: CustomerRequestCreate
    ) -> CustomerRequestResponse:
        shop_id = self._require_shop(actor)
        rec = CustomerRequestRecord(
            id=str(uuid.uuid4()),
            shop_id=shop_id,
            product_name=payload.product_name.strip(),
        )
        saved = self.sales_repo.save_customer_request(rec)
        return CustomerRequestResponse(**saved.__dict__)

    def list_customer_requests(self, actor: UserRecord) -> List[CustomerRequestResponse]:
        shop_id = self._require_shop(actor)
        return [
            CustomerRequestResponse(**record.__dict__)
            for record in self.sales_repo.list_customer_requests(shop_id)
        ]

    def generate_sale_invoice_pdf(self, actor: UserRecord, sale_id: str) -> tuple[str, bytes]:
        shop_id = self._require_shop(actor)
        sale = self.sales_repo.get_sale(shop_id, sale_id)
        if not sale:
            raise AppException("Sale not found.", status_code=status.HTTP_404_NOT_FOUND)
        lines = [
            f"Invoice Number : {sale.invoice_number}",
            f"Date           : {sale.created_at.strftime('%Y-%m-%d %H:%M UTC')}",
            f"Payment Status : {sale.payment_status.upper()} ({sale.status})",
            "-" * 72,
            "Item                           Batch        Qty   Rate     Total",
            "-" * 72,
        ]
        for i in sale.items:
            name = (i.product_name or "")[:28].ljust(29)
            batch = (i.batch_number or "")[:11].ljust(12)
            qty = str(i.quantity).rjust(3)
            rate = f"{i.unit_price}".rjust(8)
            total = f"{i.line_total}".rjust(9)
            lines.append(f"{name} {batch} {qty} {rate} {total}")
        lines.extend([
            "-" * 72,
            f"Subtotal       : INR {sale.subtotal}",
            f"Discount       : INR {sale.discount_total}",
            f"Tax            : INR {sale.tax_total}",
            f"Grand Total    : INR {sale.grand_total}",
            "-" * 72,
            "Payments:",
        ])
        for p in sale.payments:
            ref = f" ({p.reference_code})" if p.reference_code else ""
            lines.append(f"  - {p.method.upper()}: INR {p.amount}{ref}")
        lines.append("Thank you for shopping with SmartRetail!")
        return sale.invoice_number, lines_to_pdf_bytes(f"SmartRetail Tax Invoice - {sale.invoice_number}", lines)
