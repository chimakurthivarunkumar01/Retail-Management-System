import React, { useEffect, useState } from 'react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import {
  intelligenceService,
  type BranchItem,
  type DashboardData,
  type DemandForecast,
  type ReorderRecommendation,
} from '../services/intelligenceService';

export const AnalyticsPage: React.FC = () => {
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [reorders, setReorders] = useState<ReorderRecommendation[]>([]);
  const [forecast, setForecast] = useState<DemandForecast | null>(null);
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [branchId, setBranchId] = useState('');

  useEffect(() => {
    intelligenceService.listBranches().then(setBranches).catch(() => {});
  }, []);

  useEffect(() => {
    Promise.all([
      intelligenceService.getDashboard({ branch_id: branchId || undefined }),
      intelligenceService.getReorderRecommendations(branchId || undefined),
      intelligenceService.getDemandForecast(branchId || undefined),
    ])
      .then(([d, r, f]) => {
        setDash(d);
        setReorders(r);
        setForecast(f);
      })
      .catch(() => {});
  }, [branchId]);

  const catPerf =
    dash?.category_distribution.map((c) => ({
      name: c.category_name,
      revenue: Number(c.sales_revenue),
      stockValue: Number(c.stock_value),
    })) || [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">Intelligent Analytics &amp; Recommendations</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Deterministic reorder planning, product profitability, turnover, and priority-selling batch rules.
          </p>
        </div>
        <select
          value={branchId}
          onChange={(e) => setBranchId(e.target.value)}
          className="h-10 rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 text-sm"
        >
          <option value="">All Branches</option>
          {branches.map((b) => (
            <option key={b.id} value={b.id}>{b.name}</option>
          ))}
        </select>
      </div>

      {/* Extra Losses & Health Snapshot */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">Damaged Stock Loss</div>
          <div className="mt-2 text-xl font-medium text-rose-400">₹{dash?.damaged_stock_loss ?? '0.00'}</div>
        </div>
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">Zero-Sales SKUs (30d)</div>
          <div className="mt-2 text-xl font-medium">{dash?.zero_sales_products.length ?? 0}</div>
        </div>
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">Excessive Stock SKUs</div>
          <div className="mt-2 text-xl font-medium text-amber-400">{dash?.excessive_inventory.length ?? 0}</div>
        </div>
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">Priority-Sell Batches (≤15d)</div>
          <div className="mt-2 text-xl font-medium text-amber-400">{dash?.priority_selling_batches.length ?? 0}</div>
        </div>
      </div>

      {/* Smart Reorder Recommendations */}
      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <div className="px-5 py-4 border-b border-black/10 dark:border-white/[0.06]">
          <h3 className="text-base font-medium">Smart Reorder Recommendations ({reorders.length})</h3>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
            <tr>
              <th className="px-5 py-3">Product</th>
              <th className="px-5 py-3">Stock / Min</th>
              <th className="px-5 py-3">Avg Daily Sales</th>
              <th className="px-5 py-3">Coverage</th>
              <th className="px-5 py-3">Suggested Order</th>
              <th className="px-5 py-3">Priority</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {reorders.map((r) => (
              <tr key={r.product_id}>
                <td className="px-5 py-3.5">
                  <div className="font-medium">{r.name}</div>
                  <div className="text-xs opacity-65">{r.reason}</div>
                </td>
                <td className="px-5 py-3.5">{r.available_stock} / {r.min_stock_threshold}</td>
                <td className="px-5 py-3.5">{r.avg_daily_sales}/day</td>
                <td className="px-5 py-3.5">{r.estimated_days_coverage ? `${r.estimated_days_coverage}d` : '—'}</td>
                <td className="px-5 py-3.5 font-medium text-periwinkle">+{r.recommended_order_qty} units</td>
                <td className="px-5 py-3.5">
                  <span className="rounded-pill bg-periwinkle/15 text-periwinkle px-2.5 py-0.5 text-xs uppercase">
                    {r.priority}
                  </span>
                </td>
              </tr>
            ))}
            {reorders.length === 0 && (
              <tr>
                <td colSpan={6} className="px-5 py-8 text-center opacity-60">
                  All active products are above safety stock and lead-time coverage thresholds.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      {/* Category Performance & Profitability */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-4">Category Sales Performance (₹)</h3>
          {catPerf.length === 0 ? (
            <p className="py-12 text-center text-sm opacity-60">No category performance data yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={catPerf}>
                  <XAxis dataKey="name" stroke="#8E8EA0" fontSize={11} />
                  <YAxis stroke="#8E8EA0" fontSize={11} />
                  <Tooltip />
                  <Bar dataKey="revenue" name="Sales Revenue" fill="#5266EB" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 overflow-x-auto">
          <h3 className="text-base font-medium mb-3">Product Profitability &amp; Stock Turnover</h3>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-black/10 dark:border-white/[0.06] uppercase opacity-65">
              <tr>
                <th className="py-2 pr-3">Product</th>
                <th className="py-2 pr-3">Revenue</th>
                <th className="py-2 pr-3">Profit</th>
                <th className="py-2 pr-3">Margin</th>
                <th className="py-2">Turnover</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
              {dash?.product_profitability.slice(0, 8).map((p) => (
                <tr key={p.product_id}>
                  <td className="py-2.5 pr-3 font-medium">{p.name}</td>
                  <td className="py-2.5 pr-3">₹{p.revenue}</td>
                  <td className="py-2.5 pr-3 text-emerald-400">₹{p.gross_profit}</td>
                  <td className="py-2.5 pr-3">{p.margin_pct}%</td>
                  <td className="py-2.5">{p.stock_turnover}×</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </div>

      {/* Priority Batches & Excessive Stock */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Priority Selling Batches (Expiring ≤15d)</h3>
          <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-sm">
            {dash?.priority_selling_batches.map((b) => (
              <li key={b.batch_id} className="py-2.5 flex justify-between gap-2">
                <div>
                  <div className="font-medium">{b.product_name}</div>
                  <div className="text-xs font-mono opacity-65">{b.batch_number} · {b.qty_remaining} units</div>
                </div>
                <span className="text-xs text-amber-400 font-medium">{b.days_until_expiry}d left</span>
              </li>
            ))}
            {(!dash || dash.priority_selling_batches.length === 0) && (
              <li className="py-6 text-center text-xs opacity-60">No batches expiring within 15 days.</li>
            )}
          </ul>
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Excessive Inventory Alerts</h3>
          <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-sm">
            {dash?.excessive_inventory.map((e) => (
              <li key={e.product_id} className="py-2.5 flex justify-between gap-2">
                <div>
                  <div className="font-medium">{e.name}</div>
                  <div className="text-xs opacity-65">
                    {e.available_stock} in stock (max {e.max_stock_threshold}) · +{e.excess_units} excess
                  </div>
                </div>
                <span className="text-xs font-medium text-amber-400">₹{e.immobilized_cost_value}</span>
              </li>
            ))}
            {(!dash || dash.excessive_inventory.length === 0) && (
              <li className="py-6 text-center text-xs opacity-60">No overstocked products detected.</li>
            )}
          </ul>
        </section>
      </div>

      {/* Demand Forecasting & Anomaly Detection */}
      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <div className="px-5 py-4 border-b border-black/10 dark:border-white/[0.06] flex items-center justify-between">
          <h3 className="text-base font-medium">7-Day Demand Forecasting &amp; Anomaly Detection</h3>
          <span className="text-xs opacity-60">{forecast?.model_name || 'WeightedMovingAverage+ZScore'}</span>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
            <tr>
              <th className="px-5 py-3">Product</th>
              <th className="px-5 py-3">Demand Class</th>
              <th className="px-5 py-3">Hist. Daily Avg</th>
              <th className="px-5 py-3">Predicted 7d</th>
              <th className="px-5 py-3">MAE / RMSE</th>
              <th className="px-5 py-3">Anomaly</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {forecast?.items.slice(0, 10).map((f) => (
              <tr key={f.product_id}>
                <td className="px-5 py-3 font-medium">{f.name}</td>
                <td className="px-5 py-3 capitalize">{f.demand_class.replace('_', ' ')}</td>
                <td className="px-5 py-3">{f.historical_daily_avg}/day</td>
                <td className="px-5 py-3 font-medium text-periwinkle">{f.predicted_next_7d_units} units</td>
                <td className="px-5 py-3 text-xs opacity-70">
                  {f.mae && f.rmse ? `${f.mae} / ${f.rmse}` : 'Insufficient history'}
                </td>
                <td className="px-5 py-3 text-xs">
                  {f.anomaly_detected ? (
                    <span className="text-amber-400">{f.anomaly_note}</span>
                  ) : (
                    <span className="opacity-60">Normal</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {/* Fast / Slow Movers */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Fast-Moving Products (30d)</h3>
          <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-sm">
            {dash?.fast_moving_products.map((p) => (
              <li key={p.product_id} className="py-2.5 flex justify-between">
                <span>{p.name}</span>
                <span className="font-medium">{p.units_sold} sold · ₹{p.revenue}</span>
              </li>
            ))}
          </ul>
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Slow-Moving / Zero-Sale Products</h3>
          <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-sm">
            {dash?.slow_moving_products.map((p) => (
              <li key={p.product_id} className="py-2.5 flex justify-between">
                <span>{p.name}</span>
                <span className="opacity-70">{p.units_sold} sold · {p.available_stock} in stock</span>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
};
