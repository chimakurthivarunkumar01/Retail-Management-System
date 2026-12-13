from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Dict, List, Optional
import uuid


@dataclass
class SaleItemRecord:
    id: str
    sale_id: str
    shop_id: str
    product_id: str
    product_name: str
    stock_batch_id: str
    batch_number: str
    batch_expiry_date: Optional[date]
    quantity: int
    unit_price: Decimal
    cost_price: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    line_total: Decimal


@dataclass
class PaymentRecord:
    id: str
    sale_id: str
    shop_id: str
    method: str
    amount: Decimal
    reference_code: Optional[str] = None


@dataclass
class SaleRecord:
    id: str
    shop_id: str
    branch_id: str
    invoice_number: str
    subtotal: Decimal
    discount_total: Decimal
    tax_total: Decimal
    grand_total: Decimal
    payment_status: str = "paid"
    status: str = "completed"
    customer_id: Optional[str] = None
    cashier_user_id: Optional[str] = None
    items: List[SaleItemRecord] = field(default_factory=list)
    payments: List[PaymentRecord] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CustomerRecord:
    id: str
    shop_id: str
    full_name: str
    phone: Optional[str] = None
    email: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class CustomerRequestRecord:
    id: str
    shop_id: str
    product_name: str
    requested_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class SaleReturnRecord:
    id: str
    shop_id: str
    sale_id: str
    sale_item_id: str
    processed_by_user_id: Optional[str]
    quantity: int
    refund_amount: Decimal
    restock_batch: bool
    reason: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class InMemorySalesRepository:
    def __init__(self) -> None:
        self.sales: Dict[str, SaleRecord] = {}
        self.returns: List[SaleReturnRecord] = []
        self.customers: Dict[str, CustomerRecord] = {}
        self.customer_requests: Dict[str, CustomerRequestRecord] = {}

    def save_customer(self, rec: CustomerRecord) -> CustomerRecord:
        self.customers[rec.id] = rec
        return rec

    def list_customers(self, shop_id: str) -> List[CustomerRecord]:
        return [c for c in self.customers.values() if c.shop_id == shop_id]

    def save_customer_request(self, rec: CustomerRequestRecord) -> CustomerRequestRecord:
        self.customer_requests[rec.id] = rec
        return rec

    def list_customer_requests(self, shop_id: str) -> List[CustomerRequestRecord]:
        return sorted(
            (r for r in self.customer_requests.values() if r.shop_id == shop_id),
            key=lambda r: r.requested_at,
            reverse=True,
        )

    def list_returns_for_shop(self, shop_id: str) -> List[SaleReturnRecord]:
        return [r for r in self.returns if r.shop_id == shop_id]

    def save_sale(self, sale: SaleRecord, *, auto_commit: bool = True) -> SaleRecord:
        self.sales[sale.id] = sale
        return sale

    def get_sale(self, shop_id: str, sale_id: str) -> Optional[SaleRecord]:
        s = self.sales.get(sale_id)
        return s if s and s.shop_id == shop_id else None

    def list_sales(self, shop_id: str, branch_id: Optional[str] = None) -> List[SaleRecord]:
        rows = [s for s in self.sales.values() if s.shop_id == shop_id]
        if branch_id:
            rows = [s for s in rows if s.branch_id == branch_id]
        return sorted(rows, key=lambda s: s.created_at, reverse=True)

    def save_return(self, rec: SaleReturnRecord) -> SaleReturnRecord:
        self.returns.append(rec)
        return rec

    def list_returns_for_item(self, shop_id: str, sale_item_id: str) -> List[SaleReturnRecord]:
        return [r for r in self.returns if r.shop_id == shop_id and r.sale_item_id == sale_item_id]


class SQLAlchemySalesRepository:
    """Production PostgreSQL sales repository."""

    def __init__(self, db) -> None:
        self.db = db

    def save_customer(self, rec: CustomerRecord) -> CustomerRecord:
        from app.models.sales import Customer

        row = Customer(
            id=uuid.UUID(rec.id),
            shop_id=uuid.UUID(rec.shop_id),
            full_name=rec.full_name,
            phone=rec.phone,
            email=rec.email,
        )
        self.db.add(row)
        self.db.commit()
        return rec

    def list_customers(self, shop_id: str) -> List[CustomerRecord]:
        from sqlalchemy import select
        from app.models.sales import Customer

        rows = self.db.scalars(
            select(Customer)
            .where(Customer.shop_id == uuid.UUID(shop_id), Customer.deleted_at.is_(None))
            .order_by(Customer.created_at.desc())
        ).all()
        return [
            CustomerRecord(
                id=str(r.id),
                shop_id=str(r.shop_id),
                full_name=r.full_name,
                phone=r.phone,
                email=r.email,
                created_at=r.created_at,
            )
            for r in rows
        ]

    def save_customer_request(self, rec: CustomerRequestRecord) -> CustomerRequestRecord:
        from app.models.sales import CustomerRequest

        row = CustomerRequest(
            id=uuid.UUID(rec.id),
            shop_id=uuid.UUID(rec.shop_id),
            product_name=rec.product_name,
            requested_at=rec.requested_at,
        )
        self.db.add(row)
        self.db.commit()
        return rec

    def list_customer_requests(self, shop_id: str) -> List[CustomerRequestRecord]:
        from sqlalchemy import select
        from app.models.sales import CustomerRequest

        rows = self.db.scalars(
            select(CustomerRequest)
            .where(CustomerRequest.shop_id == uuid.UUID(shop_id))
            .order_by(CustomerRequest.requested_at.desc())
        ).all()
        return [
            CustomerRequestRecord(
                id=str(row.id),
                shop_id=str(row.shop_id),
                product_name=row.product_name,
                requested_at=row.requested_at,
            )
            for row in rows
        ]

    def list_returns_for_shop(self, shop_id: str) -> List[SaleReturnRecord]:
        from sqlalchemy import select
        from app.models.sales import SaleReturn

        rows = self.db.scalars(
            select(SaleReturn).where(SaleReturn.shop_id == uuid.UUID(shop_id))
        ).all()
        return [
            SaleReturnRecord(
                id=str(r.id), shop_id=str(r.shop_id), sale_id=str(r.sale_id),
                sale_item_id=str(r.sale_item_id),
                processed_by_user_id=str(r.processed_by_user_id) if r.processed_by_user_id else None,
                quantity=r.quantity, refund_amount=Decimal(r.refund_amount),
                restock_batch=r.restock_batch, reason=r.reason, created_at=r.created_at,
            )
            for r in rows
        ]

    def save_sale(self, sale: SaleRecord, *, auto_commit: bool = True) -> SaleRecord:
        from app.models.sales import Payment, Sale, SaleItem

        row = Sale(
            id=uuid.UUID(sale.id),
            shop_id=uuid.UUID(sale.shop_id),
            branch_id=uuid.UUID(sale.branch_id),
            customer_id=uuid.UUID(sale.customer_id) if sale.customer_id else None,
            cashier_user_id=uuid.UUID(sale.cashier_user_id) if sale.cashier_user_id else None,
            invoice_number=sale.invoice_number,
            subtotal=sale.subtotal,
            discount_total=sale.discount_total,
            tax_total=sale.tax_total,
            grand_total=sale.grand_total,
            payment_status=sale.payment_status,
            status=sale.status,
        )
        self.db.add(row)
        self.db.flush()
        for item in sale.items:
            self.db.add(
                SaleItem(
                    id=uuid.UUID(item.id),
                    shop_id=uuid.UUID(sale.shop_id),
                    sale_id=row.id,
                    product_id=uuid.UUID(item.product_id),
                    stock_batch_id=uuid.UUID(item.stock_batch_id),
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    cost_price=item.cost_price,
                    discount_amount=item.discount_amount,
                    tax_amount=item.tax_amount,
                    line_total=item.line_total,
                )
            )
        for pmt in sale.payments:
            self.db.add(
                Payment(
                    id=uuid.UUID(pmt.id),
                    shop_id=uuid.UUID(sale.shop_id),
                    sale_id=row.id,
                    method=pmt.method,
                    amount=pmt.amount,
                    reference_code=pmt.reference_code,
                )
            )
        if auto_commit:
            self.db.commit()
        else:
            self.db.flush()
        return sale

    def get_sale(self, shop_id: str, sale_id: str) -> Optional[SaleRecord]:
        from sqlalchemy import select
        from app.models.catalog import Product
        from app.models.inventory import StockBatch
        from app.models.sales import Payment, Sale, SaleItem

        row = self.db.scalar(
            select(Sale).where(Sale.shop_id == uuid.UUID(shop_id), Sale.id == uuid.UUID(sale_id))
        )
        if not row:
            return None
        db_items = self.db.scalars(select(SaleItem).where(SaleItem.sale_id == row.id)).all()
        db_pmts = self.db.scalars(select(Payment).where(Payment.sale_id == row.id)).all()

        items: List[SaleItemRecord] = []
        for i in db_items:
            prod = self.db.scalar(select(Product).where(Product.id == i.product_id))
            batch = self.db.scalar(select(StockBatch).where(StockBatch.id == i.stock_batch_id))
            items.append(
                SaleItemRecord(
                    id=str(i.id), sale_id=str(i.sale_id), shop_id=str(i.shop_id),
                    product_id=str(i.product_id), product_name=prod.name if prod else "Product",
                    stock_batch_id=str(i.stock_batch_id),
                    batch_number=batch.batch_number if batch else "",
                    batch_expiry_date=batch.expiry_date if batch else None,
                    quantity=i.quantity, unit_price=Decimal(i.unit_price),
                    cost_price=Decimal(i.cost_price), discount_amount=Decimal(i.discount_amount),
                    tax_amount=Decimal(i.tax_amount), line_total=Decimal(i.line_total),
                )
            )
        payments = [
            PaymentRecord(
                id=str(p.id), sale_id=str(p.sale_id), shop_id=str(p.shop_id),
                method=p.method, amount=Decimal(p.amount), reference_code=p.reference_code,
            )
            for p in db_pmts
        ]
        return SaleRecord(
            id=str(row.id), shop_id=str(row.shop_id), branch_id=str(row.branch_id),
            invoice_number=row.invoice_number, subtotal=Decimal(row.subtotal),
            discount_total=Decimal(row.discount_total), tax_total=Decimal(row.tax_total),
            grand_total=Decimal(row.grand_total), payment_status=row.payment_status,
            status=row.status, customer_id=str(row.customer_id) if row.customer_id else None,
            cashier_user_id=str(row.cashier_user_id) if row.cashier_user_id else None,
            items=items, payments=payments, created_at=row.created_at,
        )

    def list_sales(self, shop_id: str, branch_id: Optional[str] = None) -> List[SaleRecord]:
        from sqlalchemy import select
        from app.models.sales import Sale

        stmt = select(Sale).where(Sale.shop_id == uuid.UUID(shop_id))
        if branch_id:
            stmt = stmt.where(Sale.branch_id == uuid.UUID(branch_id))
        rows = self.db.scalars(stmt.order_by(Sale.created_at.desc())).all()
        return [s for r in rows if (s := self.get_sale(shop_id, str(r.id))) is not None]

    def save_return(self, rec: SaleReturnRecord) -> SaleReturnRecord:
        from app.models.sales import SaleReturn

        row = SaleReturn(
            id=uuid.UUID(rec.id), shop_id=uuid.UUID(rec.shop_id), sale_id=uuid.UUID(rec.sale_id),
            sale_item_id=uuid.UUID(rec.sale_item_id),
            processed_by_user_id=uuid.UUID(rec.processed_by_user_id) if rec.processed_by_user_id else None,
            quantity=rec.quantity, refund_amount=rec.refund_amount,
            restock_batch=rec.restock_batch, reason=rec.reason,
        )
        self.db.add(row)
        self.db.commit()
        return rec

    def list_returns_for_item(self, shop_id: str, sale_item_id: str) -> List[SaleReturnRecord]:
        from sqlalchemy import select
        from app.models.sales import SaleReturn

        rows = self.db.scalars(
            select(SaleReturn).where(
                SaleReturn.shop_id == uuid.UUID(shop_id),
                SaleReturn.sale_item_id == uuid.UUID(sale_item_id),
            )
        ).all()
        return [
            SaleReturnRecord(
                id=str(r.id), shop_id=str(r.shop_id), sale_id=str(r.sale_id),
                sale_item_id=str(r.sale_item_id),
                processed_by_user_id=str(r.processed_by_user_id) if r.processed_by_user_id else None,
                quantity=r.quantity, refund_amount=Decimal(r.refund_amount),
                restock_batch=r.restock_batch, reason=r.reason, created_at=r.created_at,
            )
            for r in rows
        ]
