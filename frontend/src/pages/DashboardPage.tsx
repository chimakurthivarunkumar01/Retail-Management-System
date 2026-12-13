import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Bell, Plus, Receipt, ShieldAlert } from 'lucide-react';
import {
  intelligenceService,
  type BranchItem,
  type DashboardData,
} from '../services/intelligenceService';

const CHART_COLORS = ['#5266EB', '#10B981', '#F59E0B', '#F43F5E', '#8B5CF6'];

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [branchId, setBranchId] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [periodView, setPeriodView] = useState<'daily' | 'weekly' | 'monthly'>('daily');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, br] = await Promise.all([
        intelligenceService.getDashboard({
          branch_id: branchId || undefined,
          start_date: startDate || undefined,
          end_date: endDate || undefined,
        }),
        intelligenceService.listBranches(),
      ]);
      setData(dash);
      setBranches(br);
    } catch {
      setError('Unable to load dashboard metrics. Please verify the API connection.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, [branchId, startDate, endDate]);

  const salesSeries =
    periodView === 'daily'
      ? data?.daily_sales_series.map((p) => ({ label: p.date.slice(5), revenue: Number(p.revenue) })) || []
      : periodView === 'weekly'
      ? data?.weekly_sales_series.map((p) => ({ label: p.label, revenue: Number(p.revenue) })) || []
      : data?.monthly_sales_series.map((p) => ({ label: p.label, revenue: Number(p.revenue) })) || [];

  const categoryData =
    data?.category_distribution.map((c) => ({
      name: c.category_name,
      value: Number(c.stock_value),
      units: c.stock_units,
    })) || [];

  const stockBreakdown = data?.stock_status_breakdown || [];
  const expiryBreakdown = data?.expiry_status_breakdown || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">Executive Overview</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Live inventory valuation, FEFO expiry exposure, and real-time store sales.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/app/billing"
            className="inline-flex h-10 items-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
          >
            <Receipt className="h-4 w-4" /> New POS Sale
          </Link>
          <Link
            to="/app/products"
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <Plus className="h-4 w-4" /> Products
          </Link>
          <Link
            to="/app/expiry"
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <ShieldAlert className="h-4 w-4" /> Expiry Center
          </Link>
        </div>
      </div>

      {/* Filters */}
      <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-4 flex flex-wrap items-center gap-3">
        <select
          value={branchId}
          onChange={(e) => setBranchId(e.target.value)}
          aria-label="Filter by branch"
          className="h-9 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 text-sm"
        >
          <option value="">All Branches</option>
          {branches.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name} ({b.code})
            </option>
          ))}
        </select>
        <div className="flex items-center gap-2 text-xs">
          <span className="opacity-70">From</span>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="h-9 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 text-sm"
          />
          <span className="opacity-70">To</span>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="h-9 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 text-sm"
          />
        </div>
        {(branchId || startDate || endDate) && (
          <button
            type="button"
            onClick={() => {
              setBranchId('');
              setStartDate('');
              setEndDate('');
            }}
            className="text-xs text-periwinkle hover:underline"
          >
            Reset filters
          </button>
        )}
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {/* KPI Grid */}
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="h-24 rounded-card bg-white dark:bg-night-panel animate-pulse border border-black/5 dark:border-white/[0.05]" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: "Today's Sales", value: `₹${data?.today_sales ?? '0.00'}` },
            { label: 'Period Sales', value: `₹${data?.monthly_sales ?? '0.00'}` },
            { label: 'Est. Gross Profit', value: `₹${data?.estimated_gross_profit ?? '0.00'}`, accent: 'text-emerald-400' },
            { label: 'Expiry Loss', value: `₹${data?.expiry_financial_loss ?? '0.00'}`, accent: 'text-rose-400' },
            { label: 'Inventory Cost Value', value: `₹${data?.inventory_purchase_value ?? '0.00'}` },
            { label: 'Est. Selling Value', value: `₹${data?.estimated_selling_value ?? '0.00'}` },
            { label: 'Products / Sellable Units', value: `${data?.total_products ?? 0} / ${data?.total_stock_quantity ?? 0}` },
            {
              label: 'Low / OOS · Expiring / Exp',
              value: `${data?.low_stock_count ?? 0}/${data?.out_of_stock_count ?? 0} · ${data?.expiring_soon_count ?? 0}/${data?.expired_count ?? 0}`,
              accent: 'text-amber-400',
            },
          ].map((card) => (
            <div
              key={card.label}
              className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5"
            >
              <div className="text-xs uppercase tracking-wider opacity-65">{card.label}</div>
              <div className={`mt-2 text-xl font-medium ${card.accent || ''}`}>{card.value}</div>
            </div>
          ))}
        </div>
      )}

      {/* Charts Row 1: Revenue Trend + Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="lg:col-span-2 rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-6">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
            <h3 className="text-base font-medium">Revenue Trend (₹)</h3>
            <div className="inline-flex rounded-pill bg-black/5 dark:bg-night-elevated p-1 text-xs">
              {(['daily', 'weekly', 'monthly'] as const).map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setPeriodView(mode)}
                  className={`rounded-pill px-3 py-1 capitalize font-medium ${
                    periodView === mode ? 'bg-periwinkle text-white' : 'opacity-70'
                  }`}
                >
                  {mode}
                </button>
              ))}
            </div>
          </div>
          {salesSeries.length === 0 ? (
            <p className="py-16 text-center text-sm opacity-60">
              Complete sales in POS Billing to populate revenue charts.
            </p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={salesSeries}>
                  <XAxis dataKey="label" stroke="#8E8EA0" fontSize={12} />
                  <YAxis stroke="#8E8EA0" fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="revenue" fill="#5266EB" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-6">
          <h3 className="text-base font-medium mb-4">Data-Driven Business Insights</h3>
          <ul className="space-y-3 text-sm">
            {data?.business_insights.map((insight, idx) => (
              <li
                key={idx}
                className="rounded-xl bg-black/[0.03] dark:bg-night-elevated/80 border border-black/5 dark:border-white/[0.05] p-3.5"
              >
                {insight}
              </li>
            ))}
            {(!data || data.business_insights.length === 0) && (
              <li className="text-sm opacity-60">
                Insights generate automatically from recorded sales, batches, and expiry windows.
              </li>
            )}
          </ul>
        </section>
      </div>

      {/* Charts Row 2: Category Distribution + Stock Status + Expiry Status */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Category Stock Value</h3>
          {categoryData.length === 0 ? (
            <p className="py-12 text-center text-xs opacity-60">No categorized inventory yet.</p>
          ) : (
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={categoryData} dataKey="value" nameKey="name" innerRadius={42} outerRadius={76}>
                    {categoryData.map((_, idx) => (
                      <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Stock Status Breakdown</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stockBreakdown}>
                <XAxis dataKey="status" stroke="#8E8EA0" fontSize={11} />
                <YAxis stroke="#8E8EA0" fontSize={11} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#10B981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Expiry Batch Status</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={expiryBreakdown}>
                <XAxis dataKey="status" stroke="#8E8EA0" fontSize={11} />
                <YAxis stroke="#8E8EA0" fontSize={11} allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Recent Transactions & Recent Notifications */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-base font-medium">Recent Stock Movements</h3>
            <Link to="/app/inventory" className="text-xs text-periwinkle hover:underline">
              View ledger
            </Link>
          </div>
          <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-sm">
            {data?.recent_transactions.map((t) => (
              <li key={t.id} className="py-2.5 flex items-center justify-between gap-2">
                <div>
                  <div className="font-medium">{t.product_name}</div>
                  <div className="text-xs opacity-65 capitalize">{t.tx_type.replace('_', ' ')}</div>
                </div>
                <span className={`font-medium ${t.qty_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {t.qty_delta >= 0 ? `+${t.qty_delta}` : t.qty_delta}
                </span>
              </li>
            ))}
            {(!data || data.recent_transactions.length === 0) && (
              <li className="py-6 text-center text-xs opacity-60">No inventory movements recorded yet.</li>
            )}
          </ul>
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-base font-medium flex items-center gap-2">
              <Bell className="h-4 w-4 text-periwinkle" /> Recent Alerts
            </h3>
            <Link to="/app/notifications" className="text-xs text-periwinkle hover:underline">
              Notification center
            </Link>
          </div>
          <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-sm">
            {data?.recent_notifications.map((n) => (
              <li key={n.id} className="py-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium">{n.title}</span>
                  <span className="text-[11px] uppercase opacity-70">{n.severity}</span>
                </div>
                <p className="text-xs opacity-65 mt-0.5">{n.message}</p>
              </li>
            ))}
            {(!data || data.recent_notifications.length === 0) && (
              <li className="py-6 text-center text-xs opacity-60">
                No alerts yet. Run an alert scan in Notifications.
              </li>
            )}
          </ul>
        </section>
      </div>
    </div>
  );
};
