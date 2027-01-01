import React, { useEffect, useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Bell,
  Briefcase,
  Calculator,
  FileText,
  GitCompare,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Newspaper,
  PieChart,
  ShieldAlert,
  Sun,
  Target,
  User,
  X,
} from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import { formatNumber, formatPct, valueColorClass } from '../lib/format';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/stocks', label: 'Stock Analysis', icon: Activity },
  { to: '/advisor', label: 'Buy & Sell Advisor', icon: Target },
  { to: '/compare', label: 'Stock Compare', icon: GitCompare },
  { to: '/mutual-funds', label: 'Mutual Funds', icon: PieChart },
  { to: '/calculators', label: 'Budget & SIP Calc', icon: Calculator },
  { to: '/intelligence', label: 'Market Intelligence', icon: Newspaper },
  { to: '/portfolio', label: 'Portfolio & SIPs', icon: Briefcase },
  { to: '/risk', label: 'Risk Management', icon: ShieldAlert },
  { to: '/reports', label: 'Daily Report & Audit', icon: FileText },
  { to: '/alerts', label: 'Alerts & Notifs', icon: Bell },
];

export default function Layout({ children }: { children: React.ReactNode }) {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [indices, setIndices] = useState<any[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    apiFetch('/api/market/indices')
      .then((res) => setIndices(res.indices || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      return;
    }
    apiFetch('/api/alerts/notifications')
      .then((res) => setUnreadCount(res.unread_count || 0))
      .catch(() => {});
  }, [user]);

  const SidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex h-16 items-center gap-2.5 border-b border-slate-200 px-5 dark:border-slate-800/80">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 text-white shadow-sm">
          <BarChart3 className="h-5 w-5" />
        </div>
        <div>
          <div className="text-sm font-extrabold tracking-tight text-slate-900 dark:text-white">
            Artha<span className="text-emerald-500">AI</span>
          </div>
          <div className="text-[10px] font-medium uppercase tracking-widest text-slate-400">
            NSE · BSE · AMFI
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? 'bg-emerald-500/12 text-emerald-700 dark:bg-emerald-500/15 dark:text-emerald-300'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/60 dark:hover:text-slate-100'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{label}</span>
            {label === 'Alerts & Notifs' && unreadCount > 0 && (
              <span className="ml-auto rounded-full bg-rose-500 px-1.5 py-0.5 text-[10px] font-bold text-white">
                {unreadCount}
              </span>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-200 p-3 dark:border-slate-800/80">
        {user ? (
          <div className="flex items-center justify-between gap-2 rounded-xl bg-slate-100 px-3 py-2.5 dark:bg-[#131b2c]">
            <button onClick={() => navigate('/auth')} className="flex min-w-0 items-center gap-2.5 text-left">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-emerald-600 text-xs font-bold text-white">
                {user.full_name?.[0]?.toUpperCase() || 'U'}
              </div>
              <div className="min-w-0">
                <div className="truncate text-xs font-semibold text-slate-900 dark:text-slate-100">{user.full_name}</div>
                <div className="truncate text-[10px] capitalize text-slate-500">{user.profile?.risk_tolerance} profile</div>
              </div>
            </button>
            <button
              onClick={logout}
              title="Sign out"
              className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-200 hover:text-rose-500 dark:hover:bg-slate-800"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        ) : (
          <button
            onClick={() => {
              setSidebarOpen(false);
              navigate('/auth');
            }}
            className="btn-primary w-full"
          >
            <User className="h-4 w-4" />
            Sign In / Register
          </button>
        )}
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-[#090d16]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white dark:border-slate-800/80 dark:bg-[#0b101b] lg:block lg:sticky lg:top-0 lg:h-screen">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/60 backdrop-blur-sm" onClick={() => setSidebarOpen(false)} />
          <aside className="relative z-10 w-64 bg-white dark:bg-[#0b101b] shadow-2xl">
            <button
              onClick={() => setSidebarOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-400 hover:text-slate-200"
            >
              <X className="h-5 w-5" />
            </button>
            {SidebarContent}
          </aside>
        </div>
      )}

      {/* Main Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar with live market ticker */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white/85 px-4 backdrop-blur-md dark:border-slate-800/80 dark:bg-[#0b101b]/85 lg:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden items-center gap-5 overflow-x-auto md:flex">
              {indices.length === 0 ? (
                <span className="text-xs text-slate-400">Loading NSE/BSE benchmarks...</span>
              ) : (
                indices.slice(0, 3).map((idx) => (
                  <div key={idx.symbol} className="flex items-center gap-2 whitespace-nowrap text-xs">
                    <span className="font-semibold text-slate-700 dark:text-slate-200">{idx.display_symbol}</span>
                    {idx.price !== null && idx.price !== undefined ? (
                      <>
                        <span className="font-mono tabular-nums text-slate-900 dark:text-white">
                          {formatNumber(idx.price, 2)}
                        </span>
                        <span className={`font-mono font-medium tabular-nums ${valueColorClass(idx.change_pct)}`}>
                          {formatPct(idx.change_pct)}
                        </span>
                      </>
                    ) : (
                      <span className="text-slate-400">Unavailable</span>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => navigate('/alerts')}
              className="relative rounded-xl border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-100 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"
              title="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[9px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </button>
            <button
              onClick={toggleTheme}
              className="rounded-xl border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-100 dark:border-slate-800 dark:text-slate-300 dark:hover:bg-slate-800"
              title="Toggle theme"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        {/* Page Body */}
        <main className="mx-auto w-full max-w-[1440px] flex-1 space-y-6 p-4 lg:p-6">
          {children}
        </main>

        <footer className="border-t border-slate-200 px-6 py-3 text-[11px] text-slate-500 dark:border-slate-800/80 dark:text-slate-400">
          ArthaAI Decision-Support Platform · Market data is delayed/EOD from verified external APIs (Yahoo Finance / AMFI via MFAPI.in / RSS). Never executes trades without explicit user authorization. Not SEBI-registered investment advice.
        </footer>
      </div>
    </div>
  );
}
