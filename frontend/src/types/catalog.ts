export interface Category {
  id: string;
  shop_id: string;
  name: string;
  description?: string | null;
}

export interface Brand {
  id: string;
  shop_id: string;
  name: string;
  description?: string | null;
}

export interface Product {
  id: string;
  shop_id: string;
  name: string;
  sku: string;
  barcode?: string | null;
  image_url?: string | null;
  category_id?: string | null;
  brand_id?: string | null;
  default_supplier_id?: string | null;
  description?: string | null;
  purchase_price: string;
  selling_price: string;
  tax_rate: string;
  unit: string;
  min_stock_threshold: number;
  max_stock_threshold: number;
  aisle_location?: string | null;
  status: string;
  available_stock: number;
  created_at: string;
}

export interface ProductPriceHistory {
  id: string;
  product_id: string;
  old_purchase_price: string;
  new_purchase_price: string;
  old_selling_price: string;
  new_selling_price: string;
  reason?: string | null;
  created_at: string;
}

export interface CsvImportSummary {
  imported_count: number;
  skipped_count: number;
  errors: string[];
}

export interface Supplier {
  id: string;
  name: string;
  company_name?: string | null;
  phone?: string | null;
  email?: string | null;
  address?: string | null;
  lead_time_days: number;
}

export interface SupplierComparison {
  supplier_id: string;
  name: string;
  company_name?: string | null;
  lead_time_days: number;
  total_orders: number;
  total_spend: string;
  supplied_products_count: number;
}

export interface PurchaseOrderItem {
  id: string;
  product_id: string;
  qty_ordered: number;
  qty_received: number;
  unit_cost: string;
}

export interface PurchaseOrder {
  id: string;
  branch_id: string;
  po_number: string;
  supplier_id: string;
  status: string;
  order_date: string;
  expected_date?: string | null;
  total_amount: string;
  invoice_number?: string | null;
  notes?: string | null;
  items: PurchaseOrderItem[];
}

export interface StockBatch {
  id: string;
  branch_id: string;
  product_id: string;
  supplier_id?: string | null;
  batch_number: string;
  qty_received: number;
  qty_remaining: number;
  purchase_date: string;
  mfg_date?: string | null;
  expiry_date?: string | null;
  purchase_price: string;
  status: string;
}

export interface InventoryTransaction {
  id: string;
  branch_id: string;
  product_id: string;
  stock_batch_id?: string | null;
  tx_type: string;
  qty_delta: number;
  balance_after: number;
  notes?: string | null;
  created_at: string;
}
