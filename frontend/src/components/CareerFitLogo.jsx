import React from "react";

/**
 * Custom CareerFit brand emblem combining a structured resume page silhouette
 * with an upward career-alignment arc.
 */
export default function CareerFitLogo({ size = "md", showTagline = false }) {
  const boxClasses =
    size === "sm"
      ? "h-8 w-8 rounded-lg"
      : "h-9 w-9 rounded-xl";
  const svgSize = size === "sm" ? 17 : 19;

  return (
    <span className="inline-flex items-center gap-2.5">
      <span
        className={`flex shrink-0 items-center justify-center bg-gradient-to-br from-blue-600 via-indigo-600 to-violet-600 text-white shadow-sm ${boxClasses}`}
      >
        <svg
          width={svgSize}
          height={svgSize}
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M7 3.75h6.75L18.25 8.25V19a1.75 1.75 0 0 1-1.75 1.75H7A1.75 1.75 0 0 1 5.25 19V5.5A1.75 1.75 0 0 1 7 3.75Z"
            stroke="currentColor"
            strokeWidth="1.9"
            strokeLinejoin="round"
          />
          <path
            d="M13.5 4v4.5H18"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M8.5 15.25 11.1 12.65l1.95 1.85 2.7-3.05"
            stroke="#A5F3FC"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
      <span className="flex flex-col leading-none">
        <span className="font-display text-base font-bold tracking-tight text-slate-900 sm:text-lg">
          Career<span className="text-blue-600">Fit</span>
        </span>
        {showTagline && (
          <span className="mt-0.5 text-[11px] font-medium text-slate-500">
            Smarter Career Decisions
          </span>
        )}
      </span>
    </span>
  );
}
