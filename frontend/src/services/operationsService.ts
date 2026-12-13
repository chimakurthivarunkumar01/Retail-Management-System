import { apiClient } from './api';

export interface SaleItem {
  id: string;
  product_id: string;
  product_name: string;
  stock_batch_id: string;
  batch_number: string;
  batch_expiry_date?: string | null;
  quantity: number;
  unit_price: string;
  discount_amount: string;
  tax_amount: string;
  line_total: string;
}

export interface PaymentItem {
  id: string;
  method: string;
  amount: string;
  reference_code?: string | null;
}

export interface Sale {
  id: string;
  branch_id: string;
  invoice_number: string;
  subtotal: string;
  discount_total: string;
  tax_total: string;
  grand_total: string;
  payment_status: string;
  status: string;
  items: SaleItem[];
  payments: PaymentItem[];
  low_stock_alerts: string[];
  created_at: string;
}

export interface SaleReturnResponse {
  id: string;
  sale_id: string;
  sale_item_id: string;
  quantity: number;
  refund_amount: string;
  restock_batch: boolean;
  reason?: string | null;
  created_at: string;
}

export interface Customer {
  id: string;
  shop_id: string;
  full_name: string;
  phone?: string | null;
  email?: string | null;
  created_at: string;
}

export interface CustomerRequest {
  id: string;
  shop_id: string;
  product_name: string;
  requested_at: string;
}

export interface ExpiryBatchItem {
  batch_id: string;
  product_id: string;
  product_name: string;
  sku: string;
  batch_number: string;
  qty_remaining: number;
  expiry_date: string;
  days_until_expiry: number;
  bucket: string;
  at_risk_cost_value: string;
  recommendation: string;
}

export interface ExpirySummary {
  as_of_date: string;
  expired_batches_count: number;
  expiring_soon_batches_count: number;
  expired_financial_loss: string;
  at_risk_30d_value: string;
  batches: ExpiryBatchItem[];
}

export interface ProductAvailability {
  product_id: string;
  name: string;
  selling_price: string;
  unit: string;
  image_url?: string | null;
  aisle_location?: string | null;
  available_quantity: number;
  availability_status: string;
  alternatives: Array<{
    product_id: string;
    name: string;
    selling_price: string;
    unit: string;
    image_url?: string | null;
    aisle_location?: string | null;
    available_quantity: number;
  }>;
}

export interface PublicShopAvailability {
  shop_name: string;
  shop_slug: string;
  items: ProductAvailability[];
}

export const operationsService = {
  async checkout(payload: {
    branch_id?: string;
    customer_id?: string;
    items: Array<{ product_id: string; quantity: number; discount_amount?: string }>;
    payments: Array<{ method: string; amount: string; reference_code?: string }>;
  }): Promise<Sale> {
    const { data } = await apiClient.post<Sale>('/billing/checkout', payload);
    return data;
  },
  async listSales(branchId?: string): Promise<Sale[]> {
    const { data } = await apiClient.get<Sale[]>('/sales', {
      params: branchId ? { branch_id: branchId } : undefined,
    });
    return data;
  },
  async processReturn(
    saleId: string,
    payload: { sale_item_id: string; quantity: number; restock_batch: boolean; reason: string }
  ): Promise<SaleReturnResponse> {
    const { data } = await apiClient.post<SaleReturnResponse>(`/sales/${saleId}/returns`, payload);
    return data;
  },
  async downloadInvoicePdf(saleId: string): Promise<Blob> {
    const { data } = await apiClient.get<Blob>(`/sales/${saleId}/invoice-pdf`, {
      responseType: 'blob',
    });
    return data;
  },
  async listCustomers(q?: string): Promise<Customer[]> {
    const { data } = await apiClient.get<Customer[]>('/customers', {
      params: q ? { q } : undefined,
    });
    return data;
  },
  async createCustomer(payload: { full_name: string; phone?: string; email?: string }): Promise<Customer> {
    const { data } = await apiClient.post<Customer>('/customers', payload);
    return data;
  },
  async getExpirySummary(branchId?: string): Promise<ExpirySummary> {
    const { data } = await apiClient.get<ExpirySummary>('/expiry/summary', {
      params: branchId ? { branch_id: branchId } : undefined,
    });
    return data;
  },
  async writeOffBatch(batchId: string): Promise<void> {
    await apiClient.post(`/expiry/write-off/${batchId}`);
  },
  async searchAvailability(q?: string, branchId?: string): Promise<ProductAvailability[]> {
    const { data } = await apiClient.get<ProductAvailability[]>('/customers/availability', {
      params: { ...(q ? { q } : {}), ...(branchId ? { branch_id: branchId } : {}) },
    });
    return data;
  },
  async createCustomerRequest(productName: string): Promise<CustomerRequest> {
    const { data } = await apiClient.post<CustomerRequest>('/customer-requests', {
      product_name: productName,
    });
    return data;
  },
  async listCustomerRequests(): Promise<CustomerRequest[]> {
    const { data } = await apiClient.get<CustomerRequest[]>('/customer-requests');
    return data;
  },
  async searchPublicAvailability(shopSlug: string, q?: string): Promise<PublicShopAvailability> {
    const { data } = await apiClient.get<PublicShopAvailability>(
      `/customers/public/${encodeURIComponent(shopSlug)}/availability`,
      { params: q ? { q } : undefined }
    );
    return data;
  },
};
