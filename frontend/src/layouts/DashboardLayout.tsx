import React, { useEffect, useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Package,
  Layers,
  Clock,
  Receipt,
  Truck,
  BarChart3,
  Bell,
  Building2,
  Sun,
  Moon,
  Search,
  LogOut,
  FileSpreadsheet,
  Users,
  UserCircle,
  Shield,
  Menu,
  X,
} from 'lucide-react';
import { fetchHealth } from '../services/api';
import { intelligenceService } from '../services/intelligenceService';
import { useAuth } from '../contexts/AuthContext';

const SHOP_NAV_ITEMS = [
  { label: 'Dashboard', to: '/app', icon: LayoutDashboard, perm: 'analytics:read' },
  { label: 'Products', to: '/app/products', icon: Package, perm: 'products:read' },
  { label: 'Batches & Stock', to: '/app/inventory', icon: Layers, perm: 'inventory:read' },
  { label: 'Expiry Center', to: '/app/expiry', icon: Clock, perm: 'inventory:read' },
  { label: 'POS Billing', to: '/app/billing', icon: Receipt, perm: 'billing:operate' },
  { label: 'Availability', to: '/app/availability', icon: Search, perm: 'products:read' },
  { label: 'Suppliers & POs', to: '/app/suppliers', icon: Truck, perm: 'suppliers:manage' },
  { label: 'Analytics', to: '/app/analytics', icon: BarChart3, perm: 'analytics:read' },
  { label: 'Reports', to: '/app/reports', icon: FileSpreadsheet, perm: 'reports:export' },
  { label: 'Branches', to: '/app/branches', icon: Building2, perm: 'inventory:read' },
  { label: 'Notifications', to: '/app/notifications', icon: Bell, perm: 'notifications:read' },
  { label: 'Staff & Shop', to: '/app/staff', icon: Users, perm: 'users:read' },
  { label: 'Profile', to: '/app/profile', icon: UserCircle, perm: null },
];

const ADMIN_NAV_ITEMS = [
  { label: 'Super Admin', to: '/app/admin', icon: Shield },
  { label: 'Profile', to: '/app/profile', icon: UserCircle },
];

export const DashboardLayout: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout, hasPermission } = useAuth();
  const [darkMode, setDarkMode] = useState(true);
  const [apiStatus, setApiStatus] = useState<'checking' | 'online' | 'offline'>('checking');
  const [unreadCount, setUnreadCount] = useState(0);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
  }, [darkMode]);

  useEffect(() => {
    fetchHealth()
      .then(() => setApiStatus('online'))
      .catch(() => setApiStatus('offline'));
  }, []);

  useEffect(() => {
    if (user?.role === 'super_admin' || !user?.shop_id) return;
    intelligenceService
      .listNotifications(true)
      .then((rows) => setUnreadCount(rows.length))
      .catch(() => {});
  }, [user, location.pathname]);

  useEffect(() => {
    setMobileNavOpen(false);
  }, [location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const navItems =
    user?.role === 'super_admin'
      ? ADMIN_NAV_ITEMS
      : SHOP_NAV_ITEMS.filter((item) => !item.perm || hasPermission(item.perm));

  const renderSidebarContent = () => (
    <>
      <Link to="/" className="flex items-center gap-2.5 px-2 pb-6">
        <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-periwinkle/15">
          <span className="h-2.5 w-2.5 rounded-full bg-periwinkle" />
        </span>
        <span className="text-[13px] font-semibold uppercase tracking-[0.2em]">SmartRetail</span>
      </Link>

      <nav aria-label="Workspace" className="flex-1 space-y-1 overflow-y-auto">
        {navItems.map(({ label, to, icon: Icon }) => {
          const active = location.pathname === to;
          return (
            <Link
              key={to}
              to={to}
              className={`flex items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-[14px] font-medium transition-colors ${
                active
                  ? 'bg-periwinkle text-white'
                  : 'text-[#4B4B5E] dark:text-mist-text/75 hover:bg-black/5 dark:hover:bg-white/[0.05]'
              }`}
            >
              <span className="flex items-center gap-3">
                <Icon className="h-4 w-4" aria-hidden="true" />
                {label}
              </span>
              {to === '/app/notifications' && unreadCount > 0 && (
                <span
                  className={`rounded-pill px-2 py-0.5 text-[11px] font-semibold ${
                    active ? 'bg-white/20 text-white' : 'bg-periwinkle/20 text-periwinkle'
                  }`}
                >
                  {unreadCount}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      <div className="pt-4 border-t border-black/10 dark:border-white/[0.06] flex items-center justify-between text-xs">
        <span className="inline-flex items-center gap-2 text-[#4B4B5E] dark:text-mist-text/70">
          <span
            className={`h-2 w-2 rounded-full ${
              apiStatus === 'online'
                ? 'bg-emerald-400'
                : apiStatus === 'offline'
                ? 'bg-amber-400'
                : 'bg-slate-400'
            }`}
          />
          API {apiStatus}
        </span>
        <button
          type="button"
          onClick={() => setDarkMode((prev) => !prev)}
          className="inline-flex h-8 w-8 items-center justify-center rounded-pill border border-black/10 dark:border-white/10 hover:bg-black/5 dark:hover:bg-white/10"
          aria-label="Toggle light and dark theme"
        >
          {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
      </div>
    </>
  );

  return (
    <div className="min-h-screen flex bg-[#F7F7FA] text-[#171721] dark:bg-night dark:text-mist-text transition-colors">
      <aside className="hidden lg:flex w-64 shrink-0 flex-col border-r border-black/10 dark:border-white/[0.06] bg-white dark:bg-night-panel p-5">
        {renderSidebarContent()}
      </aside>

      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/60" onClick={() => setMobileNavOpen(false)} />
          <aside className="relative z-10 w-72 max-w-[85vw] flex flex-col bg-white dark:bg-night-panel p-5 border-r border-black/10 dark:border-white/10">
            <button
              type="button"
              onClick={() => setMobileNavOpen(false)}
              className="self-end mb-2 p-1 rounded-lg opacity-75 hover:opacity-100"
              aria-label="Close navigation menu"
            >
              <X className="h-5 w-5" />
            </button>
            {renderSidebarContent()}
          </aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b border-black/10 dark:border-white/[0.06] bg-white/80 dark:bg-night/80 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              className="lg:hidden inline-flex h-9 w-9 items-center justify-center rounded-xl border border-black/10 dark:border-white/10"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="truncate">
              <h1 className="text-base font-medium truncate">
                {user?.shop_name || (user?.role === 'super_admin' ? 'Platform Administration' : 'SmartRetail Workspace')}
              </h1>
              <p className="text-xs text-[#4B4B5E] dark:text-mist-text/65 capitalize truncate">
                {user?.full_name} · {user?.role.replace('_', ' ')}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex h-10 items-center gap-2 rounded-pill border border-black/10 dark:border-white/10 px-4 text-[14px] font-medium hover:bg-black/5 dark:hover:bg-white/10 transition-colors"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </header>
        <main className="flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
