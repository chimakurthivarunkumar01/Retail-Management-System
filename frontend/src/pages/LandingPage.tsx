import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ChevronDown,
  Layers,
  Clock,
  Receipt,
  Building2,
  ShieldCheck,
  BarChart3,
  Menu,
  X,
} from 'lucide-react';

const CAPABILITIES = [
  {
    icon: Layers,
    title: 'FEFO Batch-Wise Inventory',
    description:
      'Track every incoming purchase as an independent batch with its own manufacturing and expiry date, automatically allocating the earliest valid batch at checkout.',
  },
  {
    icon: Clock,
    title: 'Smart Expiry Protection',
    description:
      'Automated 30, 15, 7, and 3-day warnings flag at-risk stock early, calculate financial exposure, and block expired batches from ever being billed.',
  },
  {
    icon: Receipt,
    title: 'Atomic POS & Billing',
    description:
      'Barcode-ready checkout that deducts exact FEFO batches inside database transactions, updates live low-stock alerts, and generates printable PDF invoices.',
  },
  {
    icon: BarChart3,
    title: 'Intelligent Reorder Engine',
    description:
      'Combine daily sales velocity, supplier lead time, and safety stock thresholds to surface accurate purchase recommendations before shelves go empty.',
  },
  {
    icon: Building2,
    title: 'Multi-Branch Operations',
    description:
      'Run multiple storefronts from one calm workspace with branch-isolated stock ledgers, inter-branch transfers, and unified profit reporting.',
  },
  {
    icon: ShieldCheck,
    title: 'Role-Based Shop Isolation',
    description:
      'Enforce strict tenant boundaries across Shop Owners, Store Managers, Inventory Staff, and Billing Staff with full server-side audit logging.',
  },
];

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [scrollY, setScrollY] = useState(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrollY(window.scrollY);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const heroScale = Math.min(1.08, 1 + scrollY * 0.00012);
  const heroDarken = Math.min(0.65, scrollY * 0.0007);

  const handleGetStarted = (e: React.FormEvent) => {
    e.preventDefault();
    navigate('/register', { state: { email } });
  };

  return (
    <div className="min-h-screen bg-night text-mist-text font-sans">
      {/* Slim light paper announcement strip */}
      <div className="bg-paper text-[#171721] text-xs sm:text-[13px] font-medium text-center py-2 px-4">
        SmartRetail v1 — FEFO batch tracking, automated expiry alerts, and multi-branch POS built for modern grocers.
      </div>

      {/* Full-viewport atmospheric hero */}
      <section className="relative min-h-[calc(100vh-36px)] w-full overflow-hidden flex flex-col justify-between">
        {/* Background painterly landscape with subtle motion & scroll scale/darken */}
        <div className="absolute inset-0 z-0 overflow-hidden" aria-hidden="true">
          <img
            src="/hero-dawn.png"
            alt=""
            className="h-full w-full object-cover object-center animate-mist-drift transition-transform duration-150 ease-out"
            style={{ transform: `scale(${heroScale})` }}
          />
          {/* Top-edge fade into #171721 for navigation readability */}
          <div
            className="absolute inset-0"
            style={{
              background:
                'linear-gradient(180deg, #171721 0%, rgba(23,23,33,0.72) 22%, rgba(23,23,33,0.18) 52%, rgba(23,23,33,0.55) 100%)',
            }}
          />
          {/* Scroll darkening veil */}
          <div
            className="absolute inset-0 bg-night transition-opacity duration-150"
            style={{ opacity: heroDarken }}
          />
        </div>

        {/* Transparent navigation bar laid over the hero image */}
        <header className="relative z-20 mx-auto w-full max-w-7xl px-6 py-5 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5 group">
            <span className="inline-flex h-7 w-7 items-center justify-center rounded-full border border-white/25 bg-white/10 backdrop-blur-md">
              <span className="h-2.5 w-2.5 rounded-full bg-periwinkle" />
            </span>
            <span className="text-[13px] font-medium uppercase tracking-[0.22em] text-mist-text">
              SmartRetail
            </span>
          </Link>

          <nav
            aria-label="Primary"
            className="hidden md:flex items-center gap-7 text-[15px] font-medium text-mist-text/90"
          >
            <a href="#capabilities" className="inline-flex items-center gap-1 hover:text-white transition-colors">
              Inventory <ChevronDown className="h-3.5 w-3.5 opacity-70" />
            </a>
            <a href="#capabilities" className="inline-flex items-center gap-1 hover:text-white transition-colors">
              Expiry &amp; FEFO <ChevronDown className="h-3.5 w-3.5 opacity-70" />
            </a>
            <a href="#capabilities" className="inline-flex items-center gap-1 hover:text-white transition-colors">
              POS Billing <ChevronDown className="h-3.5 w-3.5 opacity-70" />
            </a>
            <a href="#architecture" className="inline-flex items-center gap-1 hover:text-white transition-colors">
              Multi-Branch <ChevronDown className="h-3.5 w-3.5 opacity-70" />
            </a>
          </nav>

          <div className="hidden md:flex items-center gap-4">
            <Link
              to="/login"
              className="text-[15px] font-medium text-mist-text/90 hover:text-white transition-colors px-2"
            >
              Log in
            </Link>
            <Link
              to="/register"
              className="inline-flex h-10 items-center justify-center rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-[15px] font-medium text-white transition-colors"
            >
              Open Store
            </Link>
          </div>

          <button
            type="button"
            className="md:hidden inline-flex h-10 w-10 items-center justify-center rounded-pill bg-white/10 backdrop-blur-md text-mist-text"
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            onClick={() => setMobileMenuOpen((prev) => !prev)}
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </header>

        {/* Mobile navigation drawer */}
        {mobileMenuOpen && (
          <div className="relative z-20 md:hidden mx-4 rounded-card bg-night-panel/95 backdrop-blur-xl border border-white/10 p-5 space-y-4">
            <nav className="flex flex-col gap-3 text-[15px] font-medium">
              <a href="#capabilities" onClick={() => setMobileMenuOpen(false)} className="hover:text-white">
                Inventory &amp; FEFO
              </a>
              <a href="#capabilities" onClick={() => setMobileMenuOpen(false)} className="hover:text-white">
                Smart Expiry Alerts
              </a>
              <a href="#architecture" onClick={() => setMobileMenuOpen(false)} className="hover:text-white">
                Multi-Branch Operations
              </a>
            </nav>
            <div className="flex items-center gap-3 pt-2 border-t border-white/10">
              <Link
                to="/login"
                className="flex-1 h-10 inline-flex items-center justify-center rounded-pill bg-white/10 text-[15px] font-medium"
              >
                Log in
              </Link>
              <Link
                to="/register"
                className="flex-1 h-10 inline-flex items-center justify-center rounded-pill bg-periwinkle text-[15px] font-medium text-white"
              >
                Open Store
              </Link>
            </div>
          </div>
        )}

        {/* Hero text in the top third, centred */}
        <div className="relative z-10 mx-auto max-w-4xl px-6 pt-8 sm:pt-12 pb-36 text-center animate-hero-fade">
          <h1 className="text-3xl sm:text-[49px] sm:leading-[1.1] font-medium tracking-normal text-mist-text">
            Quiet precision for every shelf.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-base sm:text-[20px] sm:leading-[1.45] font-normal text-mist-text/90">
            Intelligent batch-wise inventory, FEFO expiry protection, and POS billing.
            <br className="hidden sm:inline" /> Built to eliminate stockouts and expiry losses across every store you run.
          </p>

          {/* Sign-up control: translucent dark input with embedded periwinkle pill + demo pill */}
          <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
            <form
              onSubmit={handleGetStarted}
              className="flex w-full sm:w-auto sm:min-w-[390px] items-center rounded-pill bg-white/10 backdrop-blur-md border border-white/15 p-1 pl-5 focus-within:border-periwinkle"
            >
              <label htmlFor="hero-email" className="sr-only">
                Work email address
              </label>
              <input
                id="hero-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Enter your work email"
                className="w-full bg-transparent text-[15px] text-mist-text placeholder:text-mist-text/65 focus:outline-none pr-3"
              />
              <button
                type="submit"
                className="shrink-0 h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-5 text-[15px] font-medium text-white transition-colors"
              >
                Get Started
              </button>
            </form>

            <Link
              to="/app"
              className="w-full sm:w-auto inline-flex h-[48px] sm:h-[50px] items-center justify-center rounded-pill bg-white/10 hover:bg-white/15 backdrop-blur-md border border-white/15 px-6 text-[15px] font-medium text-mist-text transition-colors"
            >
              Explore Demo
            </Link>
          </div>
        </div>

        {/* Bottom dark translucent legal / status bar */}
        <div className="relative z-10 w-full bg-night/70 backdrop-blur-md border-t border-white/[0.06] py-2.5 px-4 text-center text-[11px] text-mist-text/75">
          SmartRetail is an intelligent retail operations platform. Multi-tenant shop isolation, deterministic FEFO allocation, and server-side RBAC are active on all plans.
        </div>
      </section>

      {/* Post-hero section on #171721 with large centred headings and product cards */}
      <main id="capabilities" className="bg-night py-24 px-6">
        <div className="mx-auto max-w-6xl">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl sm:text-4xl font-medium tracking-normal text-mist-text">
              Every aisle, batch, and expiry date in clear view.
            </h2>
            <p className="mt-4 text-base sm:text-lg text-mist-text/75">
              Replace spreadsheets and guesswork with a single ledger that tracks every unit from supplier invoice to checkout receipt.
            </p>
          </div>

          <div className="mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {CAPABILITIES.map(({ icon: Icon, title, description }) => (
              <article
                key={title}
                className="rounded-card bg-night-panel border border-white/[0.06] p-7 hover:bg-night-elevated/70 transition-colors"
              >
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-periwinkle/15 text-periwinkle">
                  <Icon className="h-5 w-5" aria-hidden="true" />
                </div>
                <h3 className="mt-5 text-lg font-medium text-mist-text">{title}</h3>
                <p className="mt-2.5 text-[15px] leading-relaxed text-mist-text/75">
                  {description}
                </p>
              </article>
            ))}
          </div>
        </div>
      </main>

      <footer id="architecture" className="border-t border-white/[0.06] bg-night py-10 px-6">
        <div className="mx-auto max-w-6xl flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-mist-text/60">
          <span>© {new Date().getFullYear()} SmartRetail. All rights reserved.</span>
          <div className="flex items-center gap-6">
            <Link to="/login" className="hover:text-mist-text transition-colors">
              Sign in
            </Link>
            <Link to="/register" className="hover:text-mist-text transition-colors">
              Register shop
            </Link>
            <Link to="/app" className="hover:text-mist-text transition-colors">
              Workspace
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
};
