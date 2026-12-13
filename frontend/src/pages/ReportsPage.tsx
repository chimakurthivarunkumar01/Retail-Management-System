import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet, FileText } from 'lucide-react';
import { apiClient } from '../services/api';
import { catalogService } from '../services/catalogService';
import type { Category } from '../types/catalog';

const REPORT_CARDS = [
  { key: 'inventory', title: 'Inventory Valuation Report', desc: 'Active stock quantities, purchase cost value, and selling value per SKU.' },
  { key: 'expiry', title: 'Batch Expiry Report', desc: 'All batches with expiry dates, days remaining, and at-risk cost exposure.' },
  { key: 'sales', title: 'Sales & Invoice Report', desc: 'Invoice-level revenue, discounts, taxes, and payment settlement status.' },
  { key: 'purchase', title: 'Purchase Order Report', desc: 'PO numbers, supplier totals, order dates, and receiving status.' },
  { key: 'supplier', title: 'Supplier Performance Report', desc: 'Lead times, order counts, and cumulative spend per supplier.' },
  { key: 'low_stock', title: 'Low-Stock Deficit Report', desc: 'Products currently at or below minimum stock thresholds.' },
  { key: 'profit_loss', title: 'Profit & Loss Estimate', desc: 'Revenue, cost of goods sold, gross profit, and expired inventory losses.' },
  { key: 'damaged_stock', title: 'Damaged Stock Report', desc: 'Recorded damaged-inventory write-offs and estimated cost loss.' },
  { key: 'stock_movement', title: 'Stock Movement Ledger', desc: 'Complete append-only audit trail of stock-in, sales, returns, and transfers.' },
];

export const ReportsPage: React.FC = () => {
  const [pnl, setPnl] = useState<Record<string, string> | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [categoryId, setCategoryId] = useState('');

  useEffect(() => {
    catalogService.listCategories().then(setCategories).catch(() => {});
  }, []);

  useEffect(() => {
    apiClient
      .get('/reports/profit_loss', {
        params: {
          start_date: startDate || undefined,
          end_date: endDate || undefined,
          category_id: categoryId || undefined,
        },
      })
      .then((res) => setPnl(res.data?.rows?.[0] || null))
      .catch(() => {});
  }, [startDate, endDate, categoryId]);

  const downloadReport = async (reportKey: string, format: 'csv' | 'xlsx' | 'pdf') => {
    const { data } = await apiClient.get<Blob>(`/reports/${reportKey}`, {
      params: {
        export_format: format,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        category_id: categoryId || undefined,
      },
      responseType: 'blob',
    });
    const url = URL.createObjectURL(data);
    const a = document.createElement('a');
    a.href = url;
    a.download = `smartretail-${reportKey}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-medium">Reports &amp; Exports</h2>
        <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
          Export audit-ready CSV, Excel (.xlsx), and PDF reports filtered by date range and category.
        </p>
      </div>

      {/* Filters */}
      <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-4 flex flex-wrap items-center gap-3 text-sm">
        <div className="flex items-center gap-2 text-xs">
          <span className="opacity-70">From</span>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="h-9 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3"
          />
          <span className="opacity-70">To</span>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="h-9 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3"
          />
        </div>
        <select
          value={categoryId}
          onChange={(e) => setCategoryId(e.target.value)}
          className="h-9 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 text-sm"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
      </div>

      {pnl && (
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-6">
          <h3 className="text-base font-medium mb-4">Profit &amp; Loss Snapshot</h3>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-4 text-sm">
            <div>
              <div className="text-xs opacity-65">Revenue</div>
              <div className="mt-1 text-lg font-medium">₹{pnl.total_revenue}</div>
            </div>
            <div>
              <div className="text-xs opacity-65">COGS</div>
              <div className="mt-1 text-lg font-medium">₹{pnl.cost_of_goods_sold}</div>
            </div>
            <div>
              <div className="text-xs opacity-65">Gross Profit</div>
              <div className="mt-1 text-lg font-medium text-emerald-400">₹{pnl.estimated_gross_profit}</div>
            </div>
            <div>
              <div className="text-xs opacity-65">Expiry Loss</div>
              <div className="mt-1 text-lg font-medium text-rose-400">₹{pnl.expired_inventory_loss}</div>
            </div>
            <div>
              <div className="text-xs opacity-65">Net Margin</div>
              <div className="mt-1 text-lg font-medium">₹{pnl.net_margin_after_expiry_loss}</div>
            </div>
          </div>
        </section>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {REPORT_CARDS.map((r) => (
          <article
            key={r.key}
            className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 flex flex-col justify-between"
          >
            <div>
              <h3 className="font-medium text-base">{r.title}</h3>
              <p className="mt-2 text-sm opacity-70">{r.desc}</p>
            </div>
            <div className="mt-5 grid grid-cols-3 gap-2">
              <button
                type="button"
                onClick={() => downloadReport(r.key, 'csv')}
                className="inline-flex h-9 items-center justify-center gap-1 rounded-pill bg-periwinkle hover:bg-periwinkle-hover text-xs font-medium text-white"
              >
                <Download className="h-3.5 w-3.5" /> CSV
              </button>
              <button
                type="button"
                onClick={() => downloadReport(r.key, 'xlsx')}
                className="inline-flex h-9 items-center justify-center gap-1 rounded-pill border border-black/10 dark:border-white/10 text-xs font-medium hover:bg-black/5 dark:hover:bg-white/10"
              >
                <FileSpreadsheet className="h-3.5 w-3.5" /> Excel
              </button>
              <button
                type="button"
                onClick={() => downloadReport(r.key, 'pdf')}
                className="inline-flex h-9 items-center justify-center gap-1 rounded-pill border border-black/10 dark:border-white/10 text-xs font-medium hover:bg-black/5 dark:hover:bg-white/10"
              >
                <FileText className="h-3.5 w-3.5" /> PDF
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
};
