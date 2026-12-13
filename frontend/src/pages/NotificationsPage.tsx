import React, { useEffect, useState } from 'react';
import { Bell, Check, CheckCheck, RefreshCw, SlidersHorizontal } from 'lucide-react';
import {
  intelligenceService,
  type NotificationItem,
  type NotificationPreference,
} from '../services/intelligenceService';

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [prefs, setPrefs] = useState<NotificationPreference[]>([]);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [showPrefs, setShowPrefs] = useState(false);
  const [scanMsg, setScanMsg] = useState<string | null>(null);

  const load = () => {
    intelligenceService.listNotifications(unreadOnly).then(setItems).catch(() => {});
  };

  useEffect(() => {
    load();
  }, [unreadOnly]);

  useEffect(() => {
    intelligenceService.getNotificationPreferences().then(setPrefs).catch(() => {});
  }, []);

  const handleScan = async () => {
    const res = await intelligenceService.runNotificationScan();
    setScanMsg(
      `Scan complete: ${res.created_count} new alert(s), ${res.skipped_duplicates} duplicate(s) suppressed.`
    );
    load();
  };

  const handleMarkAll = async () => {
    await intelligenceService.markAllNotificationsRead();
    load();
  };

  const handleMarkOne = async (id: string) => {
    await intelligenceService.markNotificationRead(id);
    load();
  };

  const handleTogglePref = async (
    ntype: string,
    field: 'in_app_enabled' | 'email_enabled' | 'whatsapp_enabled'
  ) => {
    const next = prefs.map((p) =>
      p.notification_type === ntype ? { ...p, [field]: !p[field] } : p
    );
    setPrefs(next);
    await intelligenceService.updateNotificationPreferences(next);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-medium">Notification Center</h2>
          <p className="text-sm text-[#4B4B5E] dark:text-mist-text/70">
            Deduplicated expiry warnings, low-stock alerts, and channel preferences.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => setUnreadOnly((prev) => !prev)}
            className={`inline-flex h-10 items-center rounded-pill border px-4 text-sm font-medium ${
              unreadOnly
                ? 'border-periwinkle bg-periwinkle/15 text-periwinkle'
                : 'border-black/10 dark:border-white/10'
            }`}
          >
            {unreadOnly ? 'Showing Unread' : 'All Alerts'}
          </button>
          <button
            type="button"
            onClick={() => setShowPrefs((prev) => !prev)}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <SlidersHorizontal className="h-4 w-4" /> Preferences
          </button>
          <button
            type="button"
            onClick={handleScan}
            className="inline-flex h-10 items-center gap-2 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-sm font-medium text-white"
          >
            <RefreshCw className="h-4 w-4" /> Run Alert Scan
          </button>
          <button
            type="button"
            onClick={handleMarkAll}
            className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-sm font-medium"
          >
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
        </div>
      </div>

      {scanMsg && (
        <div className="rounded-xl border border-periwinkle/30 bg-periwinkle/10 px-4 py-3 text-sm">
          {scanMsg}
        </div>
      )}

      {showPrefs && (
        <section className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-5 overflow-x-auto">
          <h3 className="text-base font-medium mb-3">Notification Channel Preferences</h3>
          <table className="w-full text-left text-sm">
            <thead className="border-b border-black/10 dark:border-white/10 text-xs uppercase opacity-65">
              <tr>
                <th className="py-2 pr-4">Alert Type</th>
                <th className="py-2 pr-4">In-App</th>
                <th className="py-2 pr-4">Email (SMTP)</th>
                <th className="py-2">WhatsApp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-black/5 dark:divide-white/[0.05]">
              {prefs.map((p) => (
                <tr key={p.notification_type}>
                  <td className="py-2.5 pr-4 capitalize">{p.notification_type.replace('_', ' ')}</td>
                  <td className="py-2.5 pr-4">
                    <input
                      type="checkbox"
                      checked={p.in_app_enabled}
                      onChange={() => handleTogglePref(p.notification_type, 'in_app_enabled')}
                    />
                  </td>
                  <td className="py-2.5 pr-4">
                    <input
                      type="checkbox"
                      checked={p.email_enabled}
                      onChange={() => handleTogglePref(p.notification_type, 'email_enabled')}
                    />
                  </td>
                  <td className="py-2.5">
                    <input
                      type="checkbox"
                      checked={p.whatsapp_enabled}
                      onChange={() => handleTogglePref(p.notification_type, 'whatsapp_enabled')}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      <div className="space-y-3">
        {items.map((n) => (
          <article
            key={n.id}
            className={`rounded-card border p-5 flex items-start gap-4 ${
              n.is_read
                ? 'bg-white/60 dark:bg-night-panel/60 border-black/5 dark:border-white/[0.04] opacity-75'
                : 'bg-white dark:bg-night-panel border-periwinkle/30'
            }`}
          >
            <Bell className="h-5 w-5 text-periwinkle shrink-0 mt-0.5" />
            <div className="flex-1">
              <div className="flex items-center justify-between gap-2">
                <h3 className="font-medium text-sm">{n.title}</h3>
                <div className="flex items-center gap-2">
                  <span className="text-xs uppercase rounded-pill bg-black/5 dark:bg-white/10 px-2.5 py-0.5">
                    {n.severity}
                  </span>
                  {!n.is_read && (
                    <button
                      type="button"
                      onClick={() => handleMarkOne(n.id)}
                      className="inline-flex items-center gap-1 rounded-pill border border-black/10 dark:border-white/10 px-2.5 py-0.5 text-xs hover:bg-black/5 dark:hover:bg-white/10"
                    >
                      <Check className="h-3 w-3" /> Read
                    </button>
                  )}
                </div>
              </div>
              <p className="mt-1 text-sm opacity-75">{n.message}</p>
            </div>
          </article>
        ))}
        {items.length === 0 && (
          <div className="rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/[0.06] p-10 text-center text-sm opacity-60">
            No notifications yet. Click &ldquo;Run Alert Scan&rdquo; to evaluate expiry and stock thresholds.
          </div>
        )}
      </div>
    </div>
  );
};
