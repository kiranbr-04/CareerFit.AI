import React, { useEffect, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  FileCheck2,
  FileSearch,
  History,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  User,
  UserPlus,
  X,
} from "lucide-react";
import CareerFitLogo from "./CareerFitLogo";
import { useAuth } from "../hooks/useAuth";

const PUBLIC_NAV_ITEMS = [
  { label: "Home", id: "home" },
  { label: "Features", id: "features" },
  { label: "How It Works", id: "how-it-works" },
  { label: "About", id: "about" },
];

export default function Navbar({ variant = "public" }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const { user, isAuthenticated, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const isAuthLayoutView = variant === "authenticated" && isAuthenticated;

  useEffect(() => {
    const onScroll = () => {
      setScrolled(window.scrollY > 12);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const handleAnchor = (sectionId) => {
    setMobileOpen(false);
    if (location.pathname !== "/") {
      navigate(`/#${sectionId}`);
      return;
    }
    if (sectionId === "home") {
      window.scrollTo({ top: 0, behavior: "smooth" });
      return;
    }
    const target = document.getElementById(sectionId);
    if (target) {
      target.scrollIntoView({ behavior: "smooth" });
    }
  };

  const handleLogout = async () => {
    setMobileOpen(false);
    await logout();
    navigate("/", { replace: true });
  };

  const headerSurface = isAuthLayoutView
    ? "border-slate-200/80 bg-white/95 shadow-sm backdrop-blur-md"
    : scrolled
      ? "border-slate-200/90 bg-white/95 shadow-sm backdrop-blur-lg"
      : "border-transparent bg-white/75 backdrop-blur-md";

  return (
    <header className={`sticky top-0 z-40 border-b transition-all duration-300 ${headerSurface}`}>
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
        <Link
          to={isAuthLayoutView ? "/dashboard" : "/"}
          onClick={() => setMobileOpen(false)}
          className="shrink-0 no-underline"
        >
          <CareerFitLogo />
        </Link>

        {/* Desktop & Laptop Navigation (1024px+) */}
        <nav className="hidden items-center gap-1 lg:flex" aria-label="Primary Navigation">
          {!isAuthLayoutView ? (
            <>
              {PUBLIC_NAV_ITEMS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleAnchor(item.id)}
                  className="group relative rounded-lg px-3.5 py-2 text-sm font-medium text-slate-600 transition-colors hover:text-slate-950"
                >
                  <span>{item.label}</span>
                  <span
                    aria-hidden="true"
                    className="absolute bottom-1 left-3.5 right-3.5 h-0.5 origin-left scale-x-0 rounded-full bg-gradient-to-r from-blue-600 to-violet-600 transition-transform duration-200 group-hover:scale-x-100"
                  />
                </button>
              ))}
            </>
          ) : (
            <>
              <NavLink
                to="/dashboard"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium no-underline transition ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <LayoutDashboard size={16} strokeWidth={2} />
                <span>Dashboard</span>
              </NavLink>
              <NavLink
                to="/analyze"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium no-underline transition ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <FileSearch size={16} strokeWidth={2} />
                <span>Analyze</span>
              </NavLink>
              <NavLink
                to="/results"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium no-underline transition ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <FileCheck2 size={16} strokeWidth={2} />
                <span>Latest Report</span>
              </NavLink>
              <NavLink
                to="/history"
                className={({ isActive }) =>
                  `inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-sm font-medium no-underline transition ${
                    isActive
                      ? "bg-blue-50 text-blue-700"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`
                }
              >
                <History size={16} strokeWidth={2} />
                <span>History</span>
              </NavLink>
            </>
          )}
        </nav>

        {/* Desktop Actions */}
        <div className="hidden items-center gap-2.5 lg:flex">
          {!isAuthenticated ? (
            <>
              <Link
                to="/login"
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 no-underline transition hover:border-slate-300 hover:bg-slate-50"
              >
                <LogIn size={15} strokeWidth={2} />
                <span>Login</span>
              </Link>
              <Link
                to="/register"
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-sm font-semibold text-white no-underline shadow-sm transition hover:brightness-105"
              >
                <UserPlus size={15} strokeWidth={2} />
                <span>Get Started</span>
              </Link>
            </>
          ) : !isAuthLayoutView ? (
            <Link
              to="/dashboard"
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-sm font-semibold text-white no-underline shadow-sm transition hover:brightness-105"
            >
              <LayoutDashboard size={15} strokeWidth={2} />
              <span>Open Dashboard</span>
            </Link>
          ) : (
            <div className="flex items-center gap-2.5">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700">
                <User size={14} strokeWidth={2} className="text-blue-600" />
                <span>{user?.full_name}</span>
              </span>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm font-semibold text-slate-700 transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-700"
              >
                <LogOut size={15} strokeWidth={2} />
                <span>Logout</span>
              </button>
            </div>
          )}
        </div>

        {/* Tablet & Mobile Menu Button (< 1024px) */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-expanded={mobileOpen}
          aria-label="Toggle navigation menu"
          className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 text-slate-700 transition hover:bg-slate-100 lg:hidden"
        >
          {mobileOpen ? <X size={20} strokeWidth={2} /> : <Menu size={20} strokeWidth={2} />}
        </button>
      </div>

      {/* Collapsible Tablet & Mobile Drawer */}
      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white px-4 py-4 lg:hidden">
          <div className="flex flex-col gap-1.5">
            {!isAuthLayoutView ? (
              <>
                {PUBLIC_NAV_ITEMS.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleAnchor(item.id)}
                    className="min-h-[44px] rounded-xl px-3 py-2.5 text-left text-sm font-medium text-slate-700 transition hover:bg-slate-100"
                  >
                    {item.label}
                  </button>
                ))}
                <div className="mt-2 grid grid-cols-1 gap-2 border-t border-slate-100 pt-3 sm:grid-cols-2">
                  {!isAuthenticated ? (
                    <>
                      <Link
                        to="/login"
                        onClick={() => setMobileOpen(false)}
                        className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 py-2.5 text-sm font-semibold text-slate-700 no-underline"
                      >
                        <LogIn size={15} strokeWidth={2} />
                        <span>Login</span>
                      </Link>
                      <Link
                        to="/register"
                        onClick={() => setMobileOpen(false)}
                        className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 py-2.5 text-sm font-semibold text-white no-underline"
                      >
                        <UserPlus size={15} strokeWidth={2} />
                        <span>Get Started</span>
                      </Link>
                    </>
                  ) : (
                    <Link
                      to="/dashboard"
                      onClick={() => setMobileOpen(false)}
                      className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 py-2.5 text-sm font-semibold text-white no-underline sm:col-span-2"
                    >
                      <LayoutDashboard size={15} strokeWidth={2} />
                      <span>Open Dashboard</span>
                    </Link>
                  )}
                </div>
              </>
            ) : (
              <>
                <div className="mb-1 flex items-center gap-2 rounded-xl bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700">
                  <User size={14} strokeWidth={2} className="text-blue-600" />
                  <span className="truncate">
                    {user?.full_name} ({user?.email})
                  </span>
                </div>
                <Link
                  to="/dashboard"
                  onClick={() => setMobileOpen(false)}
                  className="inline-flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-700 no-underline hover:bg-slate-100"
                >
                  <LayoutDashboard size={16} strokeWidth={2} />
                  <span>Dashboard</span>
                </Link>
                <Link
                  to="/analyze"
                  onClick={() => setMobileOpen(false)}
                  className="inline-flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-700 no-underline hover:bg-slate-100"
                >
                  <FileSearch size={16} strokeWidth={2} />
                  <span>Analyze</span>
                </Link>
                <Link
                  to="/results"
                  onClick={() => setMobileOpen(false)}
                  className="inline-flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-700 no-underline hover:bg-slate-100"
                >
                  <FileCheck2 size={16} strokeWidth={2} />
                  <span>Latest Report</span>
                </Link>
                <Link
                  to="/history"
                  onClick={() => setMobileOpen(false)}
                  className="inline-flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-700 no-underline hover:bg-slate-100"
                >
                  <History size={16} strokeWidth={2} />
                  <span>History</span>
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="mt-2 inline-flex min-h-[44px] items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50 py-2.5 text-sm font-semibold text-rose-700"
                >
                  <LogOut size={15} strokeWidth={2} />
                  <span>Logout</span>
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
