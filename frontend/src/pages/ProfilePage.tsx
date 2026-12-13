import React, { useEffect, useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import {
  changePasswordApi,
  listSessionsApi,
  revokeSessionApi,
  updateProfileApi,
} from '../services/authService';
import type { SessionItem } from '../types/auth';

export const ProfilePage: React.FC = () => {
  const { user, refreshProfile } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [currentPw, setCurrentPw] = useState('');
  const [newPw, setNewPw] = useState('');
  const [sessions, setSessions] = useState<SessionItem[]>([]);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = () => {
    listSessionsApi().then(setSessions).catch(() => {});
  };

  useEffect(() => {
    setFullName(user?.full_name || '');
    setPhone(user?.phone || '');
    loadSessions();
  }, [user]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await updateProfileApi({ full_name: fullName, phone: phone || undefined });
      await refreshProfile();
      setNotice('Profile updated.');
    } catch {
      setError('Failed to update profile.');
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const res = await changePasswordApi(currentPw, newPw);
      setNotice(res.message);
      setCurrentPw('');
      setNewPw('');
      loadSessions();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { error?: { message?: string } } } })?.response?.data?.error?.message;
      setError(msg || 'Failed to change password.');
    }
  };

  const handleRevokeSession = async (id: string) => {
    await revokeSessionApi(id);
    loadSessions();
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h2 className="text-2xl font-medium">My Profile &amp; Security</h2>
        <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
          Update your contact information, password, and active device sessions.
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
        onSubmit={handleSaveProfile}
        className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 space-y-3"
      >
        <h3 className="text-base font-medium">Account Details</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
          <input
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Full name"
            className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2"
          />
          <input
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="Phone number"
            className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2"
          />
        </div>
        <button type="submit" className="h-9 rounded-pill bg-periwinkle px-5 text-sm font-medium text-white">
          Save Profile
        </button>
      </form>

      <form
        onSubmit={handleChangePassword}
        className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 space-y-3"
      >
        <h3 className="text-base font-medium">Change Password</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
          <input
            required
            type="password"
            value={currentPw}
            onChange={(e) => setCurrentPw(e.target.value)}
            placeholder="Current password"
            className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2"
          />
          <input
            required
            minLength={8}
            type="password"
            value={newPw}
            onChange={(e) => setNewPw(e.target.value)}
            placeholder="New password (min 8 chars)"
            className="rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2"
          />
        </div>
        <button type="submit" className="h-9 rounded-pill bg-periwinkle px-5 text-sm font-medium text-white">
          Update Password
        </button>
      </form>

      <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5">
        <h3 className="text-base font-medium mb-3">Active &amp; Recent Sessions ({sessions.length})</h3>
        <ul className="divide-y divide-black/5 dark:divide-white/[0.05] text-xs">
          {sessions.map((s) => (
            <li key={s.id} className="py-2.5 flex items-center justify-between gap-2">
              <div>
                <div className="font-mono">{s.id.slice(0, 12)}…</div>
                <div className="opacity-65">Expires: {s.expires_at.slice(0, 16).replace('T', ' ')}</div>
              </div>
              {s.is_active ? (
                <button
                  type="button"
                  onClick={() => handleRevokeSession(s.id)}
                  className="rounded-pill border border-rose-500/40 text-rose-400 px-3 py-1"
                >
                  Revoke
                </button>
              ) : (
                <span className="opacity-50">Revoked / Expired</span>
              )}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
};
