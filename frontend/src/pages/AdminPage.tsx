import React, { useEffect, useState } from 'react';
import {
  getAdminOverviewApi,
  listAdminAuditLogsApi,
  listAdminShopsApi,
  listAdminUsersApi,
  toggleAdminShopStatusApi,
  toggleAdminUserStatusApi,
} from '../services/authService';
import type { AdminShopItem, AdminUserItem, AuditLogItem } from '../types/auth';

export const AdminPage: React.FC = () => {
  const [metrics, setMetrics] = useState<{
    total_registered_shops: number;
    active_shops: number;
    total_registered_users: number;
    active_users: number;
  } | null>(null);
  const [shops, setShops] = useState<AdminShopItem[]>([]);
  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    setError(null);
    try {
      const [ov, sh, us, al] = await Promise.all([
        getAdminOverviewApi(),
        listAdminShopsApi(),
        listAdminUsersApi(),
        listAdminAuditLogsApi(),
      ]);
      setMetrics(ov.platform_metrics);
      setShops(sh);
      setUsers(us);
      setLogs(al);
    } catch {
      setError('Super Admin authorization required.');
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-medium">Super Admin Platform Console</h2>
        <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
          Platform-level tenancy health, shop/user governance, and security audit logs (strictly isolated from shop pricing/customer data).
        </p>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: 'Total Shops', value: metrics?.total_registered_shops ?? 0 },
          { label: 'Active Shops', value: metrics?.active_shops ?? 0 },
          { label: 'Total Users', value: metrics?.total_registered_users ?? 0 },
          { label: 'Active Users', value: metrics?.active_users ?? 0 },
        ].map((c) => (
          <div key={c.label} className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
            <div className="text-xs uppercase opacity-65">{c.label}</div>
            <div className="mt-2 text-2xl font-medium">{c.value}</div>
          </div>
        ))}
      </div>

      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <div className="px-5 py-4 border-b border-black/10 dark:border-white/[0.06]">
          <h3 className="text-base font-medium">Registered Shops ({shops.length})</h3>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
            <tr>
              <th className="px-5 py-3">Shop</th>
              <th className="px-5 py-3">Type</th>
              <th className="px-5 py-3">Users</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {shops.map((s) => (
              <tr key={s.id}>
                <td className="px-5 py-3">
                  <div className="font-medium">{s.name}</div>
                  <div className="text-xs font-mono opacity-60">{s.slug}</div>
                </td>
                <td className="px-5 py-3 capitalize">{s.business_type}</td>
                <td className="px-5 py-3">{s.user_count}</td>
                <td className="px-5 py-3">{s.is_active ? 'Active' : 'Suspended'}</td>
                <td className="px-5 py-3 text-right">
                  <button
                    type="button"
                    onClick={async () => {
                      await toggleAdminShopStatusApi(s.id, !s.is_active);
                      loadAll();
                    }}
                    className="rounded-pill border border-black/10 dark:border-white/10 px-3 py-1 text-xs"
                  >
                    {s.is_active ? 'Suspend' : 'Activate'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <div className="px-5 py-4 border-b border-black/10 dark:border-white/[0.06]">
          <h3 className="text-base font-medium">Platform Users ({users.length})</h3>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
            <tr>
              <th className="px-5 py-3">User</th>
              <th className="px-5 py-3">Role</th>
              <th className="px-5 py-3">Shop</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="px-5 py-3">
                  <div className="font-medium">{u.full_name}</div>
                  <div className="text-xs opacity-60">{u.email}</div>
                </td>
                <td className="px-5 py-3 capitalize">{u.role.replace('_', ' ')}</td>
                <td className="px-5 py-3">{u.shop_name || 'Platform'}</td>
                <td className="px-5 py-3">{u.is_active ? 'Active' : 'Suspended'}</td>
                <td className="px-5 py-3 text-right">
                  {u.role !== 'super_admin' && (
                    <button
                      type="button"
                      onClick={async () => {
                        await toggleAdminUserStatusApi(u.id, !u.is_active);
                        loadAll();
                      }}
                      className="rounded-pill border border-black/10 dark:border-white/10 px-3 py-1 text-xs"
                    >
                      {u.is_active ? 'Suspend' : 'Activate'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
        <h3 className="text-base font-medium mb-3">Platform Audit Trail ({logs.length})</h3>
        <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-xs">
          {logs.slice(0, 20).map((l) => (
            <li key={l.id} className="py-2 flex justify-between gap-2">
              <span className="font-mono">{l.action} · {l.resource_type}</span>
              <span className="opacity-65">{l.created_at.slice(0, 19).replace('T', ' ')}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
};
