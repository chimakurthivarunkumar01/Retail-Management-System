import csv
import io
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import status

from app.core.exceptions import AppException
from app.utils.export_utils import rows_to_xlsx_bytes, xlsx_bytes_to_rows
from app.repositories.auth_repository import UserRecord
from app.repositories.catalog_repository import (
    InventoryTxRecord,
    PriceHistoryRecord,
    ProductRecord,
    PurchaseItemRecord,
    PurchaseOrderRecord,
    StockBatchRecord,
    SupplierRecord,
)
from app.schemas.catalog import (
    BrandCreate,
    BrandResponse,
    CategoryCreate,
    CategoryResponse,
    CsvImportSummary,
    InventoryTransactionResponse,
    ProductCreate,
    ProductPriceHistoryResponse,
    ProductResponse,
    ProductUpdate,
    PurchaseOrderCreate,
    PurchaseOrderItemResponse,
    PurchaseOrderResponse,
    ReceivePurchaseOrderRequest,
    StockAdjustmentRequest,
    StockBatchCreate,
    StockBatchResponse,
    SupplierComparisonItem,
    SupplierCreate,
    SupplierResponse,
    SupplierUpdate,
)


class CatalogService:
    def __init__(self, repo) -> None:
        self.repo = repo

    def _require_shop(self, actor: UserRecord) -> str:
        if not actor.shop_id:
            raise AppException(
                "Shop context required.", status_code=status.HTTP_403_FORBIDDEN, error_code="SHOP_REQUIRED"
            )
        return actor.shop_id

    def _available_stock(self, shop_id: str, product_id: str, branch_id: Optional[str] = None) -> int:
        today = date.today()
        batches = self.repo.list_batches(
            shop_id=shop_id, branch_id=branch_id, product_id=product_id, status="active"
        )
        return sum(
            b.qty_remaining
            for b in batches
            if b.expiry_date is None or b.expiry_date >= today
        )

    def _to_product_response(self, p: ProductRecord, branch_id: Optional[str] = None) -> ProductResponse:
        return ProductResponse(
            id=p.id,
            shop_id=p.shop_id,
            name=p.name,
            sku=p.sku,
            barcode=p.barcode,
            image_url=p.image_url,
            category_id=p.category_id,
            brand_id=p.brand_id,
            default_supplier_id=p.default_supplier_id,
            description=p.description,
            purchase_price=p.purchase_price,
            selling_price=p.selling_price,
            tax_rate=p.tax_rate,
            unit=p.unit,
            min_stock_threshold=p.min_stock_threshold,
            max_stock_threshold=p.max_stock_threshold,
            aisle_location=p.aisle_location,
            status=p.status,
            available_stock=self._available_stock(p.shop_id, p.id, branch_id=branch_id),
            created_at=p.created_at,
        )

    def create_category(self, actor: UserRecord, payload: CategoryCreate) -> CategoryResponse:
        shop_id = self._require_shop(actor)
        existing = [c for c in self.repo.list_categories(shop_id) if c.name.lower() == payload.name.strip().lower()]
        if existing:
            raise AppException("Category already exists.", status_code=status.HTTP_409_CONFLICT, error_code="DUPLICATE_CATEGORY")
        rec = self.repo.create_category(shop_id, payload.name, payload.description)
        return CategoryResponse(**rec.__dict__)

    def list_categories(self, actor: UserRecord) -> List[CategoryResponse]:
        shop_id = self._require_shop(actor)
        return [CategoryResponse(**c.__dict__) for c in self.repo.list_categories(shop_id)]

    def create_brand(self, actor: UserRecord, payload: BrandCreate) -> BrandResponse:
        shop_id = self._require_shop(actor)
        rec = self.repo.create_brand(shop_id, payload.name, payload.description)
        return BrandResponse(**rec.__dict__)

    def list_brands(self, actor: UserRecord) -> List[BrandResponse]:
        shop_id = self._require_shop(actor)
        return [BrandResponse(**b.__dict__) for b in self.repo.list_brands(shop_id)]

    def create_product(self, actor: UserRecord, payload: ProductCreate) -> ProductResponse:
        shop_id = self._require_shop(actor)
        if self.repo.get_product_by_sku(shop_id, payload.sku) is not None:
            raise AppException(
                f"SKU '{payload.sku}' already exists in your shop.",
                status_code=status.HTTP_409_CONFLICT,
                error_code="DUPLICATE_SKU",
            )
        if payload.barcode and self.repo.get_product_by_barcode(shop_id, payload.barcode) is not None:
            raise AppException(
                f"Barcode '{payload.barcode}' already exists in your shop.",
                status_code=status.HTTP_409_CONFLICT,
                error_code="DUPLICATE_BARCODE",
            )
        rec = ProductRecord(
            id=str(uuid.uuid4()),
            shop_id=shop_id,
            name=payload.name.strip(),
            sku=payload.sku.strip().upper(),
            barcode=payload.barcode.strip() if payload.barcode else None,
            image_url=payload.image_url,
            category_id=payload.category_id,
            brand_id=payload.brand_id,
            default_supplier_id=payload.default_supplier_id,
            description=payload.description,
            purchase_price=payload.purchase_price,
            selling_price=payload.selling_price,
            tax_rate=payload.tax_rate,
            unit=payload.unit,
            min_stock_threshold=payload.min_stock_threshold,
            max_stock_threshold=payload.max_stock_threshold,
            aisle_location=payload.aisle_location,
            status=payload.status,
        )
        saved = self.repo.save_product(rec)
        return self._to_product_response(saved)

    def list_products(
        self,
        actor: UserRecord,
        q: Optional[str] = None,
        category_id: Optional[str] = None,
        brand_id: Optional[str] = None,
        product_status: Optional[str] = None,
        branch_id: Optional[str] = None,
    ) -> List[ProductResponse]:
        shop_id = self._require_shop(actor)
        rows = self.repo.list_products(shop_id)
        if q:
            needle = q.strip().lower()
            rows = [
                p for p in rows
                if needle in p.name.lower()
                or needle in p.sku.lower()
                or (p.barcode and needle in p.barcode.lower())
            ]
        if category_id:
            rows = [p for p in rows if p.category_id == category_id]
        if brand_id:
            rows = [p for p in rows if p.brand_id == brand_id]
        if product_status:
            rows = [p for p in rows if p.status == product_status]
        return [self._to_product_response(p, branch_id=branch_id) for p in rows]

    def get_product_by_barcode(self, actor: UserRecord, barcode: str) -> ProductResponse:
        shop_id = self._require_shop(actor)
        p = self.repo.get_product_by_barcode(shop_id, barcode)
        if not p:
            raise AppException("Product not found for barcode.", status_code=status.HTTP_404_NOT_FOUND, error_code="NOT_FOUND")
        return self._to_product_response(p)

    def update_product(self, actor: UserRecord, product_id: str, payload: ProductUpdate) -> ProductResponse:
        shop_id = self._require_shop(actor)
        p = self.repo.get_product(shop_id, product_id)
        if not p:
            raise AppException("Product not found.", status_code=status.HTTP_404_NOT_FOUND, error_code="NOT_FOUND")

        old_purchase, old_selling = p.purchase_price, p.selling_price
        updates = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
        reason = updates.pop("price_change_reason", None)
        if "barcode" in updates:
            bc = updates["barcode"].strip() if updates["barcode"] else None
            updates["barcode"] = bc
            if bc:
                existing_bc = self.repo.get_product_by_barcode(shop_id, bc)
                if existing_bc and existing_bc.id != p.id:
                    raise AppException(
                        f"Barcode '{bc}' is already assigned to another product.",
                        status_code=status.HTTP_409_CONFLICT,
                        error_code="DUPLICATE_BARCODE",
                    )

        for field_name, value in updates.items():
            setattr(p, field_name, value)

        saved = self.repo.save_product(p)
        if saved.purchase_price != old_purchase or saved.selling_price != old_selling:
            self.repo.add_price_history(
                PriceHistoryRecord(
                    id=str(uuid.uuid4()),
                    shop_id=shop_id,
                    product_id=saved.id,
                    changed_by_user_id=actor.id,
                    old_purchase_price=old_purchase,
                    new_purchase_price=saved.purchase_price,
                    old_selling_price=old_selling,
                    new_selling_price=saved.selling_price,
                    reason=reason,
                )
            )
        return self._to_product_response(saved)

    def delete_product(self, actor: UserRecord, product_id: str) -> None:
        shop_id = self._require_shop(actor)
        p = self.repo.get_product(shop_id, product_id)
        if not p:
            raise AppException("Product not found.", status_code=status.HTTP_404_NOT_FOUND, error_code="NOT_FOUND")
        p.deleted_at = datetime.now(timezone.utc)
        self.repo.save_product(p)

    def list_price_history(self, actor: UserRecord, product_id: str) -> List[ProductPriceHistoryResponse]:
        shop_id = self._require_shop(actor)
        if not self.repo.get_product(shop_id, product_id):
            raise AppException("Product not found.", status_code=status.HTTP_404_NOT_FOUND, error_code="NOT_FOUND")
        return [
            ProductPriceHistoryResponse(
                id=h.id, product_id=h.product_id, old_purchase_price=h.old_purchase_price,
                new_purchase_price=h.new_purchase_price, old_selling_price=h.old_selling_price,
                new_selling_price=h.new_selling_price, reason=h.reason, created_at=h.created_at,
            )
            for h in self.repo.list_price_history(shop_id, product_id)
        ]

    def _import_product_rows(self, actor: UserRecord, rows) -> CsvImportSummary:
        imported, skipped = 0, 0
        errors: List[str] = []
        for idx, row in enumerate(rows, start=2):
            try:
                payload = ProductCreate(
                    name=(row.get("name") or "").strip(),
                    sku=(row.get("sku") or "").strip(),
                    barcode=(row.get("barcode") or "").strip() or None,
                    purchase_price=Decimal(str(row.get("purchase_price") or "0")),
                    selling_price=Decimal(str(row.get("selling_price") or "0")),
                    tax_rate=Decimal(str(row.get("tax_rate") or "0")),
                    unit=(row.get("unit") or "pcs").strip(),
                    min_stock_threshold=int(float(row.get("min_stock_threshold") or 10)),
                    max_stock_threshold=int(float(row.get("max_stock_threshold") or 200)),
                    aisle_location=(row.get("aisle_location") or "").strip() or None,
                )
                self.create_product(actor, payload)
                imported += 1
            except Exception as exc:
                skipped += 1
                errors.append(f"Row {idx}: {getattr(exc, 'message', str(exc))}")
        return CsvImportSummary(imported_count=imported, skipped_count=skipped, errors=errors)

    def import_products_csv(self, actor: UserRecord, csv_text: str) -> CsvImportSummary:
        return self._import_product_rows(actor, csv.DictReader(io.StringIO(csv_text)))

    def import_products_xlsx(self, actor: UserRecord, xlsx_bytes: bytes) -> CsvImportSummary:
        try:
            rows = xlsx_bytes_to_rows(xlsx_bytes)
        except Exception as exc:
            raise AppException(
                "Invalid Excel (.xlsx) workbook.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="INVALID_XLSX_FILE",
            ) from exc
        return self._import_product_rows(actor, rows)

    def export_products_csv(self, actor: UserRecord) -> str:
        products = self.list_products(actor)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "sku", "name", "barcode", "purchase_price", "selling_price",
            "tax_rate", "unit", "min_stock_threshold", "available_stock", "aisle_location", "status",
        ])
        for p in products:
            writer.writerow([
                p.sku, p.name, p.barcode or "", str(p.purchase_price), str(p.selling_price),
                str(p.tax_rate), p.unit, p.min_stock_threshold, p.available_stock,
                p.aisle_location or "", p.status,
            ])
        return buf.getvalue()

    def export_products_xlsx(self, actor: UserRecord) -> bytes:
        products = self.list_products(actor)
        rows = [
            {
                "sku": p.sku,
                "name": p.name,
                "barcode": p.barcode or "",
                "purchase_price": str(p.purchase_price),
                "selling_price": str(p.selling_price),
                "tax_rate": str(p.tax_rate),
                "unit": p.unit,
                "min_stock_threshold": str(p.min_stock_threshold),
                "available_stock": str(p.available_stock),
                "aisle_location": p.aisle_location or "",
                "status": p.status,
            }
            for p in products
        ]
        return rows_to_xlsx_bytes(rows, sheet_name="Products")

    # --- Suppliers & Purchase Orders ---

    def create_supplier(self, actor: UserRecord, payload: SupplierCreate) -> SupplierResponse:
        shop_id = self._require_shop(actor)
        rec = SupplierRecord(
            id=str(uuid.uuid4()), shop_id=shop_id, name=payload.name.strip(),
            company_name=payload.company_name, phone=payload.phone, email=payload.email,
            address=payload.address, lead_time_days=payload.lead_time_days,
        )
        saved = self.repo.create_supplier(rec)
        return SupplierResponse(**saved.__dict__)

    def list_suppliers(self, actor: UserRecord) -> List[SupplierResponse]:
        shop_id = self._require_shop(actor)
        return [SupplierResponse(**s.__dict__) for s in self.repo.list_suppliers(shop_id)]

    def update_supplier(self, actor: UserRecord, supplier_id: str, payload: SupplierUpdate) -> SupplierResponse:
        shop_id = self._require_shop(actor)
        sup = self.repo.get_supplier(shop_id, supplier_id)
        if not sup:
            raise AppException("Supplier not found.", status_code=status.HTTP_404_NOT_FOUND, error_code="SUPPLIER_NOT_FOUND")
        updates = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
        for field_name, value in updates.items():
            setattr(sup, field_name, value.strip() if isinstance(value, str) else value)
        saved = self.repo.update_supplier(sup)
        return SupplierResponse(**saved.__dict__)

    def compare_suppliers(self, actor: UserRecord) -> List[SupplierComparisonItem]:
        shop_id = self._require_shop(actor)
        suppliers = self.repo.list_suppliers(shop_id)
        orders = self.repo.list_purchase_orders(shop_id)
        products = self.repo.list_products(shop_id)
        result: List[SupplierComparisonItem] = []
        for s in suppliers:
            sup_orders = [o for o in orders if o.supplier_id == s.id]
            total_spend = sum((o.total_amount for o in sup_orders), Decimal("0.00"))
            supplied_count = sum(1 for p in products if p.default_supplier_id == s.id)
            result.append(
                SupplierComparisonItem(
                    supplier_id=s.id,
                    name=s.name,
                    company_name=s.company_name,
                    lead_time_days=s.lead_time_days,
                    total_orders=len(sup_orders),
                    total_spend=total_spend,
                    supplied_products_count=supplied_count,
                )
            )
        return result

    def _to_po_response(self, po: PurchaseOrderRecord) -> PurchaseOrderResponse:
        return PurchaseOrderResponse(
            id=po.id, shop_id=po.shop_id, branch_id=po.branch_id, supplier_id=po.supplier_id,
            po_number=po.po_number, status=po.status, order_date=po.order_date,
            expected_date=po.expected_date, total_amount=po.total_amount,
            invoice_number=po.invoice_number, notes=po.notes, created_at=po.created_at,
            items=[
                PurchaseOrderItemResponse(
                    id=i.id, product_id=i.product_id, qty_ordered=i.qty_ordered,
                    qty_received=i.qty_received, unit_cost=i.unit_cost,
                )
                for i in po.items
            ],
        )

    def create_purchase_order(self, actor: UserRecord, payload: PurchaseOrderCreate) -> PurchaseOrderResponse:
        shop_id = self._require_shop(actor)
        branch_id = payload.branch_id or actor.branch_id
        if not branch_id:
            raise AppException("Branch ID is required for purchase orders.", status_code=status.HTTP_400_BAD_REQUEST)
        if not self.repo.get_supplier(shop_id, payload.supplier_id):
            raise AppException("Supplier not found.", status_code=status.HTTP_404_NOT_FOUND, error_code="SUPPLIER_NOT_FOUND")

        if not payload.items:
            raise AppException("At least one purchase item is required.", status_code=status.HTTP_400_BAD_REQUEST)
        po_num = payload.po_number.strip()
        if any(existing.po_number.lower() == po_num.lower() for existing in self.repo.list_purchase_orders(shop_id)):
            raise AppException(
                f"Purchase order number '{po_num}' already exists.",
                status_code=status.HTTP_409_CONFLICT,
                error_code="DUPLICATE_PO_NUMBER",
            )
        po_id = str(uuid.uuid4())
        po_items: List[PurchaseItemRecord] = []
        total = Decimal("0.00")
        for item in payload.items:
            if not self.repo.get_product(shop_id, item.product_id):
                raise AppException(f"Product {item.product_id} not found.", status_code=status.HTTP_404_NOT_FOUND)
            po_items.append(
                PurchaseItemRecord(
                    id=str(uuid.uuid4()), shop_id=shop_id, purchase_order_id=po_id,
                    product_id=item.product_id, qty_ordered=item.qty_ordered,
                    qty_received=0, unit_cost=item.unit_cost,
                )
            )
            total += item.unit_cost * item.qty_ordered

        po = PurchaseOrderRecord(
            id=po_id, shop_id=shop_id, branch_id=branch_id, supplier_id=payload.supplier_id,
            created_by_user_id=actor.id, po_number=payload.po_number.strip(),
            status="pending", order_date=payload.order_date, expected_date=payload.expected_date,
            total_amount=total, invoice_number=payload.invoice_number, notes=payload.notes,
            items=po_items,
        )
        saved = self.repo.save_purchase_order(po)
        return self._to_po_response(saved)

    def list_purchase_orders(self, actor: UserRecord) -> List[PurchaseOrderResponse]:
        shop_id = self._require_shop(actor)
        return [self._to_po_response(po) for po in self.repo.list_purchase_orders(shop_id)]

    def receive_purchase_order(
        self, actor: UserRecord, po_id: str, payload: ReceivePurchaseOrderRequest
    ) -> dict:
        """
        Supports partial or full receiving. Every received line creates an independent
        StockBatch with its own expiry_date and appends a stock_in ledger transaction.
        """
        shop_id = self._require_shop(actor)
        po = self.repo.get_purchase_order(shop_id, po_id)
        if not po:
            raise AppException("Purchase order not found.", status_code=status.HTTP_404_NOT_FOUND)
        if po.status in ("received", "cancelled"):
            raise AppException(f"Cannot receive PO in status '{po.status}'.", status_code=status.HTTP_400_BAD_REQUEST)

        item_map = {item.id: item for item in po.items}
        created_batches: List[StockBatchResponse] = []

        for entry in payload.items:
            po_item = item_map.get(entry.purchase_item_id)
            if not po_item:
                raise AppException("Purchase item does not belong to this PO.", status_code=status.HTTP_400_BAD_REQUEST)
            remaining_expected = po_item.qty_ordered - po_item.qty_received
            if entry.qty_received > remaining_expected:
                raise AppException(
                    f"Received qty ({entry.qty_received}) exceeds remaining ordered qty ({remaining_expected}).",
                    status_code=status.HTTP_400_BAD_REQUEST,
                    error_code="OVER_RECEIVING_NOT_ALLOWED",
                )

            po_item.qty_received += entry.qty_received
            existing_batches = self.repo.list_batches(
                shop_id=shop_id, branch_id=po.branch_id, product_id=po_item.product_id
            )
            b_num = entry.batch_number.strip()
            if any(b.batch_number == b_num for b in existing_batches):
                raise AppException(
                    f"Batch '{b_num}' already exists for this product and branch.",
                    status_code=status.HTTP_409_CONFLICT,
                    error_code="DUPLICATE_BATCH_NUMBER",
                )
            batch = StockBatchRecord(
                id=str(uuid.uuid4()),
                shop_id=shop_id,
                branch_id=po.branch_id,
                product_id=po_item.product_id,
                supplier_id=po.supplier_id,
                purchase_order_id=po.id,
                batch_number=entry.batch_number.strip(),
                qty_received=entry.qty_received,
                qty_remaining=entry.qty_received,
                purchase_date=payload.received_date,
                mfg_date=entry.mfg_date,
                expiry_date=entry.expiry_date,
                purchase_price=po_item.unit_cost,
                status="expired" if (entry.expiry_date and entry.expiry_date < date.today()) else "active",
            )
            self.repo.save_batch(batch)
            self.repo.add_transaction(
                InventoryTxRecord(
                    id=str(uuid.uuid4()),
                    shop_id=shop_id,
                    branch_id=po.branch_id,
                    product_id=po_item.product_id,
                    stock_batch_id=batch.id,
                    actor_user_id=actor.id,
                    tx_type="stock_in",
                    qty_delta=entry.qty_received,
                    balance_after=batch.qty_remaining,
                    reference_type="purchase_order",
                    reference_id=po.id,
                    notes=f"Received PO {po.po_number} batch {batch.batch_number}",
                )
            )
            created_batches.append(StockBatchResponse(**batch.__dict__))

        if payload.invoice_number:
            po.invoice_number = payload.invoice_number
        if all(i.qty_received >= i.qty_ordered for i in po.items):
            po.status = "received"
        else:
            po.status = "partially_received"
        self.repo.save_purchase_order(po)
        return {
            "purchase_order": self._to_po_response(po),
            "created_batches": created_batches,
        }

    # --- Direct Stock-In, Batches & Adjustments ---

    def create_stock_batch(self, actor: UserRecord, payload: StockBatchCreate) -> StockBatchResponse:
        shop_id = self._require_shop(actor)
        branch_id = payload.branch_id or actor.branch_id
        if not branch_id:
            raise AppException("Branch ID is required.", status_code=status.HTTP_400_BAD_REQUEST)
        if not self.repo.get_product(shop_id, payload.product_id):
            raise AppException("Product not found.", status_code=status.HTTP_404_NOT_FOUND)
        existing_batches = self.repo.list_batches(
            shop_id=shop_id, branch_id=branch_id, product_id=payload.product_id
        )
        b_num = payload.batch_number.strip()
        if any(b.batch_number == b_num for b in existing_batches):
            raise AppException(
                f"Batch '{b_num}' already exists for this product and branch.",
                status_code=status.HTTP_409_CONFLICT,
                error_code="DUPLICATE_BATCH_NUMBER",
            )

        batch = StockBatchRecord(
            id=str(uuid.uuid4()),
            shop_id=shop_id,
            branch_id=branch_id,
            product_id=payload.product_id,
            supplier_id=payload.supplier_id,
            batch_number=payload.batch_number.strip(),
            qty_received=payload.qty_received,
            qty_remaining=payload.qty_received,
            purchase_date=payload.purchase_date,
            mfg_date=payload.mfg_date,
            expiry_date=payload.expiry_date,
            purchase_price=payload.purchase_price,
            status="expired" if (payload.expiry_date and payload.expiry_date < date.today()) else "active",
        )
        self.repo.save_batch(batch)
        self.repo.add_transaction(
            InventoryTxRecord(
                id=str(uuid.uuid4()),
                shop_id=shop_id,
                branch_id=branch_id,
                product_id=payload.product_id,
                stock_batch_id=batch.id,
                actor_user_id=actor.id,
                tx_type="stock_in",
                qty_delta=payload.qty_received,
                balance_after=batch.qty_remaining,
                reference_type="direct_stock_in",
                reference_id=batch.id,
                notes=f"Direct stock-in batch {batch.batch_number}",
            )
        )
        return StockBatchResponse(**batch.__dict__)

    def list_batches(
        self,
        actor: UserRecord,
        product_id: Optional[str] = None,
        branch_id: Optional[str] = None,
        batch_status: Optional[str] = None,
    ) -> List[StockBatchResponse]:
        shop_id = self._require_shop(actor)
        rows = self.repo.list_batches(
            shop_id=shop_id, branch_id=branch_id, product_id=product_id, status=batch_status
        )
        return [StockBatchResponse(**b.__dict__) for b in rows]

    def adjust_stock(self, actor: UserRecord, payload: StockAdjustmentRequest) -> StockBatchResponse:
        shop_id = self._require_shop(actor)
        batch = self.repo.get_batch(shop_id, payload.stock_batch_id)
        if not batch:
            raise AppException("Stock batch not found.", status_code=status.HTTP_404_NOT_FOUND)
        new_qty = batch.qty_remaining + payload.qty_delta
        if new_qty < 0:
            raise AppException(
                "Stock adjustment would result in negative inventory.",
                status_code=status.HTTP_400_BAD_REQUEST,
                error_code="NEGATIVE_INVENTORY_PREVENTED",
            )
        batch.qty_remaining = new_qty
        if batch.qty_remaining == 0 and batch.status == "active":
            batch.status = "depleted"
        elif batch.qty_remaining > 0 and batch.status == "depleted":
            batch.status = "active"
        self.repo.save_batch(batch)
        self.repo.add_transaction(
            InventoryTxRecord(
                id=str(uuid.uuid4()),
                shop_id=shop_id,
                branch_id=batch.branch_id,
                product_id=batch.product_id,
                stock_batch_id=batch.id,
                actor_user_id=actor.id,
                tx_type=payload.tx_type,
                qty_delta=payload.qty_delta,
                balance_after=batch.qty_remaining,
                reference_type="stock_adjustment",
                reference_id=batch.id,
                notes=payload.notes,
            )
        )
        return StockBatchResponse(**batch.__dict__)

    def list_transactions(
        self, actor: UserRecord, product_id: Optional[str] = None, branch_id: Optional[str] = None
    ) -> List[InventoryTransactionResponse]:
        shop_id = self._require_shop(actor)
        return [
            InventoryTransactionResponse(**t.__dict__)
            for t in self.repo.list_transactions(shop_id, product_id=product_id, branch_id=branch_id)
        ]
