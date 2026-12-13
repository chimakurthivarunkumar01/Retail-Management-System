import React, { useEffect, useState } from 'react';
import { ArrowRightLeft, Plus } from 'lucide-react';
import { catalogService } from '../services/catalogService';
import {
  intelligenceService,
  type BranchComparison,
  type BranchItem,
} from '../services/intelligenceService';
import type { Product, StockBatch } from '../types/catalog';

export const BranchesPage: React.FC = () => {
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [comparison, setComparison] = useState<BranchComparison[]>([]);
  const [batches, setBatches] = useState<StockBatch[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [address, setAddress] = useState('');

  const [sourceBatchId, setSourceBatchId] = useState('');
  const [targetBranchId, setTargetBranchId] = useState('');
  const [transferQty, setTransferQty] = useState('1');
  const [transferNotes, setTransferNotes] = useState('Inter-branch FEFO transfer');
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      const [b, c, bts, prods] = await Promise.all([
        intelligenceService.listBranches(),
        intelligenceService.compareBranches(),
        catalogService.listBatches(),
        catalogService.listProducts(),
      ]);
      setBranches(b);
      setComparison(c);
      setBatches(bts.filter((item) => item.qty_remaining > 0 && item.status === 'active'));
      setProducts(prods);
    } catch {
      setError('Failed to load branch overview.');
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await intelligenceService.createBranch({ name, code, address: address || undefined });
      setName('');
      setCode('');
      setAddress('');
      setNotice('Branch added successfully.');
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Failed to create branch.');
    }
  };

  const handleTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await intelligenceService.transferStock({
        source_batch_id: sourceBatchId,
        target_branch_id: targetBranchId,
        quantity: Number(transferQty),
        notes: transferNotes,
      });
      setNotice('Stock batch transferred with preserved expiry date.');
      setSourceBatchId('');
      setTransferQty('1');
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Stock transfer failed.');
    }
  };

  const prodMap = Object.fromEntries(products.map((p) => [p.id, p]));
  const branchMap = Object.fromEntries(branches.map((b) => [b.id, b]));

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-medium">Multi-Branch Management</h2>
        <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
          Compare live stock valuation, sales performance, and transfer batches with preserved expiry dates.
        </p>
      </div>

      {notice && (
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">
          {notice}
        </div>
      )}
      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      <form
        onSubmit={handleCreate}
        className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 flex flex-col sm:flex-row gap-3"
      >
        <input
          required
          placeholder="Branch name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="flex-1 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-4 py-2 text-sm"
        />
        <input
          required
          placeholder="Code (e.g. BR-02)"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          className="w-36 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-4 py-2 text-sm"
        />
        <input
          placeholder="Address (optional)"
          value={address}
          onChange={(e) => setAddress(e.target.value)}
          className="flex-1 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-4 py-2 text-sm"
        />
        <button
          type="submit"
          className="inline-flex h-10 items-center justify-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
        >
          <Plus className="h-4 w-4" /> Add Branch
        </button>
      </form>

      {/* Inter-Branch Transfer */}
      <form
        onSubmit={handleTransfer}
        className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 space-y-3"
      >
        <h3 className="text-base font-medium flex items-center gap-2">
          <ArrowRightLeft className="h-4 w-4 text-periwinkle" /> Inter-Branch FEFO Stock Transfer
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
          <select
            required
            value={sourceBatchId}
            onChange={(e) => setSourceBatchId(e.target.value)}
            className="sm:col-span-2 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
          >
            <option value="">Select Source Batch</option>
            {batches.map((b) => (
              <option key={b.id} value={b.id}>
                {prodMap[b.product_id]?.name || 'Product'} · {b.batch_number} ({branchMap[b.branch_id]?.code || 'Branch'} · {b.qty_remaining} left)
              </option>
            ))}
          </select>
          <select
            required
            value={targetBranchId}
            onChange={(e) => setTargetBranchId(e.target.value)}
            className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
          >
            <option value="">Target Branch</option>
            {branches.map((b) => (
              <option key={b.id} value={b.id}>{b.name} ({b.code})</option>
            ))}
          </select>
          <input
            required
            type="number"
            min={1}
            value={transferQty}
            onChange={(e) => setTransferQty(e.target.value)}
            placeholder="Quantity"
            className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
          />
        </div>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            value={transferNotes}
            onChange={(e) => setTransferNotes(e.target.value)}
            placeholder="Transfer notes"
            className="flex-1 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={!sourceBatchId || !targetBranchId}
            className="h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover disabled:opacity-50 px-5 text-sm font-medium text-white"
          >
            Transfer Batch
          </button>
        </div>
      </form>

      <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
            <tr>
              <th className="px-5 py-3.5">Branch ({branches.length})</th>
              <th className="px-5 py-3.5">Code</th>
              <th className="px-5 py-3.5">Active Units</th>
              <th className="px-5 py-3.5">Inventory Cost</th>
              <th className="px-5 py-3.5">Total Sales</th>
              <th className="px-5 py-3.5">Orders</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {comparison.map((row) => (
              <tr key={row.branch_id}>
                <td className="px-5 py-3.5 font-medium">{row.branch_name}</td>
                <td className="px-5 py-3.5 font-mono text-xs">{row.branch_code}</td>
                <td className="px-5 py-3.5">{row.active_stock_units}</td>
                <td className="px-5 py-3.5">₹{row.inventory_purchase_value}</td>
                <td className="px-5 py-3.5 font-medium">₹{row.total_sales_revenue}</td>
                <td className="px-5 py-3.5">{row.sales_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
