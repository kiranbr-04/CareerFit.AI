import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import CareerFitLogo from "./CareerFitLogo";

export default function Footer() {
  const location = useLocation();
  const navigate = useNavigate();

  const handleSectionNav = (sectionId) => {
    if (location.pathname !== "/") {
      navigate(`/#${sectionId}`);
      return;
    }
    const target = document.getElementById(sectionId);
    if (target) {
      target.scrollIntoView({ behavior: "smooth" });
    }
  };

  return (
    <footer className="border-t border-slate-200 bg-slate-50/90">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 sm:grid-cols-2 lg:grid-cols-12">
          {/* Brand Column */}
          <div className="lg:col-span-5">
            <Link to="/" className="inline-flex no-underline">
              <CareerFitLogo size="sm" />
            </Link>
            <p className="mt-3 text-sm font-semibold text-slate-800">
              CareerFit – Smarter Career Decisions.
            </p>
            <p className="mt-1.5 max-w-sm text-sm leading-relaxed text-slate-600">
              Evidence-grounded resume evaluation, skill alignment insights, and structured career-fit analysis.
            </p>
          </div>

          {/* Platform Links */}
          <div className="lg:col-span-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900">
              Platform
            </h3>
            <ul className="mt-3.5 space-y-2.5 text-sm">
              <li>
                <Link
                  to="/analyze"
                  className="font-medium text-slate-600 no-underline transition hover:text-blue-600"
                >
                  Resume Analysis
                </Link>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => handleSectionNav("matching-demo")}
                  className="bg-transparent p-0 text-left font-medium text-slate-600 transition hover:text-blue-600"
                >
                  Job Matching
                </button>
              </li>
              <li>
                <button
                  type="button"
                  onClick={() => handleSectionNav("skills-gap")}
                  className="bg-transparent p-0 text-left font-medium text-slate-600 transition hover:text-blue-600"
                >
                  Skill Gap Analysis
                </button>
              </li>
            </ul>
          </div>

          {/* Company Links */}
          <div className="lg:col-span-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900">
              Company
            </h3>
            <ul className="mt-3.5 space-y-2.5 text-sm">
              <li>
                <button
                  type="button"
                  onClick={() => handleSectionNav("about")}
                  className="bg-transparent p-0 text-left font-medium text-slate-600 transition hover:text-blue-600"
                >
                  About
                </button>
              </li>
              <li>
                <Link
                  to="/contact"
                  className="font-medium text-slate-600 no-underline transition hover:text-blue-600"
                >
                  Contact
                </Link>
              </li>
            </ul>
          </div>

          {/* Legal Links */}
          <div className="lg:col-span-2">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-900">
              Legal
            </h3>
            <ul className="mt-3.5 space-y-2.5 text-sm">
              <li>
                <Link
                  to="/privacy"
                  className="font-medium text-slate-600 no-underline transition hover:text-blue-600"
                >
                  Privacy Policy
                </Link>
              </li>
              <li>
                <Link
                  to="/terms"
                  className="font-medium text-slate-600 no-underline transition hover:text-blue-600"
                >
                  Terms of Service
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 border-t border-slate-200 pt-6 text-xs text-slate-500">
          &copy; {new Date().getFullYear()} CareerFit. All rights reserved.
        </div>
      </div>
    </footer>
  );
}
