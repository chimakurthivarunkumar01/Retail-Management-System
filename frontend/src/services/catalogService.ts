import { apiClient } from './api';
import type {
  Brand,
  Category,
  CsvImportSummary,
  InventoryTransaction,
  Product,
  ProductPriceHistory,
  PurchaseOrder,
  StockBatch,
  Supplier,
  SupplierComparison,
} from '../types/catalog';

export const catalogService = {
  async listCategories(): Promise<Category[]> {
    const { data } = await apiClient.get<Category[]>('/categories');
    return data;
  },
  async createCategory(name: string, description?: string): Promise<Category> {
    const { data } = await apiClient.post<Category>('/categories', { name, description });
    return data;
  },
  async listBrands(): Promise<Brand[]> {
    const { data } = await apiClient.get<Brand[]>('/categories/brands');
    return data;
  },
  async createBrand(name: string, description?: string): Promise<Brand> {
    const { data } = await apiClient.post<Brand>('/categories/brands', { name, description });
    return data;
  },
  async listProducts(params?: {
    q?: string;
    category_id?: string;
    brand_id?: string;
    branch_id?: string;
  }): Promise<Product[]> {
    const { data } = await apiClient.get<Product[]>('/products', { params });
    return data;
  },
  async lookupByBarcode(barcode: string): Promise<Product> {
    const { data } = await apiClient.get<Product>(`/products/barcode/${encodeURIComponent(barcode)}`);
    return data;
  },
  async createProduct(payload: Record<string, unknown>): Promise<Product> {
    const { data } = await apiClient.post<Product>('/products', payload);
    return data;
  },
  async updateProduct(id: string, payload: Record<string, unknown>): Promise<Product> {
    const { data } = await apiClient.patch<Product>(`/products/${id}`, payload);
    return data;
  },
  async deleteProduct(id: string): Promise<void> {
    await apiClient.delete(`/products/${id}`);
  },
  async getPriceHistory(id: string): Promise<ProductPriceHistory[]> {
    const { data } = await apiClient.get<ProductPriceHistory[]>(`/products/${id}/price-history`);
    return data;
  },
  async importProductsCsv(csvText: string): Promise<CsvImportSummary> {
    const { data } = await apiClient.post<CsvImportSummary>('/products/import-csv', csvText, {
      headers: { 'Content-Type': 'text/plain' },
    });
    return data;
  },
  async exportProductsCsv(): Promise<string> {
    const { data } = await apiClient.get<string>('/products/export-csv', { responseType: 'text' });
    return data;
  },
  async exportProductsXlsx(): Promise<Blob> {
    const { data } = await apiClient.get<Blob>('/products/export-xlsx', { responseType: 'blob' });
    return data;
  },
  async listSuppliers(): Promise<Supplier[]> {
    const { data } = await apiClient.get<Supplier[]>('/suppliers');
    return data;
  },
  async createSupplier(payload: Record<string, unknown>): Promise<Supplier> {
    const { data } = await apiClient.post<Supplier>('/suppliers', payload);
    return data;
  },
  async updateSupplier(id: string, payload: Record<string, unknown>): Promise<Supplier> {
    const { data } = await apiClient.patch<Supplier>(`/suppliers/${id}`, payload);
    return data;
  },
  async compareSuppliers(): Promise<SupplierComparison[]> {
    const { data } = await apiClient.get<SupplierComparison[]>('/suppliers/comparison');
    return data;
  },
  async listPurchaseOrders(): Promise<PurchaseOrder[]> {
    const { data } = await apiClient.get<PurchaseOrder[]>('/purchases');
    return data;
  },
  async createPurchaseOrder(payload: Record<string, unknown>): Promise<PurchaseOrder> {
    const { data } = await apiClient.post<PurchaseOrder>('/purchases', payload);
    return data;
  },
  async receivePurchaseOrder(poId: string, payload: Record<string, unknown>): Promise<unknown> {
    const { data } = await apiClient.post(`/purchases/${poId}/receive`, payload);
    return data;
  },
  async listBatches(params?: { product_id?: string; branch_id?: string }): Promise<StockBatch[]> {
    const { data } = await apiClient.get<StockBatch[]>('/batches', { params });
    return data;
  },
  async stockInBatch(payload: Record<string, unknown>): Promise<StockBatch> {
    const { data } = await apiClient.post<StockBatch>('/batches/stock-in', payload);
    return data;
  },
  async adjustStock(payload: Record<string, unknown>): Promise<StockBatch> {
    const { data } = await apiClient.post<StockBatch>('/inventory/adjust', payload);
    return data;
  },
  async listTransactions(params?: { product_id?: string; branch_id?: string }): Promise<InventoryTransaction[]> {
    const { data } = await apiClient.get<InventoryTransaction[]>('/inventory/transactions', { params });
    return data;
  },
};
