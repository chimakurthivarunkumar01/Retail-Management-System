import React, { useEffect, useState } from 'react';
import { ExternalLink, Search } from 'lucide-react';
import { Link } from 'react-router-dom';
import { getCurrentShopApi } from '../services/authService';
import {
  operationsService,
  type CustomerRequest,
  type ProductAvailability,
} from '../services/operationsService';

export const AvailabilityPage: React.FC = () => {
  const [query, setQuery] = useState('');
  const [items, setItems] = useState<ProductAvailability[]>([]);
  const [customerRequests, setCustomerRequests] = useState<CustomerRequest[]>([]);
  const [shopSlug, setShopSlug] = useState<string | null>(null);
  const [requestPending, setRequestPending] = useState<string | null>(null);
  const [requestMessage, setRequestMessage] = useState<{ productName: string; text: string; isError: boolean } | null>(null);
  const [requestsLoading, setRequestsLoading] = useState(true);
  const [requestsError, setRequestsError] = useState(false);

  const search = (q?: string) => {
    operationsService.searchAvailability(q).then(setItems).catch(() => {});
  };

  const loadCustomerRequests = async () => {
    setRequestsLoading(true);
    setRequestsError(false);
    try {
      setCustomerRequests(await operationsService.listCustomerRequests());
    } catch {
      setRequestsError(true);
    } finally {
      setRequestsLoading(false);
    }
  };

  const logRequest = async (productName: string) => {
    setRequestPending(productName);
    setRequestMessage(null);
    try {
      await operationsService.createCustomerRequest(productName);
      setRequestMessage({ productName, text: 'Customer request logged.', isError: false });
      await loadCustomerRequests();
    } catch {
      setRequestMessage({ productName, text: 'Could not log the request. Please try again.', isError: true });
    } finally {
      setRequestPending(null);
    }
  };

  useEffect(() => {
    search();
    void loadCustomerRequests();
    getCurrentShopApi()
      .then((s) => setShopSlug(s.slug))
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">Customer Product Availability</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Instant shelf-stock lookup—displays only live non-expired availability, price, and aisle location.
          </p>
        </div>
        {shopSlug && (
          <Link
            to={`/store/${shopSlug}`}
            target="_blank"
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium hover:bg-black/5 dark:hover:bg-white/10"
          >
            <ExternalLink className="h-4 w-4" /> Public Customer View
          </Link>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          search(query);
        }}
        className="flex items-center rounded-pill bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] px-4 max-w-xl"
      >
        <Search className="h-4 w-4 opacity-60" />
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder='Search e.g. "Five Star Chocolate"...'
          className="w-full bg-transparent px-3 py-2.5 text-sm focus:outline-none"
        />
        <button
          type="submit"
          className="h-8 rounded-pill bg-periwinkle px-4 text-xs font-medium text-white"
        >
          Check
        </button>
      </form>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {items.map((item) => (
          <article
            key={item.product_id}
            className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5"
          >
            <div className="flex items-start justify-between gap-3">
              <h3 className="font-medium text-base">{item.name}</h3>
              <span
                className={`shrink-0 rounded-pill px-2.5 py-0.5 text-xs font-medium capitalize ${
                  item.availability_status === 'available'
                    ? 'bg-emerald-500/15 text-emerald-400'
                    : item.availability_status === 'low_stock'
                    ? 'bg-amber-500/15 text-amber-400'
                    : 'bg-rose-500/15 text-rose-400'
                }`}
              >
                {item.availability_status.replace('_', ' ')}
              </span>
            </div>
            <div className="mt-3 text-xl font-medium">₹{item.selling_price}</div>
            <div className="mt-2 text-xs opacity-70 flex justify-between">
              <span>
                In stock: {item.available_quantity} {item.unit}
              </span>
              <span>{item.aisle_location || 'Main Shelf'}</span>
            </div>
            {item.alternatives.length > 0 && (
              <div className="mt-4 border-t border-black/10 dark:border-white/10 pt-3">
                <h4 className="text-xs font-semibold uppercase tracking-wide opacity-70">
                  In-stock alternatives
                </h4>
                <ul className="mt-2 space-y-2">
                  {item.alternatives.map((alternative) => (
                    <li key={alternative.product_id} className="flex items-center justify-between gap-3 text-sm">
                      <span className="truncate">{alternative.name}</span>
                      <span className="shrink-0 text-xs opacity-70">
                        {alternative.available_quantity} {alternative.unit} · ₹{alternative.selling_price}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {(item.availability_status === 'out_of_stock' ||
              item.availability_status === 'temporarily_unavailable') && (
              <button
                type="button"
                disabled={requestPending === item.name}
                onClick={() => logRequest(item.name)}
                className="mt-4 w-full rounded-pill border border-black/10 dark:border-white/10 px-3 py-2 text-sm font-medium hover:bg-black/5 dark:hover:bg-white/10 disabled:opacity-50"
              >
                {requestPending === item.name ? 'Logging…' : 'Log customer request'}
              </button>
            )}
            {requestMessage?.productName === item.name && (
              <p
                role={requestMessage.isError ? 'alert' : 'status'}
                className={`mt-2 text-xs ${requestMessage.isError ? 'text-rose-500' : 'text-emerald-600 dark:text-emerald-400'}`}
              >
                {requestMessage.text}
              </p>
            )}
          </article>
        ))}
      </div>

      <section className="space-y-3 border-t border-black/10 dark:border-white/10 pt-5">
        <div className="flex items-center justify-between gap-3">
          <h3 className="text-lg font-medium">Recent customer requests</h3>
          <button
            type="button"
            onClick={() => void loadCustomerRequests()}
            disabled={requestsLoading}
            className="rounded-pill border border-black/10 dark:border-white/10 px-3 py-1.5 text-xs font-medium hover:bg-black/5 dark:hover:bg-white/10 disabled:opacity-50"
          >
            Refresh
          </button>
        </div>
        {requestsLoading ? (
          <p className="text-sm opacity-60">Loading customer requests…</p>
        ) : requestsError ? (
          <p role="alert" className="text-sm text-rose-500">
            Could not load customer requests.
          </p>
        ) : customerRequests.length === 0 ? (
          <p className="text-sm opacity-60">No unavailable-product requests have been logged.</p>
        ) : (
          <ul className="divide-y divide-black/10 dark:divide-white/10">
            {customerRequests.slice(0, 10).map((request) => (
              <li key={request.id} className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between">
                <span className="text-sm font-medium">{request.product_name}</span>
                <time className="text-xs opacity-60" dateTime={request.requested_at}>
                  {new Date(request.requested_at).toLocaleString()}
                </time>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
};
