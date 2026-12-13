import React, { useEffect, useState } from 'react';
import { Plus } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import {
  createStaffApi,
  getCurrentShopApi,
  listShopAuditLogsApi,
  listStaffApi,
  updateCurrentShopApi,
  updateStaffApi,
} from '../services/authService';
import { intelligenceService, type BranchItem } from '../services/intelligenceService';
import type { AuditLogItem, ShopProfile, UserProfile } from '../types/auth';

export const StaffPage: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const [staff, setStaff] = useState<UserProfile[]>([]);
  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [shop, setShop] = useState<ShopProfile | null>(null);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role_name: 'billing_staff',
    branch_id: '',
    phone: '',
  });

  const [shopForm, setShopForm] = useState({
    name: '',
    phone: '',
    email: '',
    address: '',
  });

  const loadAll = async () => {
    try {
      const [users, brs, currentShop] = await Promise.all([
        listStaffApi(),
        intelligenceService.listBranches(),
        getCurrentShopApi(),
      ]);
      setStaff(users);
      setBranches(brs);
      setShop(currentShop);
      setShopForm({
        name: currentShop.name,
        phone: currentShop.phone || '',
        email: currentShop.email || '',
        address: currentShop.address || '',
      });
      if (hasPermission('reports:export')) {
        listShopAuditLogsApi().then(setAuditLogs).catch(() => {});
      }
    } catch {
      setError('Unable to load staff and shop details.');
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreateStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await createStaffApi({
        ...form,
        branch_id: form.branch_id || undefined,
        phone: form.phone || undefined,
      });
      setForm({ full_name: '', email: '', password: '', role_name: 'billing_staff', branch_id: '', phone: '' });
      setNotice('Staff account created.');
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Could not create staff user.');
    }
  };

  const handleToggleStaff = async (member: UserProfile) => {
    setError(null);
    try {
      await updateStaffApi(member.id, { is_active: !member.is_active });
      await loadAll();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Could not update staff status.');
    }
  };

  const handleUpdateShop = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await updateCurrentShopApi(shopForm);
      setNotice('Shop profile updated.');
      await loadAll();
    } catch {
      setError('Failed to update shop profile.');
    }
  };

  const branchMap = Object.fromEntries(branches.map((b) => [b.id, b.name]));

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-medium">Staff &amp; Shop Administration</h2>
        <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
          Manage store staff roles, branch assignments, shop settings, and security audit logs.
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

      {hasPermission('users:manage') && (
        <form
          onSubmit={handleCreateStaff}
          className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 space-y-3"
        >
          <h3 className="text-base font-medium">Add Staff Member</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <input
              required
              placeholder="Full name"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            />
            <input
              required
              type="email"
              placeholder="Email"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            />
            <input
              required
              type="password"
              minLength={8}
              placeholder="Initial password (min 8 chars)"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            />
            <select
              value={form.role_name}
              onChange={(e) => setForm({ ...form, role_name: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            >
              <option value="store_manager">Store Manager</option>
              <option value="inventory_staff">Inventory Staff</option>
              <option value="billing_staff">Billing Staff</option>
            </select>
            <select
              value={form.branch_id}
              onChange={(e) => setForm({ ...form, branch_id: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            >
              <option value="">Default Main Branch</option>
              {branches.map((b) => (
                <option key={b.id} value={b.id}>{b.name}</option>
              ))}
            </select>
            <button
              type="submit"
              className="inline-flex h-10 items-center justify-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
            >
              <Plus className="h-4 w-4" /> Invite Staff
            </button>
          </div>
        </form>
      )}

      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] overflow-x-auto">
        <div className="px-5 py-4 border-b border-black/10 dark:border-white/[0.06]">
          <h3 className="text-base font-medium">Team Members ({staff.length})</h3>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="border-b border-black/10 dark:border-white/[0.06] text-xs uppercase opacity-65">
            <tr>
              <th className="px-5 py-3">Name</th>
              <th className="px-5 py-3">Email</th>
              <th className="px-5 py-3">Role</th>
              <th className="px-5 py-3">Branch</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
            {staff.map((m) => (
              <tr key={m.id}>
                <td className="px-5 py-3 font-medium">{m.full_name}</td>
                <td className="px-5 py-3">{m.email}</td>
                <td className="px-5 py-3 capitalize">{m.role.replace('_', ' ')}</td>
                <td className="px-5 py-3">{(m.branch_id && branchMap[m.branch_id]) || 'Main'}</td>
                <td className="px-5 py-3">
                  <span
                    className={`rounded-pill px-2.5 py-0.5 text-xs ${
                      m.is_active ? 'bg-emerald-500/15 text-emerald-400' : 'bg-rose-500/15 text-rose-400'
                    }`}
                  >
                    {m.is_active ? 'Active' : 'Suspended'}
                  </span>
                </td>
                <td className="px-5 py-3 text-right">
                  {hasPermission('users:manage') && m.id !== user?.id && (
                    <button
                      type="button"
                      onClick={() => handleToggleStaff(m)}
                      className="rounded-pill border border-black/10 dark:border-white/10 px-3 py-1 text-xs"
                    >
                      {m.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      {hasPermission('shop:manage') && shop && (
        <form
          onSubmit={handleUpdateShop}
          className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 space-y-3"
        >
          <div className="flex items-center justify-between">
            <h3 className="text-base font-medium">Shop Settings</h3>
            <span className="text-xs font-mono opacity-65">Public slug: {shop.slug}</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              required
              placeholder="Shop Name"
              value={shopForm.name}
              onChange={(e) => setShopForm({ ...shopForm, name: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            />
            <input
              placeholder="Shop Phone"
              value={shopForm.phone}
              onChange={(e) => setShopForm({ ...shopForm, phone: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            />
            <input
              type="email"
              placeholder="Shop Contact Email"
              value={shopForm.email}
              onChange={(e) => setShopForm({ ...shopForm, email: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            />
            <input
              placeholder="Shop Address"
              value={shopForm.address}
              onChange={(e) => setShopForm({ ...shopForm, address: e.target.value })}
              className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            />
          </div>
          <button type="submit" className="h-10 rounded-pill bg-periwinkle px-5 text-sm font-medium text-white">
            Save Shop Settings
          </button>
        </form>
      )}

      {auditLogs.length > 0 && (
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
          <h3 className="text-base font-medium mb-3">Recent Security Audit Logs</h3>
          <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-xs">
            {auditLogs.slice(0, 15).map((log) => (
              <li key={log.id} className="py-2 flex justify-between gap-3">
                <span className="font-mono">{log.action} ({log.resource_type})</span>
                <span className="opacity-65">{log.created_at.slice(0, 19).replace('T', ' ')}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
};
