import React, { useEffect, useState } from 'react';
import { Plus, SlidersHorizontal } from 'lucide-react';
import { catalogService } from '../services/catalogService';
import { intelligenceService, type BranchItem } from '../services/intelligenceService';
import type { InventoryTransaction, Product, StockBatch, Supplier } from '../types/catalog';

export const InventoryPage: React.FC = () => {
  const [batches, setBatches] = useState<StockBatch[]>([]);
  const [transactions, setTransactions] = useState<InventoryTransaction[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [branchFilter, setBranchFilter] = useState('');
  const [tab, setTab] = useState<'batches' | 'ledger'>('batches');
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [showStockIn, setShowStockIn] = useState(false);
  const [stockInForm, setStockInForm] = useState({
    product_id: '',
    branch_id: '',
    supplier_id: '',
    batch_number: '',
    qty_received: '10',
    purchase_date: new Date().toISOString().slice(0, 10),
    mfg_date: '',
    expiry_date: '',
    purchase_price: '0',
  });

  const [adjustBatch, setAdjustBatch] = useState<StockBatch | null>(null);
  const [adjustForm, setAdjustForm] = useState({
    qty_delta: '-1',
    tx_type: 'adjustment',
    notes: '',
  });

  const loadAll = async () => {
    setError(null);
    try {
      const [b, t, prods, brs, sups] = await Promise.all([
        catalogService.listBatches(branchFilter ? { branch_id: branchFilter } : undefined),
        catalogService.listTransactions(branchFilter ? { branch_id: branchFilter } : undefined),
        catalogService.listProducts(),
        intelligenceService.listBranches(),
        catalogService.listSuppliers().catch(() => [] as Supplier[]),
      ]);
      setBatches(b);
      setTransactions(t);
      setProducts(prods);
      setBranches(brs);
      setSuppliers(sups);
    } catch {
      setError('Failed to load batch inventory.');
    }
  };

  useEffect(() => {
    loadAll();
  }, [branchFilter]);

  const prodMap = Object.fromEntries(products.map((p) => [p.id, p]));
  const branchMap = Object.fromEntries(branches.map((b) => [b.id, b]));

  const handleStockIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await catalogService.stockInBatch({
        product_id: stockInForm.product_id,
        branch_id: stockInForm.branch_id || undefined,
        supplier_id: stockInForm.supplier_id || undefined,
        batch_number: stockInForm.batch_number,
        qty_received: Number(stockInForm.qty_received),
        purchase_date: stockInForm.purchase_date,
        mfg_date: stockInForm.mfg_date || null,
        expiry_date: stockInForm.expiry_date || null,
        purchase_price: stockInForm.purchase_price,
      });
      setShowStockIn(false);
      setNotice(`Batch ${stockInForm.batch_number} stocked in successfully.`);
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Stock-in failed.');
    }
  };

  const handleAdjust = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!adjustBatch) return;
    setError(null);
    setNotice(null);
    try {
      await catalogService.adjustStock({
        stock_batch_id: adjustBatch.id,
        qty_delta: Number(adjustForm.qty_delta),
        tx_type: adjustForm.tx_type,
        notes: adjustForm.notes,
      });
      setAdjustBatch(null);
      setNotice(`Stock batch ${adjustBatch.batch_number} adjusted.`);
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Stock adjustment failed.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">FEFO Batch Inventory</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Batches are ordered by earliest expiry date first so perishable stock sells before newer arrivals.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <select
            value={branchFilter}
            onChange={(e) => setBranchFilter(e.target.value)}
            className="h-10 rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 text-sm"
          >
            <option value="">All Branches</option>
            {branches.map((b) => (
              <option key={b.id} value={b.id}>{b.name}</option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => {
              const firstProd = products[0];
              setStockInForm((prev) => ({
                ...prev,
                product_id: firstProd?.id || '',
                purchase_price: firstProd ? String(firstProd.purchase_price) : '0',
                branch_id: branchFilter || branches[0]?.id || '',
              }));
              setShowStockIn(true);
            }}
            className="inline-flex h-10 items-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
          >
            <Plus className="h-4 w-4" /> Direct Stock-In
          </button>
          <div className="inline-flex rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-1">
            <button
              type="button"
              onClick={() => setTab('batches')}
              className={`h-8 rounded-pill px-4 text-xs font-medium ${
                tab === 'batches' ? 'bg-periwinkle text-white' : 'opacity-75'
              }`}
            >
              Stock Batches ({batches.length})
            </button>
            <button
              type="button"
              onClick={() => setTab('ledger')}
              className={`h-8 rounded-pill px-4 text-xs font-medium ${
                tab === 'ledger' ? 'bg-periwinkle text-white' : 'opacity-75'
              }`}
            >
              Movement Ledger ({transactions.length})
            </button>
          </div>
        </div>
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

      {tab === 'batches' ? (
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase tracking-wider opacity-65">
              <tr>
                <th className="px-5 py-3.5">Product &amp; Branch</th>
                <th className="px-5 py-3.5">Batch #</th>
                <th className="px-5 py-3.5">Received / Rem</th>
                <th className="px-5 py-3.5">Expiry Date</th>
                <th className="px-5 py-3.5">Unit Cost</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5 text-right">Adjust</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
              {batches.map((b) => (
                <tr key={b.id}>
                  <td className="px-5 py-3.5">
                    <div className="font-medium">{prodMap[b.product_id]?.name || b.product_id.slice(0, 8)}</div>
                    <div className="text-xs opacity-60">{branchMap[b.branch_id]?.name || 'Branch'}</div>
                  </td>
                  <td className="px-5 py-3.5 font-mono text-xs">{b.batch_number}</td>
                  <td className="px-5 py-3.5">
                    {b.qty_received} / <span className="font-medium">{b.qty_remaining}</span>
                  </td>
                  <td className="px-5 py-3.5">{b.expiry_date || 'No expiry'}</td>
                  <td className="px-5 py-3.5">₹{b.purchase_price}</td>
                  <td className="px-5 py-3.5">
                    <span
                      className={`inline-flex rounded-pill px-2.5 py-0.5 text-xs capitalize ${
                        b.status === 'expired'
                          ? 'bg-rose-500/15 text-rose-400'
                          : b.status === 'depleted'
                          ? 'bg-slate-500/15 text-slate-400'
                          : 'bg-periwinkle/15 text-periwinkle'
                      }`}
                    >
                      {b.status}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 text-right">
                    <button
                      type="button"
                      onClick={() => {
                        setAdjustBatch(b);
                        setAdjustForm({ qty_delta: '-1', tx_type: 'adjustment', notes: '' });
                      }}
                      className="inline-flex h-8 items-center gap-1 rounded-pill border border-black/10 dark:border-white/10 px-3 text-xs hover:bg-black/5 dark:hover:bg-white/10"
                    >
                      <SlidersHorizontal className="h-3.5 w-3.5" /> Adjust
                    </button>
                  </td>
                </tr>
              ))}
              {batches.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-5 py-10 text-center opacity-60">
                    No stock batches recorded yet. Receive a purchase order or run Direct Stock-In.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase tracking-wider opacity-65">
              <tr>
                <th className="px-5 py-3.5">Product</th>
                <th className="px-5 py-3.5">Type</th>
                <th className="px-5 py-3.5">Delta</th>
                <th className="px-5 py-3.5">Balance After</th>
                <th className="px-5 py-3.5">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
              {transactions.map((t) => (
                <tr key={t.id}>
                  <td className="px-5 py-3.5 font-medium">{prodMap[t.product_id]?.name || t.product_id.slice(0, 8)}</td>
                  <td className="px-5 py-3.5 capitalize">{t.tx_type.replace('_', ' ')}</td>
                  <td className={`px-5 py-3.5 font-medium ${t.qty_delta >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {t.qty_delta >= 0 ? `+${t.qty_delta}` : t.qty_delta}
                  </td>
                  <td className="px-5 py-3.5">{t.balance_after}</td>
                  <td className="px-5 py-3.5 opacity-75">{t.notes || '—'}</td>
                </tr>
              ))}
              {transactions.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-10 text-center opacity-60">
                    No inventory transactions logged yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Stock-In Modal */}
      {showStockIn && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">Direct Stock-In Batch</h3>
            <form onSubmit={handleStockIn} className="mt-4 space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <select
                  required
                  value={stockInForm.product_id}
                  onChange={(e) => {
                    const p = prodMap[e.target.value];
                    setStockInForm({
                      ...stockInForm,
                      product_id: e.target.value,
                      purchase_price: p ? String(p.purchase_price) : stockInForm.purchase_price,
                    });
                  }}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                >
                  <option value="">Select Product</option>
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                  ))}
                </select>
                <select
                  value={stockInForm.branch_id}
                  onChange={(e) => setStockInForm({ ...stockInForm, branch_id: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                >
                  {branches.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </select>
                <input
                  required
                  placeholder="Batch Number (e.g. B-2026-12)"
                  value={stockInForm.batch_number}
                  onChange={(e) => setStockInForm({ ...stockInForm, batch_number: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                />
                <input
                  required
                  type="number"
                  min={1}
                  placeholder="Quantity Received"
                  value={stockInForm.qty_received}
                  onChange={(e) => setStockInForm({ ...stockInForm, qty_received: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  placeholder="Purchase Price (₹)"
                  value={stockInForm.purchase_price}
                  onChange={(e) => setStockInForm({ ...stockInForm, purchase_price: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                />
                <select
                  value={stockInForm.supplier_id}
                  onChange={(e) => setStockInForm({ ...stockInForm, supplier_id: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                >
                  <option value="">Supplier (optional)</option>
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
                <div>
                  <label className="block text-[11px] opacity-65 mb-1">Purchase Date</label>
                  <input
                    required
                    type="date"
                    value={stockInForm.purchase_date}
                    onChange={(e) => setStockInForm({ ...stockInForm, purchase_date: e.target.value })}
                    className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-[11px] opacity-65 mb-1">Expiry Date (if perishable)</label>
                  <input
                    type="date"
                    value={stockInForm.expiry_date}
                    onChange={(e) => setStockInForm({ ...stockInForm, expiry_date: e.target.value })}
                    className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowStockIn(false)}
                  className="h-10 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-10 rounded-pill bg-periwinkle px-5 text-sm font-medium text-white"
                >
                  Create Batch
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Stock Adjustment Modal */}
      {adjustBatch && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">Adjust Batch · {adjustBatch.batch_number}</h3>
            <p className="text-xs opacity-65 mt-1">Current remaining: {adjustBatch.qty_remaining}</p>
            <form onSubmit={handleAdjust} className="mt-4 space-y-3">
              <select
                value={adjustForm.tx_type}
                onChange={(e) => setAdjustForm({ ...adjustForm, tx_type: e.target.value })}
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
              >
                <option value="adjustment">Audit / Count Adjustment</option>
                <option value="damaged">Damaged Stock</option>
                <option value="return_in">Restock / Return In</option>
                <option value="expired_writeoff">Expired Write-Off</option>
              </select>
              <input
                required
                type="number"
                placeholder="Quantity Delta (e.g. -2 or +5)"
                value={adjustForm.qty_delta}
                onChange={(e) => setAdjustForm({ ...adjustForm, qty_delta: e.target.value })}
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
              />
              <input
                required
                minLength={3}
                placeholder="Audit reason / notes..."
                value={adjustForm.notes}
                onChange={(e) => setAdjustForm({ ...adjustForm, notes: e.target.value })}
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
              />
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setAdjustBatch(null)}
                  className="h-10 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-10 rounded-pill bg-periwinkle px-5 text-sm font-medium text-white"
                >
                  Apply Adjustment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
