import React, { useEffect, useState } from 'react';
import { Camera, Download, Edit2, History, Plus, Search, Trash2, Upload } from 'lucide-react';
import { BarcodeScannerModal } from '../components/BarcodeScannerModal';
import { catalogService } from '../services/catalogService';
import type { Brand, Category, Product, ProductPriceHistory, Supplier } from '../types/catalog';

interface ProductFormState {
  name: string;
  sku: string;
  barcode: string;
  category_id: string;
  brand_id: string;
  default_supplier_id: string;
  purchase_price: string;
  selling_price: string;
  tax_rate: string;
  unit: string;
  min_stock_threshold: string;
  max_stock_threshold: string;
  aisle_location: string;
  image_url: string;
  description: string;
  status: string;
  price_change_reason: string;
}

const EMPTY_FORM: ProductFormState = {
  name: '',
  sku: '',
  barcode: '',
  category_id: '',
  brand_id: '',
  default_supplier_id: '',
  purchase_price: '0',
  selling_price: '0',
  tax_rate: '0',
  unit: 'pcs',
  min_stock_threshold: '10',
  max_stock_threshold: '200',
  aisle_location: '',
  image_url: '',
  description: '',
  status: 'active',
  price_change_reason: '',
};

export const ProductsPage: React.FC = () => {
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [query, setQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [selectedBrand, setSelectedBrand] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [showModal, setShowModal] = useState(false);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [form, setForm] = useState<ProductFormState>(EMPTY_FORM);

  const [showCsvModal, setShowCsvModal] = useState(false);
  const [csvText, setCsvText] = useState('name,sku,barcode,purchase_price,selling_price,tax_rate,unit,min_stock_threshold\n');
  const [scannerOpen, setScannerOpen] = useState(false);

  const [priceHistoryProduct, setPriceHistoryProduct] = useState<Product | null>(null);
  const [priceHistory, setPriceHistory] = useState<ProductPriceHistory[]>([]);

  const [newCatName, setNewCatName] = useState('');
  const [newBrandName, setNewBrandName] = useState('');

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [prods, cats, brs, sups] = await Promise.all([
        catalogService.listProducts({
          q: query || undefined,
          category_id: selectedCategory || undefined,
          brand_id: selectedBrand || undefined,
        }),
        catalogService.listCategories(),
        catalogService.listBrands(),
        catalogService.listSuppliers().catch(() => [] as Supplier[]),
      ]);
      setProducts(prods);
      setCategories(cats);
      setBrands(brs);
      setSuppliers(sups);
    } catch {
      setError('Unable to load products. Check that the backend API is running.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [selectedCategory, selectedBrand]);

  const openCreateModal = () => {
    setEditingProduct(null);
    setForm(EMPTY_FORM);
    setShowModal(true);
  };

  const openEditModal = (p: Product) => {
    setEditingProduct(p);
    setForm({
      name: p.name,
      sku: p.sku,
      barcode: p.barcode || '',
      category_id: p.category_id || '',
      brand_id: p.brand_id || '',
      default_supplier_id: p.default_supplier_id || '',
      purchase_price: String(p.purchase_price),
      selling_price: String(p.selling_price),
      tax_rate: String(p.tax_rate),
      unit: p.unit,
      min_stock_threshold: String(p.min_stock_threshold),
      max_stock_threshold: String(p.max_stock_threshold),
      aisle_location: p.aisle_location || '',
      image_url: p.image_url || '',
      description: p.description || '',
      status: p.status,
      price_change_reason: '',
    });
    setShowModal(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const payload: Record<string, unknown> = {
        name: form.name,
        barcode: form.barcode || null,
        category_id: form.category_id || null,
        brand_id: form.brand_id || null,
        default_supplier_id: form.default_supplier_id || null,
        purchase_price: form.purchase_price,
        selling_price: form.selling_price,
        tax_rate: form.tax_rate || '0',
        unit: form.unit || 'pcs',
        min_stock_threshold: Number(form.min_stock_threshold),
        max_stock_threshold: Number(form.max_stock_threshold),
        aisle_location: form.aisle_location || null,
        image_url: form.image_url || null,
        description: form.description || null,
        status: form.status,
      };
      if (editingProduct) {
        if (form.price_change_reason) {
          payload.price_change_reason = form.price_change_reason;
        }
        await catalogService.updateProduct(editingProduct.id, payload);
        setNotice(`Updated "${form.name}".`);
      } else {
        await catalogService.createProduct({ ...payload, sku: form.sku });
        setNotice(`Added "${form.name}".`);
      }
      setShowModal(false);
      await loadData();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Failed to save product.');
    }
  };

  const handleDelete = async (product: Product) => {
    if (!window.confirm(`Delete "${product.name}" (${product.sku})?`)) return;
    setError(null);
    try {
      await catalogService.deleteProduct(product.id);
      setNotice(`Deleted "${product.name}".`);
      await loadData();
    } catch {
      setError('Failed to delete product.');
    }
  };

  const handleExport = async () => {
    const csvData = await catalogService.exportProductsCsv();
    const blob = new Blob([csvData], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'smartretail-products.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleExportXlsx = async () => {
    const blob = await catalogService.exportProductsXlsx();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'smartretail-products.xlsx';
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCsvImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await catalogService.importProductsCsv(csvText);
      setNotice(`CSV import finished: ${res.imported_count} imported, ${res.skipped_count} skipped.`);
      if (res.errors.length > 0) {
        setError(res.errors.slice(0, 3).join(' | '));
      }
      setShowCsvModal(false);
      await loadData();
    } catch {
      setError('CSV import failed.');
    }
  };

  const handleOpenHistory = async (p: Product) => {
    setPriceHistoryProduct(p);
    try {
      const hist = await catalogService.getPriceHistory(p.id);
      setPriceHistory(hist);
    } catch {
      setPriceHistory([]);
    }
  };

  const handleQuickCategory = async () => {
    if (!newCatName.trim()) return;
    try {
      const created = await catalogService.createCategory(newCatName.trim());
      setCategories((prev) => [...prev, created]);
      setNewCatName('');
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Could not create category.');
    }
  };

  const handleQuickBrand = async () => {
    if (!newBrandName.trim()) return;
    try {
      const created = await catalogService.createBrand(newBrandName.trim());
      setBrands((prev) => [...prev, created]);
      setNewBrandName('');
    } catch {
      setError('Could not create brand.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">Product Catalog</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Manage SKUs, barcodes, tax, suppliers, CSV import/export, and price history.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => setScannerOpen(true)}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <Camera className="h-4 w-4" /> Scan Barcode
          </button>
          <button
            type="button"
            onClick={() => setShowCsvModal(true)}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <Upload className="h-4 w-4" /> Import CSV
          </button>
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <Download className="h-4 w-4" /> Export CSV
          </button>
          <button
            type="button"
            onClick={handleExportXlsx}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <Download className="h-4 w-4" /> Export Excel
          </button>
          <button
            type="button"
            onClick={openCreateModal}
            className="inline-flex h-10 items-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
          >
            <Plus className="h-4 w-4" /> Add Product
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

      {/* Search, Filters & Quick Taxonomy */}
      <div className="flex flex-col lg:flex-row gap-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadData();
          }}
          className="flex-1 flex items-center rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4"
        >
          <Search className="h-4 w-4 opacity-60" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by product name, SKU, or barcode..."
            className="w-full bg-transparent px-3 py-2.5 text-sm focus:outline-none"
          />
          <button type="submit" className="text-xs font-medium text-periwinkle">
            Search
          </button>
        </form>
        <select
          value={selectedCategory}
          onChange={(e) => setSelectedCategory(e.target.value)}
          className="h-10 rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 text-sm"
        >
          <option value="">All Categories</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <select
          value={selectedBrand}
          onChange={(e) => setSelectedBrand(e.target.value)}
          className="h-10 rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 text-sm"
        >
          <option value="">All Brands</option>
          {brands.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div className="flex gap-2">
          <input
            placeholder="Quick add category..."
            value={newCatName}
            onChange={(e) => setNewCatName(e.target.value)}
            className="flex-1 rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 py-2 text-xs"
          />
          <button
            type="button"
            onClick={handleQuickCategory}
            className="rounded-pill border border-black/10 dark:border-white/10 px-4 text-xs font-medium"
          >
            + Category
          </button>
        </div>
        <div className="flex gap-2">
          <input
            placeholder="Quick add brand..."
            value={newBrandName}
            onChange={(e) => setNewBrandName(e.target.value)}
            className="flex-1 rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 py-2 text-xs"
          />
          <button
            type="button"
            onClick={handleQuickBrand}
            className="rounded-pill border border-black/10 dark:border-white/10 px-4 text-xs font-medium"
          >
            + Brand
          </button>
        </div>
      </div>

      <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase tracking-wider text-[#4B4B5E] dark:text-mist-text/60">
            <tr>
              <th className="px-5 py-3.5">Product</th>
              <th className="px-5 py-3.5">SKU / Barcode</th>
              <th className="px-5 py-3.5">Cost / Sell (Tax)</th>
              <th className="px-5 py-3.5">Available</th>
              <th className="px-5 py-3.5">Status</th>
              <th className="px-5 py-3.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {loading ? (
              <tr>
                <td colSpan={6} className="px-5 py-10 text-center opacity-60">
                  Loading products…
                </td>
              </tr>
            ) : products.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-5 py-10 text-center opacity-60">
                  No products yet. Add your first SKU to start tracking batches.
                </td>
              </tr>
            ) : (
              products.map((p) => (
                <tr key={p.id} className="hover:bg-black/[0.02] dark:hover:bg-white/[0.02]">
                  <td className="px-5 py-3.5 font-medium">
                    <div>{p.name}</div>
                    {p.aisle_location && <div className="text-xs opacity-60">{p.aisle_location}</div>}
                  </td>
                  <td className="px-5 py-3.5 font-mono text-xs">
                    <div>{p.sku}</div>
                    {p.barcode && <div className="opacity-60">{p.barcode}</div>}
                  </td>
                  <td className="px-5 py-3.5">
                    <div>
                      ₹{p.purchase_price} → <span className="font-medium">₹{p.selling_price}</span>
                    </div>
                    <div className="text-xs opacity-60">GST/Tax {p.tax_rate}%</div>
                  </td>
                  <td className="px-5 py-3.5">
                    <span
                      className={`inline-flex rounded-pill px-2.5 py-0.5 text-xs font-medium ${
                        p.available_stock === 0
                          ? 'bg-rose-500/15 text-rose-400'
                          : p.available_stock <= p.min_stock_threshold
                          ? 'bg-amber-500/15 text-amber-400'
                          : 'bg-emerald-500/15 text-emerald-400'
                      }`}
                    >
                      {p.available_stock} {p.unit}
                    </span>
                  </td>
                  <td className="px-5 py-3.5 capitalize text-xs">{p.status}</td>
                  <td className="px-5 py-3.5 text-right space-x-1 whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => handleOpenHistory(p)}
                      aria-label={`Price history for ${p.name}`}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-lg hover:bg-black/5 dark:hover:bg-white/10"
                    >
                      <History className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => openEditModal(p)}
                      aria-label={`Edit ${p.name}`}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-lg hover:bg-black/5 dark:hover:bg-white/10"
                    >
                      <Edit2 className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(p)}
                      aria-label={`Delete ${p.name}`}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-lg hover:bg-rose-500/15 text-rose-400"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Add / Edit Product Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="w-full max-w-2xl rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">{editingProduct ? 'Edit Product' : 'Add New Product'}</h3>
            <form onSubmit={handleSave} className="mt-4 space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input
                  required
                  placeholder="Product name"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <input
                  required
                  disabled={Boolean(editingProduct)}
                  placeholder="SKU (e.g. CHOC-5STAR)"
                  value={form.sku}
                  onChange={(e) => setForm({ ...form, sku: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm disabled:opacity-50"
                />
                <input
                  placeholder="Barcode (optional)"
                  value={form.barcode}
                  onChange={(e) => setForm({ ...form, barcode: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <input
                  placeholder="Aisle / Shelf location"
                  value={form.aisle_location}
                  onChange={(e) => setForm({ ...form, aisle_location: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <select
                  value={form.category_id}
                  onChange={(e) => setForm({ ...form, category_id: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                >
                  <option value="">Select Category</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
                <select
                  value={form.brand_id}
                  onChange={(e) => setForm({ ...form, brand_id: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                >
                  <option value="">Select Brand</option>
                  {brands.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </select>
                <select
                  value={form.default_supplier_id}
                  onChange={(e) => setForm({ ...form, default_supplier_id: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                >
                  <option value="">Default Supplier</option>
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
                <input
                  placeholder="Unit (pcs, kg, L, pack)"
                  value={form.unit}
                  onChange={(e) => setForm({ ...form, unit: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  placeholder="Purchase price (₹)"
                  value={form.purchase_price}
                  onChange={(e) => setForm({ ...form, purchase_price: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  placeholder="Selling price (₹)"
                  value={form.selling_price}
                  onChange={(e) => setForm({ ...form, selling_price: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <input
                  type="number"
                  step="0.01"
                  placeholder="Tax rate (%)"
                  value={form.tax_rate}
                  onChange={(e) => setForm({ ...form, tax_rate: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <select
                  value={form.status}
                  onChange={(e) => setForm({ ...form, status: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                >
                  <option value="active">Active</option>
                  <option value="inactive">Inactive</option>
                  <option value="discontinued">Discontinued</option>
                </select>
                <input
                  type="number"
                  placeholder="Min stock threshold"
                  value={form.min_stock_threshold}
                  onChange={(e) => setForm({ ...form, min_stock_threshold: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
                <input
                  type="number"
                  placeholder="Max stock threshold"
                  value={form.max_stock_threshold}
                  onChange={(e) => setForm({ ...form, max_stock_threshold: e.target.value })}
                  className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
              </div>
              {editingProduct && (
                <input
                  placeholder="Reason for price change (optional)"
                  value={form.price_change_reason}
                  onChange={(e) => setForm({ ...form, price_change_reason: e.target.value })}
                  className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
                />
              )}
              <textarea
                placeholder="Product description (optional)"
                rows={2}
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
              />
              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="h-10 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
                >
                  {editingProduct ? 'Save Changes' : 'Save Product'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CSV Import Modal */}
      {showCsvModal && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">Import Products via CSV</h3>
            <p className="mt-1 text-xs opacity-70">
              Upload a CSV file or paste rows matching header: name,sku,barcode,purchase_price,selling_price,tax_rate,unit,min_stock_threshold
            </p>
            <form onSubmit={handleCsvImport} className="mt-4 space-y-3">
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={async (e) => {
                  const file = e.target.files?.[0];
                  if (file) {
                    setCsvText(await file.text());
                  }
                }}
                className="text-xs"
              />
              <textarea
                rows={6}
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
                className="w-full rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 p-3 font-mono text-xs"
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowCsvModal(false)}
                  className="h-10 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="h-10 rounded-pill bg-periwinkle px-5 text-sm font-medium text-white"
                >
                  Import Rows
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Price History Modal */}
      {priceHistoryProduct && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-lg rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
            <h3 className="text-lg font-medium">Price History · {priceHistoryProduct.name}</h3>
            <div className="mt-4 max-h-72 overflow-y-auto divide-y divide-black/5 dark:divide-white/10 text-sm">
              {priceHistory.map((h) => (
                <div key={h.id} className="py-2.5 flex justify-between gap-4">
                  <div>
                    <div>
                      Sell: ₹{h.old_selling_price} → <span className="font-medium">₹{h.new_selling_price}</span>
                    </div>
                    <div className="text-xs opacity-65">
                      Cost: ₹{h.old_purchase_price} → ₹{h.new_purchase_price}
                      {h.reason ? ` · ${h.reason}` : ''}
                    </div>
                  </div>
                  <div className="text-xs opacity-60">{h.created_at.slice(0, 10)}</div>
                </div>
              ))}
              {priceHistory.length === 0 && (
                <p className="py-6 text-center text-xs opacity-60">No price changes recorded yet.</p>
              )}
            </div>
            <div className="mt-4 flex justify-end">
              <button
                type="button"
                onClick={() => setPriceHistoryProduct(null)}
                className="h-9 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      <BarcodeScannerModal
        open={scannerOpen}
        onClose={() => setScannerOpen(false)}
        onDetected={(code) => {
          setQuery(code);
          catalogService
            .listProducts({ q: code })
            .then(setProducts)
            .catch(() => {});
        }}
      />
    </div>
  );
};
