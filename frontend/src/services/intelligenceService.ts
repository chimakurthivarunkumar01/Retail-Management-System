import { apiClient } from './api';

export interface NotificationItem {
  id: string;
  notification_type: string;
  severity: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface NotificationPreference {
  notification_type: string;
  in_app_enabled: boolean;
  email_enabled: boolean;
  whatsapp_enabled: boolean;
}

export interface DashboardData {
  as_of_date: string;
  total_products: number;
  total_stock_quantity: number;
  inventory_purchase_value: string;
  estimated_selling_value: string;
  low_stock_count: number;
  out_of_stock_count: number;
  expiring_soon_count: number;
  expired_count: number;
  today_sales: string;
  monthly_sales: string;
  estimated_gross_profit: string;
  expiry_financial_loss: string;
  damaged_stock_loss: string;
  daily_sales_series: Array<{ date: string; revenue: string; orders: number }>;
  weekly_sales_series: Array<{ label: string; revenue: string; orders: number }>;
  monthly_sales_series: Array<{ label: string; revenue: string; orders: number }>;
  category_distribution: Array<{
    category_name: string;
    product_count: number;
    stock_units: number;
    stock_value: string;
    sales_revenue: string;
  }>;
  stock_status_breakdown: Array<{ status: string; count: number; value: string }>;
  expiry_status_breakdown: Array<{ status: string; count: number; value: string }>;
  fast_moving_products: Array<{
    product_id: string;
    name: string;
    sku: string;
    units_sold: number;
    revenue: string;
    available_stock: number;
  }>;
  slow_moving_products: Array<{
    product_id: string;
    name: string;
    sku: string;
    units_sold: number;
    revenue: string;
    available_stock: number;
  }>;
  zero_sales_products: Array<{
    product_id: string;
    name: string;
    sku: string;
    units_sold: number;
    revenue: string;
    available_stock: number;
  }>;
  product_profitability: Array<{
    product_id: string;
    name: string;
    sku: string;
    units_sold: number;
    revenue: string;
    cogs: string;
    gross_profit: string;
    margin_pct: string;
    stock_turnover: string;
  }>;
  excessive_inventory: Array<{
    product_id: string;
    name: string;
    sku: string;
    available_stock: number;
    max_stock_threshold: number;
    excess_units: number;
    immobilized_cost_value: string;
  }>;
  priority_selling_batches: Array<{
    batch_id: string;
    product_id: string;
    product_name: string;
    batch_number: string;
    qty_remaining: number;
    expiry_date: string;
    days_until_expiry: number;
  }>;
  recent_transactions: Array<{
    id: string;
    product_name: string;
    tx_type: string;
    qty_delta: number;
    balance_after: number;
    notes?: string | null;
    created_at: string;
  }>;
  recent_notifications: NotificationItem[];
  business_insights: string[];
}

export interface ReorderRecommendation {
  product_id: string;
  name: string;
  sku: string;
  available_stock: number;
  min_stock_threshold: number;
  avg_daily_sales: string;
  estimated_days_coverage?: string | null;
  lead_time_days: number;
  recommended_order_qty: number;
  priority: string;
  reason: string;
}

export interface BranchItem {
  id: string;
  name: string;
  code: string;
  address?: string | null;
  phone?: string | null;
  is_main: boolean;
}

export interface BranchComparison {
  branch_id: string;
  branch_name: string;
  branch_code: string;
  active_stock_units: number;
  inventory_purchase_value: string;
  total_sales_revenue: string;
  sales_count: number;
}

export interface DemandForecastItem {
  product_id: string;
  name: string;
  sku: string;
  demand_class: string;
  predicted_next_7d_units: string;
  historical_daily_avg: string;
  mae?: string | null;
  rmse?: string | null;
  anomaly_detected: boolean;
  anomaly_note?: string | null;
}

export interface DemandForecast {
  as_of_date: string;
  lookback_days: number;
  model_name: string;
  items: DemandForecastItem[];
}

export const intelligenceService = {
  async getDashboard(params?: {
    branch_id?: string;
    start_date?: string;
    end_date?: string;
  }): Promise<DashboardData> {
    const { data } = await apiClient.get<DashboardData>('/analytics/dashboard', { params });
    return data;
  },
  async getReorderRecommendations(branchId?: string): Promise<ReorderRecommendation[]> {
    const { data } = await apiClient.get<ReorderRecommendation[]>('/alerts/reorder-recommendations', {
      params: branchId ? { branch_id: branchId } : undefined,
    });
    return data;
  },
  async getDemandForecast(branchId?: string): Promise<DemandForecast> {
    const { data } = await apiClient.get<DemandForecast>('/analytics/forecast', {
      params: branchId ? { branch_id: branchId } : undefined,
    });
    return data;
  },
  async listNotifications(unreadOnly = false): Promise<NotificationItem[]> {
    const { data } = await apiClient.get<NotificationItem[]>('/notifications', {
      params: unreadOnly ? { unread_only: true } : undefined,
    });
    return data;
  },
  async markNotificationRead(id: string): Promise<NotificationItem> {
    const { data } = await apiClient.patch<NotificationItem>(`/notifications/${id}/read`);
    return data;
  },
  async runNotificationScan(): Promise<{ created_count: number; skipped_duplicates: number }> {
    const { data } = await apiClient.post('/notifications/scan');
    return data;
  },
  async markAllNotificationsRead(): Promise<void> {
    await apiClient.post('/notifications/mark-all-read');
  },
  async getNotificationPreferences(): Promise<NotificationPreference[]> {
    const { data } = await apiClient.get<NotificationPreference[]>('/notifications/preferences');
    return data;
  },
  async updateNotificationPreferences(
    preferences: NotificationPreference[]
  ): Promise<NotificationPreference[]> {
    const { data } = await apiClient.put<NotificationPreference[]>('/notifications/preferences', {
      preferences,
    });
    return data;
  },
  async listBranches(): Promise<BranchItem[]> {
    const { data } = await apiClient.get<BranchItem[]>('/branches');
    return data;
  },
  async createBranch(payload: {
    name: string;
    code: string;
    address?: string;
    phone?: string;
  }): Promise<BranchItem> {
    const { data } = await apiClient.post<BranchItem>('/branches', payload);
    return data;
  },
  async transferStock(payload: {
    source_batch_id: string;
    target_branch_id: string;
    quantity: number;
    notes?: string;
  }): Promise<unknown> {
    const { data } = await apiClient.post('/branches/transfer', payload);
    return data;
  },
  async compareBranches(): Promise<BranchComparison[]> {
    const { data } = await apiClient.get<BranchComparison[]>('/branches/comparison');
    return data;
  },
};
