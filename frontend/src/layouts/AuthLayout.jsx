import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import CareerFitLogo from "../components/CareerFitLogo";

export default function AuthLayout({ children }) {
  return (
    <div className="flex min-h-[100dvh] flex-col overflow-x-hidden bg-gradient-to-br from-slate-50 via-white to-blue-50/40 text-slate-900">
      <header className="border-b border-slate-200/70 bg-white/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
          <Link to="/" className="no-underline">
            <CareerFitLogo />
          </Link>

          <Link
            to="/"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 no-underline transition hover:bg-slate-50 sm:text-sm"
          >
            <ArrowLeft size={15} strokeWidth={2} />
            <span>Back to Home</span>
          </Link>
        </div>
      </header>

      <main className="flex flex-1 items-center justify-center px-3 py-6 sm:px-6 sm:py-10">
        <div className="w-full max-w-md">{children}</div>
      </main>
    </div>
  );
}
