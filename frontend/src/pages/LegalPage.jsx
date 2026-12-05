import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import PublicLayout from "../layouts/PublicLayout";

const CONTENT = {
  privacy: {
    title: "Privacy Policy",
    body: "CareerFit encrypts user passwords with Argon2id, issues HttpOnly JWT session cookies, masks sensitive contact fields during automated resume parsing, and scopes all saved resumes, job descriptions, and compatibility analyses strictly to the authenticated account owner.",
  },
  terms: {
    title: "Terms of Service",
    body: "By creating a CareerFit account, you confirm that uploaded resumes and job descriptions belong to your personal career-evaluation workflow. Compatibility percentages and requirement evidence breakdowns are analytical decision aids and do not guarantee hiring outcomes.",
  },
  contact: {
    title: "Contact & Platform Support",
    body: "Password reset, saved history management, and report exports are built directly into your CareerFit workspace. Create an account or sign in to run a resume analysis, review evidence breakdowns, or manage stored records anytime.",
  },
};

export default function LegalPage({ type = "privacy" }) {
  const page = CONTENT[type] || CONTENT.privacy;

  return (
    <PublicLayout>
      <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <h1 className="font-display text-2xl font-bold text-slate-900">{page.title}</h1>
          <p className="mt-4 text-sm leading-relaxed text-slate-600 sm:text-base">{page.body}</p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 no-underline transition hover:bg-slate-50"
            >
              <ArrowLeft size={15} strokeWidth={2} />
              <span>Back to Home</span>
            </Link>
            <Link
              to="/analyze"
              className="inline-flex items-center rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-4 py-2 text-sm font-semibold text-white no-underline transition hover:brightness-105"
            >
              Start Resume Analysis
            </Link>
          </div>
        </div>
      </div>
    </PublicLayout>
  );
}
