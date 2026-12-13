import React, { useEffect, useState } from 'react';
import { Calendar, Download, List } from 'lucide-react';
import { apiClient } from '../services/api';
import { intelligenceService, type BranchItem } from '../services/intelligenceService';
import { operationsService, type ExpirySummary } from '../services/operationsService';

export const ExpiryCenterPage: React.FC = () => {
  const [summary, setSummary] = useState<ExpirySummary | null>(null);
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [branchId, setBranchId] = useState('');
  const [bucketFilter, setBucketFilter] = useState<string>('all');
  const [viewMode, setViewMode] = useState<'list' | 'calendar'>('list');

  const loadSummary = () => {
    operationsService.getExpirySummary(branchId || undefined).then(setSummary).catch(() => {});
  };

  useEffect(() => {
    intelligenceService.listBranches().then(setBranches).catch(() => {});
  }, []);

  useEffect(() => {
    loadSummary();
  }, [branchId]);

  const handleWriteOff = async (batchId: string, batchNumber: string) => {
    if (!window.confirm(`Write off expired batch ${batchNumber} and remove remaining units from shelf?`)) {
      return;
    }
    await operationsService.writeOffBatch(batchId);
    loadSummary();
  };

  const handleExportExpiryReport = async () => {
    const { data } = await apiClient.get<string>('/reports/expiry', {
      params: { export_format: 'csv' },
      responseType: 'text',
    });
    const blob = new Blob([data], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'smartretail-expiry-report.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const visible =
    summary?.batches.filter((b) => bucketFilter === 'all' || b.bucket === bucketFilter) || [];

  const calendarGrouped = visible.reduce<Record<string, typeof visible>>((acc, item) => {
    acc[item.expiry_date] = acc[item.expiry_date] || [];
    acc[item.expiry_date].push(item);
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">Smart Expiry Center</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Expired batches are automatically blocked at POS. Review 0, 3, 7, 15, and 30-day alerts below.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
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
          <button
            type="button"
            onClick={handleExportExpiryReport}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <Download className="h-4 w-4" /> Export Report
          </button>
          <div className="inline-flex rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-1">
            <button
              type="button"
              onClick={() => setViewMode('list')}
              className={`inline-flex items-center gap-1.5 h-8 rounded-pill px-3 text-xs font-medium ${
                viewMode === 'list' ? 'bg-periwinkle text-white' : 'opacity-70'
              }`}
            >
              <List className="h-3.5 w-3.5" /> List
            </button>
            <button
              type="button"
              onClick={() => setViewMode('calendar')}
              className={`inline-flex items-center gap-1.5 h-8 rounded-pill px-3 text-xs font-medium ${
                viewMode === 'calendar' ? 'bg-periwinkle text-white' : 'opacity-70'
              }`}
            >
              <Calendar className="h-3.5 w-3.5" /> Calendar
            </button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">Expired Batches</div>
          <div className="mt-2 text-2xl font-medium text-rose-400">
            {summary?.expired_batches_count ?? 0}
          </div>
        </div>
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">Expired Financial Loss</div>
          <div className="mt-2 text-2xl font-medium text-rose-400">
            ₹{summary?.expired_financial_loss ?? '0.00'}
          </div>
        </div>
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">Expiring Within 30d</div>
          <div className="mt-2 text-2xl font-medium text-amber-400">
            {summary?.expiring_soon_batches_count ?? 0}
          </div>
        </div>
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <div className="text-xs uppercase opacity-65">At-Risk 30d Value</div>
          <div className="mt-2 text-2xl font-medium text-amber-400">
            ₹{summary?.at_risk_30d_value ?? '0.00'}
          </div>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {['all', 'expired', 'today', '3d', '7d', '15d', '30d'].map((b) => (
          <button
            key={b}
            type="button"
            onClick={() => setBucketFilter(b)}
            className={`h-8 rounded-pill px-4 text-xs font-medium uppercase ${
              bucketFilter === b
                ? 'bg-periwinkle text-white'
                : 'bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06]'
            }`}
          >
            {b}
          </button>
        ))}
      </div>

      {viewMode === 'list' ? (
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
              <tr>
                <th className="px-5 py-3.5">Product &amp; Batch</th>
                <th className="px-5 py-3.5">Expiry</th>
                <th className="px-5 py-3.5">Qty</th>
                <th className="px-5 py-3.5">At-Risk Value</th>
                <th className="px-5 py-3.5">Action Guidance</th>
                <th className="px-5 py-3.5 text-right">Write-Off</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
              {visible.map((item) => (
                <tr key={item.batch_id}>
                  <td className="px-5 py-3.5">
                    <div className="font-medium">{item.product_name}</div>
                    <div className="font-mono text-xs opacity-65">{item.batch_number}</div>
                  </td>
                  <td className="px-5 py-3.5">
                    <div>{item.expiry_date}</div>
                    <div className="text-xs opacity-65">{item.days_until_expiry}d</div>
                  </td>
                  <td className="px-5 py-3.5">{item.qty_remaining}</td>
                  <td className="px-5 py-3.5">₹{item.at_risk_cost_value}</td>
                  <td className="px-5 py-3.5 text-xs opacity-80 max-w-xs">{item.recommendation}</td>
                  <td className="px-5 py-3.5 text-right">
                    {item.bucket === 'expired' && (
                      <button
                        type="button"
                        onClick={() => handleWriteOff(item.batch_id, item.batch_number)}
                        className="h-8 rounded-pill bg-rose-500/20 hover:bg-rose-500/30 text-rose-400 px-3 text-xs font-medium"
                      >
                        Write Off
                      </button>
                    )}
                  </td>
                </tr>
              ))}
              {visible.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center opacity-60">
                    No batches in this expiry window.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Object.entries(calendarGrouped)
            .sort(([d1], [d2]) => d1.localeCompare(d2))
            .map(([expDate, batchItems]) => (
              <section
                key={expDate}
                className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5"
              >
                <div className="flex items-center justify-between border-b border-black/10 dark:border-white/10 pb-2 mb-3">
                  <span className="font-medium text-sm">{expDate}</span>
                  <span className="text-xs opacity-65">{batchItems.length} batch(es)</span>
                </div>
                <ul className="space-y-2.5 text-sm">
                  {batchItems.map((b) => (
                    <li key={b.batch_id} className="flex items-center justify-between gap-2">
                      <div>
                        <div className="font-medium">{b.product_name}</div>
                        <div className="text-xs opacity-60 font-mono">
                          {b.batch_number} · {b.qty_remaining} units
                        </div>
                      </div>
                      <span
                        className={`rounded-pill px-2 py-0.5 text-[11px] uppercase ${
                          b.bucket === 'expired'
                            ? 'bg-rose-500/15 text-rose-400'
                            : 'bg-amber-500/15 text-amber-400'
                        }`}
                      >
                        {b.bucket}
                      </span>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
          {Object.keys(calendarGrouped).length === 0 && (
            <div className="col-span-full rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-10 text-center text-sm opacity-60">
              No scheduled expiry dates in this filter window.
            </div>
          )}
        </div>
      )}
    </div>
  );
};
