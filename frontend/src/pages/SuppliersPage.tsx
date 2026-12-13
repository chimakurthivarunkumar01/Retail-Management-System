import React, { useEffect, useState } from 'react';
import { Edit2, PackageCheck, Plus } from 'lucide-react';
import { catalogService } from '../services/catalogService';
import { intelligenceService, type BranchItem } from '../services/intelligenceService';
import type { Product, PurchaseOrder, Supplier, SupplierComparison } from '../types/catalog';

export const SuppliersPage: React.FC = () => {
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [comparison, setComparison] = useState<SupplierComparison[]>([]);
  const [orders, setOrders] = useState<PurchaseOrder[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [branches, setBranches] = useState<BranchItem[]>([]);

  const [name, setName] = useState('');
  const [company, setCompany] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [leadTime, setLeadTime] = useState('3');
  const [editingSupplier, setEditingSupplier] = useState<Supplier | null>(null);

  const [showPoModal, setShowPoModal] = useState(false);
  const [poForm, setPoForm] = useState({
    supplier_id: '',
    branch_id: '',
    po_number: `PO-${new Date().toISOString().slice(0, 10).replace(/-/g, '')}-01`,
    order_date: new Date().toISOString().slice(0, 10),
    expected_date: '',
    product_id: '',
    qty_ordered: '20',
    unit_cost: '0',
  });

  const [receivingPo, setReceivingPo] = useState<PurchaseOrder | null>(null);
  const [receiveLines, setReceiveLines] = useState<
    Record<string, { qty_received: string; batch_number: string; expiry_date: string }>
  >({});
  const [receiveDate, setReceiveDate] = useState(new Date().toISOString().slice(0, 10));
  const [receiveInvoice, setReceiveInvoice] = useState('');

  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      const [sups, cmp, pos, prods, brs] = await Promise.all([
        catalogService.listSuppliers(),
        catalogService.compareSuppliers(),
        catalogService.listPurchaseOrders(),
        catalogService.listProducts(),
        intelligenceService.listBranches(),
      ]);
      setSuppliers(sups);
      setComparison(cmp);
      setOrders(pos);
      setProducts(prods);
      setBranches(brs);
    } catch {
      setError('Unable to load suppliers and purchase orders.');
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleSaveSupplier = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      if (editingSupplier) {
        await catalogService.updateSupplier(editingSupplier.id, {
          name,
          company_name: company || null,
          phone: phone || null,
          email: email || null,
          lead_time_days: Number(leadTime),
        });
        setNotice(`Updated supplier "${name}".`);
        setEditingSupplier(null);
      } else {
        await catalogService.createSupplier({
          name,
          company_name: company || null,
          phone: phone || null,
          email: email || null,
          lead_time_days: Number(leadTime),
        });
        setNotice(`Added supplier "${name}".`);
      }
      setName('');
      setCompany('');
      setPhone('');
      setEmail('');
      setLeadTime('3');
      await loadAll();
    } catch {
      setError('Failed to save supplier.');
    }
  };

  const handleCreatePo = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await catalogService.createPurchaseOrder({
        supplier_id: poForm.supplier_id,
        branch_id: poForm.branch_id || undefined,
        po_number: poForm.po_number,
        order_date: poForm.order_date,
        expected_date: poForm.expected_date || null,
        items: [
          {
            product_id: poForm.product_id,
            qty_ordered: Number(poForm.qty_ordered),
            unit_cost: poForm.unit_cost,
          },
        ],
      });
      setShowPoModal(false);
      setNotice(`Created Purchase Order ${poForm.po_number}.`);
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Failed to create purchase order.');
    }
  };

  const openReceiveModal = (po: PurchaseOrder) => {
    setReceivingPo(po);
    const lines: Record<string, { qty_received: string; batch_number: string; expiry_date: string }> = {};
    po.items.forEach((item, idx) => {
      const rem = Math.max(0, item.qty_ordered - item.qty_received);
      if (rem > 0) {
        lines[item.id] = {
          qty_received: String(rem),
          batch_number: `${po.po_number}-L${idx + 1}`,
          expiry_date: '',
        };
      }
    });
    setReceiveLines(lines);
  };

  const handleReceivePo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!receivingPo) return;
    setError(null);
    try {
      const items = Object.entries(receiveLines)
        .filter(([, val]) => Number(val.qty_received) > 0)
        .map(([purchase_item_id, val]) => ({
          purchase_item_id,
          qty_received: Number(val.qty_received),
          batch_number: val.batch_number,
          expiry_date: val.expiry_date || null,
        }));
      await catalogService.receivePurchaseOrder(receivingPo.id, {
        received_date: receiveDate,
        invoice_number: receiveInvoice || null,
        items,
      });
      setReceivingPo(null);
      setNotice(`Received batches for ${receivingPo.po_number}.`);
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Failed to receive purchase order.');
    }
  };

  const prodMap = Object.fromEntries(products.map((p) => [p.id, p]));
  const supMap = Object.fromEntries(suppliers.map((s) => [s.id, s]));

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">Suppliers &amp; Purchase Orders</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Track supplier lead times and receive partial or full deliveries directly into FEFO stock batches.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            const firstProd = products[0];
            setPoForm((prev) => ({
              ...prev,
              supplier_id: suppliers[0]?.id || '',
              branch_id: branches[0]?.id || '',
              product_id: firstProd?.id || '',
              unit_cost: firstProd ? String(firstProd.purchase_price) : '0',
            }));
            setShowPoModal(true);
          }}
          className="inline-flex h-10 items-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
        >
          <Plus className="h-4 w-4" /> Create Purchase Order
        </button>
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
        onSubmit={handleSaveSupplier}
        className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3"
      >
        <input
          required
          placeholder="Supplier contact name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
        />
        <input
          placeholder="Company name"
          value={company}
          onChange={(e) => setCompany(e.target.value)}
          className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
        />
        <input
          placeholder="Phone"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
        />
        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
        />
        <input
          type="number"
          min={0}
          value={leadTime}
          onChange={(e) => setLeadTime(e.target.value)}
          className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
          aria-label="Lead time in days"
        />
        <button
          type="submit"
          className="inline-flex h-10 items-center justify-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-4 text-sm font-medium text-white"
        >
          <Plus className="h-4 w-4" /> {editingSupplier ? 'Update' : 'Add Supplier'}
        </button>
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium">Suppliers ({suppliers.length})</h3>
          <ul className="mt-4 divide-y divide-black/5 dark:divide-white/[0.06] text-sm">
            {suppliers.map((s) => (
              <li key={s.id} className="py-3 flex items-center justify-between gap-3">
                <div>
                  <div className="font-medium">{s.name}</div>
                  <div className="text-xs opacity-65">
                    {[s.company_name, s.phone, s.email].filter(Boolean).join(' · ') || 'No extra contact info'}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs rounded-pill bg-periwinkle/15 text-periwinkle px-2.5 py-1">
                    {s.lead_time_days}d lead
                  </span>
                  <button
                    type="button"
                    onClick={() => {
                      setEditingSupplier(s);
                      setName(s.name);
                      setCompany(s.company_name || '');
                      setPhone(s.phone || '');
                      setEmail(s.email || '');
                      setLeadTime(String(s.lead_time_days));
                    }}
                    className="p-1.5 rounded-lg hover:bg-black/5 dark:hover:bg-white/10"
                    aria-label={`Edit ${s.name}`}
                  >
                    <Edit2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </li>
            ))}
            {suppliers.length === 0 && <li className="py-6 text-center opacity-60">No suppliers added yet.</li>}
          </ul>
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium">Purchase Orders ({orders.length})</h3>
          <ul className="mt-4 divide-y divide-black/5 dark:divide-white/[0.06] text-sm">
            {orders.map((po) => (
              <li key={po.id} className="py-3 flex items-center justify-between gap-3">
                <div>
                  <div className="font-medium font-mono">{po.po_number}</div>
                  <div className="text-xs opacity-65">
                    {supMap[po.supplier_id]?.name || 'Supplier'} · {po.order_date} · ₹{po.total_amount}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-xs rounded-pill bg-black/5 dark:bg-white/10 px-2.5 py-1 capitalize">
                    {po.status.replace('_', ' ')}
                  </span>
                  {po.status !== 'received' && po.status !== 'cancelled' && (
                    <button
                      type="button"
                      onClick={() => openReceiveModal(po)}
                      className="inline-flex h-8 items-center gap-1 rounded-pill bg-periwinkle/15 text-periwinkle px-3 text-xs font-medium"
                    >
                      <PackageCheck className="h-3.5 w-3.5" /> Receive
                    </button>
                  )}
                </div>
              </li>
            ))}
            {orders.length === 0 && <li className="py-6 text-center opacity-60">No purchase orders created yet.</li>}
          </ul>
        </section>
      </div>

      {/* Supplier Comparison */}
      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <div className="px-5 py-4 border-b border-black/10 dark:border-white/[0.06]">
          <h3 className="text-base font-medium">Supplier Comparison</h3>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
            <tr>
              <th className="px-5 py-3">Supplier</th>
              <th className="px-5 py-3">Lead Time</th>
              <th className="px-5 py-3">Supplied SKUs</th>
              <th className="px-5 py-3">Orders</th>
              <th className="px-5 py-3">Total Spend</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {comparison.map((c) => (
              <tr key={c.supplier_id}>
                <td className="px-5 py-3 font-medium">{c.name}</td>
                <td className="px-5 py-3">{c.lead_time_days} days</td>
                <td className="px-5 py-3">{c.supplied_products_count}</td>
                <td className="px-5 py-3">{c.total_orders}</td>
                <td className="px-5 py-3 font-medium">₹{c.total_spend}</td>
              </tr>
            ))}
            {comparison.length === 0 && (
              <tr>
                <td colSpan={5} className="px-5 py-6 text-center opacity-60">No supplier data yet.</td>
              </tr>
            )}
          </tbody>
        </table>
      </section>

      {/* Create PO Modal */}
      {showPoModal && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">Create Purchase Order</h3>
            <form onSubmit={handleCreatePo} className="mt-4 space-y-3 text-sm">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <select
                  required
                  value={poForm.supplier_id}
                  onChange={(e) => setPoForm({ ...poForm, supplier_id: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                >
                  <option value="">Select Supplier</option>
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
                <select
                  value={poForm.branch_id}
                  onChange={(e) => setPoForm({ ...poForm, branch_id: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                >
                  {branches.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </select>
                <input
                  required
                  placeholder="PO Number"
                  value={poForm.po_number}
                  onChange={(e) => setPoForm({ ...poForm, po_number: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                />
                <input
                  required
                  type="date"
                  value={poForm.order_date}
                  onChange={(e) => setPoForm({ ...poForm, order_date: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                />
                <select
                  required
                  value={poForm.product_id}
                  onChange={(e) => {
                    const p = prodMap[e.target.value];
                    setPoForm({
                      ...poForm,
                      product_id: e.target.value,
                      unit_cost: p ? String(p.purchase_price) : poForm.unit_cost,
                    });
                  }}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                >
                  <option value="">Select Product</option>
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
                <div className="flex gap-2">
                  <input
                    required
                    type="number"
                    min={1}
                    placeholder="Qty"
                    value={poForm.qty_ordered}
                    onChange={(e) => setPoForm({ ...poForm, qty_ordered: e.target.value })}
                    className="w-24 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                  />
                  <input
                    required
                    type="number"
                    step="0.01"
                    placeholder="Unit Cost"
                    value={poForm.unit_cost}
                    onChange={(e) => setPoForm({ ...poForm, unit_cost: e.target.value })}
                    className="flex-1 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowPoModal(false)}
                  className="h-9 rounded-pill border border-black/10 dark:border-white/10 px-4"
                >
                  Cancel
                </button>
                <button type="submit" className="h-9 rounded-pill bg-periwinkle px-5 text-white font-medium">
                  Create PO
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Receive PO Modal */}
      {receivingPo && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-xl rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">Receive Delivery · {receivingPo.po_number}</h3>
            <form onSubmit={handleReceivePo} className="mt-4 space-y-3 text-sm">
              <div className="grid grid-cols-2 gap-3">
                <input
                  required
                  type="date"
                  value={receiveDate}
                  onChange={(e) => setReceiveDate(e.target.value)}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                />
                <input
                  placeholder="Supplier Invoice # (optional)"
                  value={receiveInvoice}
                  onChange={(e) => setReceiveInvoice(e.target.value)}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
                />
              </div>
              <div className="space-y-2.5 max-h-64 overflow-y-auto">
                {receivingPo.items.map((item) => {
                  const line = receiveLines[item.id];
                  if (!line) return null;
                  return (
                    <div key={item.id} className="p-3 rounded-xl bg-black/5 dark:bg-night-elevated space-y-2">
                      <div className="font-medium">
                        {prodMap[item.product_id]?.name || item.product_id} (Ordered {item.qty_ordered}, Recv {item.qty_received})
                      </div>
                      <div className="grid grid-cols-3 gap-2">
                        <input
                          type="number"
                          min={0}
                          max={item.qty_ordered - item.qty_received}
                          value={line.qty_received}
                          onChange={(e) =>
                            setReceiveLines({
                              ...receiveLines,
                              [item.id]: { ...line, qty_received: e.target.value },
                            })
                          }
                          placeholder="Qty"
                          className="rounded-lg bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 px-2.5 py-1.5 text-xs"
                        />
                        <input
                          required
                          value={line.batch_number}
                          onChange={(e) =>
                            setReceiveLines({
                              ...receiveLines,
                              [item.id]: { ...line, batch_number: e.target.value },
                            })
                          }
                          placeholder="Batch #"
                          className="rounded-lg bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 px-2.5 py-1.5 text-xs"
                        />
                        <input
                          type="date"
                          value={line.expiry_date}
                          onChange={(e) =>
                            setReceiveLines({
                              ...receiveLines,
                              [item.id]: { ...line, expiry_date: e.target.value },
                            })
                          }
                          className="rounded-lg bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 px-2.5 py-1.5 text-xs"
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setReceivingPo(null)}
                  className="h-9 rounded-pill border border-black/10 dark:border-white/10 px-4"
                >
                  Cancel
                </button>
                <button type="submit" className="h-9 rounded-pill bg-periwinkle px-5 text-white font-medium">
                  Receive into Batches
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
