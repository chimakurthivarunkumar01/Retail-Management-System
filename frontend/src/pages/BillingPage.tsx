import React, { useEffect, useState } from 'react';
import { Camera, FileDown, Minus, Plus, Printer, Receipt, RotateCcw, Search, Trash2, UserPlus } from 'lucide-react';
import { BarcodeScannerModal } from '../components/BarcodeScannerModal';
import { catalogService } from '../services/catalogService';
import { intelligenceService, type BranchItem } from '../services/intelligenceService';
import { operationsService, type Customer, type Sale } from '../services/operationsService';
import type { Product } from '../types/catalog';

interface CartRow {
  product: Product;
  quantity: number;
  discount: string;
}

export const BillingPage: React.FC = () => {
  const [products, setProducts] = useState<Product[]>([]);
  const [sales, setSales] = useState<Sale[]>([]);
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [branchId, setBranchId] = useState('');
  const [customerId, setCustomerId] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [cart, setCart] = useState<CartRow[]>([]);
  const [paymentMethod, setPaymentMethod] = useState<'cash' | 'upi' | 'card' | 'wallet'>('upi');
  const [paymentRef, setPaymentRef] = useState('');
  const [cashTendered, setCashTendered] = useState('');
  const [lastSale, setLastSale] = useState<Sale | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [scannerOpen, setScannerOpen] = useState(false);

  const [showAddCustomer, setShowAddCustomer] = useState(false);
  const [custForm, setCustForm] = useState({ full_name: '', phone: '' });

  const [selectedSale, setSelectedSale] = useState<Sale | null>(null);
  const [returnItemId, setReturnItemId] = useState('');
  const [returnQty, setReturnQty] = useState('1');
  const [returnReason, setReturnReason] = useState('Customer returned item');
  const [restockBatch, setRestockBatch] = useState(true);

  const loadData = async () => {
    try {
      const [prods, history, brs, custs] = await Promise.all([
        catalogService.listProducts({ branch_id: branchId || undefined }),
        operationsService.listSales(branchId || undefined),
        intelligenceService.listBranches(),
        operationsService.listCustomers().catch(() => [] as Customer[]),
      ]);
      setProducts(prods);
      setSales(history);
      setBranches(brs);
      setCustomers(custs);
    } catch {
      setError('Failed to load POS catalog.');
    }
  };

  useEffect(() => {
    loadData();
  }, [branchId]);

  const addToCart = (product: Product) => {
    setCart((prev) => {
      const existing = prev.find((r) => r.product.id === product.id);
      if (existing) {
        if (existing.quantity >= product.available_stock) return prev;
        return prev.map((r) =>
          r.product.id === product.id ? { ...r, quantity: r.quantity + 1 } : r
        );
      }
      return [...prev, { product, quantity: 1, discount: '0' }];
    });
  };

  const updateCartQty = (productId: string, nextQty: number) => {
    if (nextQty <= 0) {
      setCart((prev) => prev.filter((r) => r.product.id !== productId));
      return;
    }
    setCart((prev) =>
      prev.map((r) =>
        r.product.id === productId
          ? { ...r, quantity: Math.min(nextQty, r.product.available_stock) }
          : r
      )
    );
  };

  const subtotal = cart.reduce(
    (sum, row) => sum + Number(row.product.selling_price) * row.quantity,
    0
  );
  const discountTotal = cart.reduce((sum, row) => sum + Math.max(0, Number(row.discount || 0)), 0);
  const taxTotal = cart.reduce((sum, row) => {
    const gross = Number(row.product.selling_price) * row.quantity;
    const taxable = Math.max(0, gross - Math.max(0, Number(row.discount || 0)));
    return sum + taxable * (Number(row.product.tax_rate) / 100);
  }, 0);
  const grandTotal = Math.max(0, subtotal - discountTotal + taxTotal);
  const changeDue =
    paymentMethod === 'cash' && cashTendered ? Math.max(0, Number(cashTendered) - grandTotal) : 0;

  const handleCheckout = async () => {
    if (cart.length === 0) return;
    setError(null);
    setNotice(null);
    try {
      const sale = await operationsService.checkout({
        branch_id: branchId || undefined,
        customer_id: customerId || undefined,
        items: cart.map((r) => ({
          product_id: r.product.id,
          quantity: r.quantity,
          discount_amount: Number(r.discount || 0).toFixed(2),
        })),
        payments: [
          {
            method: paymentMethod,
            amount: grandTotal.toFixed(2),
            reference_code: paymentRef || undefined,
          },
        ],
      });
      setLastSale(sale);
      setCart([]);
      setPaymentRef('');
      setCashTendered('');
      await loadData();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Checkout failed.');
    }
  };

  const handleBarcodeDetected = async (code: string) => {
    setError(null);
    try {
      const p = await catalogService.lookupByBarcode(code);
      if (p.available_stock <= 0) {
        setError(`${p.name} is out of stock.`);
        return;
      }
      addToCart(p);
      setNotice(`Scanned & added ${p.name} to cart.`);
    } catch {
      setError(`No product found with barcode "${code}".`);
    }
  };

  const handleDownloadPdf = async (sale: Sale) => {
    const blob = await operationsService.downloadInvoicePdf(sale.id);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${sale.invoice_number}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleAddCustomer = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await operationsService.createCustomer(custForm);
      setCustomers((prev) => [created, ...prev]);
      setCustomerId(created.id);
      setCustForm({ full_name: '', phone: '' });
      setShowAddCustomer(false);
    } catch {
      setError('Failed to add customer.');
    }
  };

  const handleProcessReturn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedSale || !returnItemId) return;
    setError(null);
    try {
      const res = await operationsService.processReturn(selectedSale.id, {
        sale_item_id: returnItemId,
        quantity: Number(returnQty),
        restock_batch: restockBatch,
        reason: returnReason,
      });
      setNotice(`Processed return of ${res.quantity} unit(s) — Refund ₹${res.refund_amount}.`);
      setSelectedSale(null);
      await loadData();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Return failed.');
    }
  };

  const filteredProducts = products.filter((p) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    return (
      p.name.toLowerCase().includes(q) ||
      p.sku.toLowerCase().includes(q) ||
      (p.barcode && p.barcode.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">POS Billing (FEFO Enforced)</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Automatically deducts from the earliest valid non-expired batch and blocks expired stock.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={branchId}
            onChange={(e) => setBranchId(e.target.value)}
            className="h-10 rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 text-sm"
          >
            <option value="">Default Branch</option>
            {branches.map((b) => (
              <option key={b.id} value={b.id}>{b.name}</option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => setScannerOpen(true)}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <Camera className="h-4 w-4" /> Scan Barcode
          </button>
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

      {lastSale && (
        <div className="rounded-card bg-emerald-500/10 border border-emerald-500/30 p-4 text-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="font-medium text-emerald-300">
                Invoice {lastSale.invoice_number} completed — Total ₹{lastSale.grand_total}
              </div>
              <div className="mt-1 text-xs opacity-90">
                FEFO allocations:{' '}
                {lastSale.items.map((i) => `${i.product_name} (${i.quantity} × ${i.batch_number})`).join(', ')}
              </div>
              {lastSale.low_stock_alerts.length > 0 && (
                <div className="mt-1 text-xs text-amber-300">
                  {lastSale.low_stock_alerts.join(' · ')}
                </div>
              )}
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => window.print()}
                className="inline-flex h-8 items-center gap-1.5 rounded-pill border border-emerald-400/40 px-3 text-xs font-medium"
              >
                <Printer className="h-3.5 w-3.5" /> Print
              </button>
              <button
                type="button"
                onClick={() => handleDownloadPdf(lastSale)}
                className="inline-flex h-8 items-center gap-1.5 rounded-pill bg-emerald-600 text-white px-3 text-xs font-medium"
              >
                <FileDown className="h-3.5 w-3.5" /> PDF Invoice
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="lg:col-span-2 rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 space-y-4">
          <div className="flex items-center rounded-pill bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-4">
            <Search className="h-4 w-4 opacity-60" />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search products by name, SKU, or barcode..."
              className="w-full bg-transparent px-3 py-2 text-sm focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-[420px] overflow-y-auto">
            {filteredProducts.map((p) => (
              <button
                key={p.id}
                type="button"
                disabled={p.available_stock <= 0 || p.status !== 'active'}
                onClick={() => addToCart(p)}
                className="text-left rounded-xl border border-black/10 dark:border-white/[0.08] p-3.5 hover:border-periwinkle disabled:opacity-45 transition-colors flex items-center justify-between"
              >
                <div>
                  <div className="font-medium text-sm">{p.name}</div>
                  <div className="text-xs opacity-65">
                    ₹{p.selling_price} (+{p.tax_rate}% tax) · {p.available_stock} {p.unit} left
                  </div>
                </div>
                <Plus className="h-4 w-4 text-periwinkle shrink-0" />
              </button>
            ))}
          </div>
        </section>

        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <h3 className="text-base font-medium flex items-center gap-2">
                <Receipt className="h-4 w-4 text-periwinkle" /> Active Cart
              </h3>
              <button
                type="button"
                onClick={() => setShowAddCustomer((prev) => !prev)}
                className="inline-flex items-center gap-1 text-xs text-periwinkle hover:underline"
              >
                <UserPlus className="h-3.5 w-3.5" /> Customer
              </button>
            </div>

            {showAddCustomer && (
              <form onSubmit={handleAddCustomer} className="mt-3 p-3 rounded-xl bg-black/5 dark:bg-night-elevated space-y-2">
                <input
                  required
                  placeholder="Customer name"
                  value={custForm.full_name}
                  onChange={(e) => setCustForm({ ...custForm, full_name: e.target.value })}
                  className="w-full rounded-lg bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 px-3 py-1.5 text-xs"
                />
                <div className="flex gap-2">
                  <input
                    placeholder="Phone"
                    value={custForm.phone}
                    onChange={(e) => setCustForm({ ...custForm, phone: e.target.value })}
                    className="flex-1 rounded-lg bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 px-3 py-1.5 text-xs"
                  />
                  <button type="submit" className="rounded-pill bg-periwinkle px-3 text-xs text-white">
                    Save
                  </button>
                </div>
              </form>
            )}

            <select
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              className="mt-3 w-full h-9 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 text-xs"
            >
              <option value="">Walk-in Customer</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.full_name} {c.phone ? `(${c.phone})` : ''}
                </option>
              ))}
            </select>

            <ul className="mt-4 divide-y divide-black/5 dark:divide-white/[0.06] text-sm">
              {cart.map((row) => (
                <li key={row.product.id} className="py-2.5 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <div className="font-medium truncate">{row.product.name}</div>
                    <button
                      type="button"
                      onClick={() => updateCartQty(row.product.id, 0)}
                      className="text-rose-400 hover:text-rose-300"
                      aria-label={`Remove ${row.product.name}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => updateCartQty(row.product.id, row.quantity - 1)}
                        className="h-6 w-6 rounded-md border border-black/10 dark:border-white/10 inline-flex items-center justify-center"
                        aria-label="Decrease quantity"
                      >
                        <Minus className="h-3 w-3" />
                      </button>
                      <span className="w-6 text-center font-medium">{row.quantity}</span>
                      <button
                        type="button"
                        onClick={() => updateCartQty(row.product.id, row.quantity + 1)}
                        className="h-6 w-6 rounded-md border border-black/10 dark:border-white/10 inline-flex items-center justify-center"
                        aria-label="Increase quantity"
                      >
                        <Plus className="h-3 w-3" />
                      </button>
                      <span className="opacity-65 ml-1">× ₹{row.product.selling_price}</span>
                    </div>
                    <input
                      type="number"
                      min={0}
                      step="0.5"
                      value={row.discount}
                      onChange={(e) =>
                        setCart((prev) =>
                          prev.map((r) =>
                            r.product.id === row.product.id ? { ...r, discount: e.target.value } : r
                          )
                        )
                      }
                      aria-label="Line discount"
                      placeholder="Disc ₹"
                      className="w-16 rounded-md bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-2 py-0.5 text-right text-xs"
                    />
                  </div>
                </li>
              ))}
              {cart.length === 0 && <li className="py-6 text-center opacity-60">Cart is empty.</li>}
            </ul>
          </div>

          <div className="pt-4 mt-4 border-t border-black/10 dark:border-white/[0.06] space-y-2.5 text-sm">
            <div className="flex justify-between text-xs opacity-75">
              <span>Subtotal</span>
              <span>₹{subtotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-xs opacity-75">
              <span>Discount / Tax</span>
              <span>-₹{discountTotal.toFixed(2)} / +₹{taxTotal.toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-base font-medium">
              <span>Grand Total</span>
              <span>₹{grandTotal.toFixed(2)}</span>
            </div>
            <select
              value={paymentMethod}
              onChange={(e) => setPaymentMethod(e.target.value as 'cash' | 'upi' | 'card' | 'wallet')}
              className="w-full h-10 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 text-sm"
            >
              <option value="upi">UPI / Digital</option>
              <option value="cash">Cash</option>
              <option value="card">Card</option>
              <option value="wallet">Wallet</option>
            </select>
            {paymentMethod === 'cash' ? (
              <div className="flex items-center justify-between gap-2 text-xs">
                <input
                  type="number"
                  step="0.01"
                  placeholder="Cash tendered (₹)"
                  value={cashTendered}
                  onChange={(e) => setCashTendered(e.target.value)}
                  className="flex-1 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
                />
                <span>Change: ₹{changeDue.toFixed(2)}</span>
              </div>
            ) : (
              <input
                placeholder="Payment reference (optional)"
                value={paymentRef}
                onChange={(e) => setPaymentRef(e.target.value)}
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2 text-sm"
              />
            )}
            <button
              type="button"
              disabled={cart.length === 0}
              onClick={handleCheckout}
              className="w-full h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover disabled:opacity-50 text-sm font-medium text-white"
            >
              Complete FEFO Sale
            </button>
          </div>
        </section>
      </div>

      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
        <h3 className="text-base font-medium mb-3">Recent Invoices ({sales.length})</h3>
        <div className="divide-y divide-black/5 dark:divide-white/[0.05] text-sm">
          {sales.slice(0, 10).map((s) => (
            <div key={s.id} className="py-3 flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="font-mono text-xs font-medium">{s.invoice_number}</div>
                <div className="text-xs opacity-65">
                  {s.created_at.slice(0, 16).replace('T', ' ')} · {s.items.length} line(s)
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="font-medium mr-2">₹{s.grand_total}</span>
                <button
                  type="button"
                  onClick={() => handleDownloadPdf(s)}
                  className="inline-flex h-8 items-center gap-1 rounded-pill border border-black/10 dark:border-white/10 px-3 text-xs"
                >
                  <FileDown className="h-3.5 w-3.5" /> PDF
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedSale(s);
                    setReturnItemId(s.items[0]?.id || '');
                  }}
                  className="inline-flex h-8 items-center gap-1 rounded-pill border border-black/10 dark:border-white/10 px-3 text-xs"
                >
                  <RotateCcw className="h-3.5 w-3.5" /> Return
                </button>
              </div>
            </div>
          ))}
          {sales.length === 0 && <p className="py-4 text-center opacity-60">No invoices recorded yet.</p>}
        </div>
      </section>

      {selectedSale && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">Process Return · {selectedSale.invoice_number}</h3>
            <form onSubmit={handleProcessReturn} className="mt-4 space-y-3 text-sm">
              <select
                required
                value={returnItemId}
                onChange={(e) => setReturnItemId(e.target.value)}
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
              >
                {selectedSale.items.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.product_name} (Sold: {item.quantity}, Batch: {item.batch_number})
                  </option>
                ))}
              </select>
              <input
                required
                type="number"
                min={1}
                value={returnQty}
                onChange={(e) => setReturnQty(e.target.value)}
                placeholder="Return quantity"
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
              />
              <input
                required
                minLength={3}
                value={returnReason}
                onChange={(e) => setReturnReason(e.target.value)}
                placeholder="Return reason"
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3 py-2"
              />
              <label className="flex items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={restockBatch}
                  onChange={(e) => setRestockBatch(e.target.checked)}
                />
                Restock returned units back into original batch (if non-expired)
              </label>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setSelectedSale(null)}
                  className="h-9 rounded-pill border border-black/10 dark:border-white/10 px-4"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-9 rounded-pill bg-periwinkle px-4 text-white font-medium"
                >
                  Confirm Refund
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <BarcodeScannerModal
        open={scannerOpen}
        onClose={() => setScannerOpen(false)}
        onDetected={handleBarcodeDetected}
      />
    </div>
  );
};
