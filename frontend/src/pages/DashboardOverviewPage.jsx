import React from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  Bell,
  Briefcase,
  CheckCircle2,
  FileCheck2,
  FileSearch,
  FileText,
  History,
  Lock,
  LogOut,
  ShieldCheck,
  User,
} from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { useAnalysis } from "../context/AnalysisContext";

export default function DashboardOverviewPage() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { history, resumes, jobDescriptions, historyLoading } = useAnalysis();

  const recentAnalyses = Array.isArray(history) ? history.slice(0, 4) : [];
  const latestScore =
    recentAnalyses.length > 0 && typeof recentAnalyses[0].overall_score === "number"
      ? `${Math.round(recentAnalyses[0].overall_score)}%`
      : "—";

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="space-y-6 sm:space-y-8">
      {/* Section 1: Account & Security Overview */}
      <section
        aria-labelledby="dashboard-account-heading"
        className="rounded-2xl border border-slate-200 bg-white/95 p-5 shadow-sm sm:p-7"
      >
        <div className="flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-start gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 to-violet-600 text-white shadow-sm">
              <User size={22} strokeWidth={2} />
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
                  <ShieldCheck size={13} strokeWidth={2} />
                  Authenticated Session
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                  <CheckCircle2 size={13} strokeWidth={2} />
                  Active Account
                </span>
              </div>
              <h1
                id="dashboard-account-heading"
                className="mt-2 break-words text-xl font-bold tracking-tight text-slate-900 sm:text-2xl"
              >
                Welcome back, {user?.full_name || "Workspace Member"}
              </h1>
              <p className="mt-1 break-all text-sm text-slate-600">
                {user?.email}
                {user?.phone_number ? ` · ${user.phone_number}` : ""}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-medium text-slate-700">
              <Lock size={14} strokeWidth={2} className="text-blue-600" />
              <span>HttpOnly JWT Cookie Active</span>
            </div>
            <Link
              to="/analyze"
              className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700"
            >
              <FileSearch size={16} strokeWidth={2} />
              <span>New Analysis</span>
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
            >
              <LogOut size={16} strokeWidth={2} />
              <span>Sign Out</span>
            </button>
          </div>
        </div>
      </section>

      {/* Section 2: Workspace Metrics & Quick Actions */}
      <section aria-labelledby="dashboard-metrics-heading" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2
              id="dashboard-metrics-heading"
              className="text-base font-bold text-slate-900 sm:text-lg"
            >
              Workspace Summary &amp; Quick Actions
            </h2>
            <p className="text-sm text-slate-600">
              Your private resume library, target job descriptions, and fit evaluations.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Saved Resumes
              </span>
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
                <FileText size={18} strokeWidth={2} />
              </span>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">
              {historyLoading ? "…" : resumes.length}
            </div>
            <Link
              to="/analyze"
              className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-700"
            >
              <span>Upload or select resume</span>
              <ArrowRight size={13} strokeWidth={2} />
            </Link>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Job Descriptions
              </span>
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-violet-50 text-violet-600">
                <Briefcase size={18} strokeWidth={2} />
              </span>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">
              {historyLoading ? "…" : jobDescriptions.length}
            </div>
            <Link
              to="/history"
              className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-violet-600 hover:text-violet-700"
            >
              <span>Manage saved roles</span>
              <ArrowRight size={13} strokeWidth={2} />
            </Link>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Completed Analyses
              </span>
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-50 text-emerald-600">
                <FileCheck2 size={18} strokeWidth={2} />
              </span>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">
              {historyLoading ? "…" : history.length}
            </div>
            <Link
              to="/results"
              className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 hover:text-emerald-800"
            >
              <span>View latest breakdown</span>
              <ArrowRight size={13} strokeWidth={2} />
            </Link>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Latest Fit Score
              </span>
              <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
                <CheckCircle2 size={18} strokeWidth={2} />
              </span>
            </div>
            <div className="mt-3 text-2xl font-bold text-slate-900">{latestScore}</div>
            <Link
              to="/history"
              className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:text-indigo-700"
            >
              <span>Compare evaluations</span>
              <ArrowRight size={13} strokeWidth={2} />
            </Link>
          </div>
        </div>
      </section>

      {/* Section 3: Recent Compatibility Analyses & Notifications */}
      <section
        aria-labelledby="dashboard-activity-heading"
        className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 text-slate-700">
              <History size={18} strokeWidth={2} />
            </div>
            <div>
              <h2 id="dashboard-activity-heading" className="text-base font-bold text-slate-900 sm:text-lg">
                Recent Compatibility Analyses
              </h2>
              <p className="text-xs text-slate-500 sm:text-sm">
                Direct access to your latest evidence-grounded match reports.
              </p>
            </div>
          </div>

          <Link
            to="/history"
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 sm:text-sm"
          >
            <span>Open Full History</span>
            <ArrowRight size={14} strokeWidth={2} />
          </Link>
        </div>

        {historyLoading ? (
          <div className="py-8 text-center text-sm text-slate-500">
            Loading your recent analyses...
          </div>
        ) : recentAnalyses.length === 0 ? (
          <div className="mt-4 flex flex-col items-start justify-between gap-4 rounded-xl border border-dashed border-slate-200 bg-slate-50/70 p-5 sm:flex-row sm:items-center">
            <div className="flex items-start gap-3">
              <Bell size={18} strokeWidth={2} className="mt-0.5 shrink-0 text-blue-600" />
              <div>
                <p className="text-sm font-semibold text-slate-900">
                  No compatibility analyses recorded yet
                </p>
                <p className="mt-1 text-sm text-slate-600">
                  Upload a PDF/DOCX resume and paste a target job description to generate your first evidence-backed report.
                </p>
              </div>
            </div>
            <Link
              to="/analyze"
              className="inline-flex min-h-[44px] shrink-0 items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-700"
            >
              <span>Run First Analysis</span>
              <ArrowRight size={15} strokeWidth={2} />
            </Link>
          </div>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
            {recentAnalyses.map((item) => (
              <Link
                key={item.id}
                to={`/analyses/${item.id}`}
                className="flex flex-col justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/60 p-4 transition hover:border-blue-300 hover:bg-blue-50/30"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold text-slate-900">
                      {item.job_title || "Target Role Evaluation"}
                    </div>
                    <div className="mt-1 truncate text-xs text-slate-500">
                      {item.resume_filename || "Uploaded Resume"}
                    </div>
                  </div>
                  <span className="shrink-0 rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-xs font-bold text-blue-700">
                    {typeof item.overall_score === "number"
                      ? `${Math.round(item.overall_score)}% Match`
                      : "Completed"}
                  </span>
                </div>
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span>
                    {item.created_at
                      ? new Date(item.created_at).toLocaleDateString()
                      : "Saved report"}
                  </span>
                  <span className="inline-flex items-center gap-1 font-semibold text-blue-600">
                    Inspect Report <ArrowRight size={12} strokeWidth={2} />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
