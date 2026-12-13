import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Search } from 'lucide-react';
import { operationsService, type PublicShopAvailability } from '../services/operationsService';

export const PublicAvailabilityPage: React.FC = () => {
  const { shopSlug } = useParams<{ shopSlug: string }>();
  const [query, setQuery] = useState('');
  const [data, setData] = useState<PublicShopAvailability | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = (q?: string) => {
    if (!shopSlug) return;
    setError(null);
    operationsService
      .searchPublicAvailability(shopSlug, q)
      .then(setData)
      .catch(() => setError('Store availability page not found or inactive.'));
  };

  useEffect(() => {
    load();
  }, [shopSlug]);

  return (
    <div className="min-h-screen bg-night text-mist-text px-6 py-10">
      <div className="max-w-5xl mx-auto space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <div className="text-xs uppercase tracking-[0.2em] text-periwinkle font-semibold">
              SmartRetail Live Shelf Lookup
            </div>
            <h1 className="text-2xl font-medium mt-1">
              {data?.shop_name || 'Store Product Availability'}
            </h1>
          </div>
          <Link to="/" className="text-xs text-mist-text/70 hover:text-mist-text">
            Powered by SmartRetail
          </Link>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            load(query);
          }}
          className="flex items-center rounded-pill bg-night-panel border border-white/10 px-4 max-w-xl"
        >
          <Search className="h-4 w-4 opacity-60" />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Check if a product is in stock right now..."
            className="w-full bg-transparent px-3 py-2.5 text-sm focus:outline-none"
          />
          <button
            type="submit"
            className="h-8 rounded-pill bg-periwinkle px-4 text-xs font-medium text-white"
          >
            Search
          </button>
        </form>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-200">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {data?.items.map((item) => (
            <article
              key={item.product_id}
              className="rounded-card bg-night-panel border border-white/[0.06] p-5"
            >
              <div className="flex items-start justify-between gap-2">
                <h2 className="font-medium text-base">{item.name}</h2>
                <span
                  className={`shrink-0 rounded-pill px-2.5 py-0.5 text-xs font-medium capitalize ${
                    item.availability_status === 'available'
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : item.availability_status === 'low_stock'
                      ? 'bg-amber-500/15 text-amber-300'
                      : 'bg-rose-500/15 text-rose-300'
                  }`}
                >
                  {item.availability_status.replace('_', ' ')}
                </span>
              </div>
              <div className="mt-3 text-xl font-medium">₹{item.selling_price}</div>
              <div className="mt-2 text-xs opacity-70 flex justify-between">
                <span>
                  Available: {item.available_quantity} {item.unit}
                </span>
                <span>{item.aisle_location || 'Ask Staff'}</span>
              </div>
            </article>
          ))}
        </div>
      </div>
    </div>
  );
};
