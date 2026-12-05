import React, { useEffect, useRef, useState } from "react";
import { motion, useInView, useReducedMotion } from "framer-motion";
import {
  AlertCircle,
  Briefcase,
  CheckCircle2,
  FileText,
  Lightbulb,
} from "lucide-react";

const PROGRESS_METRICS = [
  { label: "Overall Skill Alignment", target: 84, color: "from-blue-600 to-indigo-600" },
  { label: "Core Technical Stack", target: 88, color: "from-indigo-600 to-violet-600" },
  { label: "Cloud & Tooling Readiness", target: 62, color: "from-cyan-500 to-blue-600" },
];

const DEMO_MATCHED_SKILLS = ["Python", "SQL", "REST APIs", "FastAPI", "Git"];
const DEMO_MISSING_SKILLS = ["Docker", "Kubernetes", "CI/CD Pipelines"];

export default function CareerMatchingDemoSection() {
  const prefersReducedMotion = useReducedMotion();
  const containerRef = useRef(null);
  const isInView = useInView(containerRef, { once: true, amount: 0.2 });
  const [score, setScore] = useState(prefersReducedMotion ? 84 : 0);

  useEffect(() => {
    if (!isInView) return undefined;
    if (prefersReducedMotion) {
      setScore(84);
      return undefined;
    }
    let raf = 0;
    const duration = 950;
    const start = performance.now();
    const tick = (now) => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - (1 - progress) ** 3;
      setScore(Math.round(84 * eased));
      if (progress < 1) {
        raf = requestAnimationFrame(tick);
      }
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [isInView, prefersReducedMotion]);

  return (
    <section
      id="matching-demo"
      ref={containerRef}
      className="border-t border-slate-100 bg-gradient-to-b from-blue-50/45 via-slate-50/40 to-white py-16 sm:py-20 lg:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <motion.div
          initial={prefersReducedMotion ? false : { opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.2 }}
          transition={{ duration: 0.45 }}
          className="mx-auto max-w-2xl text-center"
        >
          <span className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-bold uppercase tracking-wider text-blue-700">
            Sample Demonstration Data
          </span>
          <h2 className="font-display mt-3 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl lg:text-4xl">
            Know How Well Your Skills Match Your Goals.
          </h2>
          <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
            Below is an illustrative demonstration preview showing how CareerFit compares a sample
            resume against target job requirements before you analyze your own documents.
          </p>
        </motion.div>

        <div className="mt-10 grid grid-cols-1 gap-6 lg:mt-14 lg:grid-cols-12">
          {/* Left Side: Resume Upload Preview & Target Job Description */}
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, x: -14 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.45 }}
            className="flex flex-col gap-5 lg:col-span-5"
          >
            {/* Sample Resume Upload Preview */}
            <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-slate-100 pb-3.5">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
                    <FileText size={20} strokeWidth={2} />
                  </div>
                  <div className="min-w-0">
                    <div className="truncate text-sm font-bold text-slate-900">
                      sample_candidate_resume.pdf
                    </div>
                    <div className="text-xs text-slate-500">
                      Demonstration Resume Preview · Parsed Sections
                    </div>
                  </div>
                </div>
                <span className="shrink-0 rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 text-[11px] font-semibold text-blue-700">
                  Demo File
                </span>
              </div>

              <div className="mt-4 space-y-2.5 text-xs text-slate-600 sm:text-sm">
                <div className="rounded-xl bg-slate-50 px-3.5 py-2.5">
                  <span className="font-semibold text-slate-800">Experience:</span> 2+ years
                  developing RESTful backend services in Python &amp; SQL.
                </div>
                <div className="rounded-xl bg-slate-50 px-3.5 py-2.5">
                  <span className="font-semibold text-slate-800">Education:</span> B.S. in
                  Computer Science
                </div>
              </div>
            </div>

            {/* Sample Target Job Description */}
            <div className="flex-1 rounded-2xl border border-slate-200/90 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between gap-3 border-b border-slate-100 pb-3.5">
                <div className="flex min-w-0 items-center gap-3">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-50 text-violet-600">
                    <Briefcase size={20} strokeWidth={2} />
                  </div>
                  <div className="min-w-0">
                    <div className="truncate text-sm font-bold text-slate-900">
                      Backend Platform Engineer
                    </div>
                    <div className="text-xs text-slate-500">Target Job Description (Example)</div>
                  </div>
                </div>
                <span className="shrink-0 rounded-full border border-violet-200 bg-violet-50 px-2.5 py-0.5 text-[11px] font-semibold text-violet-700">
                  Demo Role
                </span>
              </div>

              <ul className="mt-4 space-y-2.5 text-xs text-slate-600 sm:text-sm">
                <li className="flex items-start gap-2">
                  <CheckCircle2 size={15} strokeWidth={2} className="mt-0.5 shrink-0 text-emerald-600" />
                  <span>Build and optimize Python &amp; FastAPI microservices with SQL databases.</span>
                </li>
                <li className="flex items-start gap-2">
                  <CheckCircle2 size={15} strokeWidth={2} className="mt-0.5 shrink-0 text-emerald-600" />
                  <span>Design well-documented REST APIs integrated with version-controlled workflows.</span>
                </li>
                <li className="flex items-start gap-2">
                  <AlertCircle size={15} strokeWidth={2} className="mt-0.5 shrink-0 text-amber-600" />
                  <span>Package services using Docker, Kubernetes, and automated CI/CD pipelines.</span>
                </li>
              </ul>
            </div>
          </motion.div>

          {/* Right Side: Animated Match Breakdown */}
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, x: 14 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.45, delay: 0.06 }}
            className="rounded-2xl border border-blue-100 bg-white p-5 shadow-glass sm:p-7 lg:col-span-7"
          >
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-100 pb-5">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-blue-600">
                  Illustrative Match Result
                </span>
                <h3 className="mt-1 text-lg font-bold text-slate-900 sm:text-xl">
                  Sample Compatibility Summary
                </h3>
              </div>

              <div className="flex items-center gap-3 rounded-2xl border border-blue-100 bg-gradient-to-br from-blue-50 to-violet-50 px-4 py-2.5">
                <div className="font-display text-2xl font-extrabold text-blue-700 sm:text-3xl">
                  {score}%
                </div>
                <div className="text-xs leading-tight text-slate-600">
                  <div className="font-semibold text-slate-900">Example Match</div>
                  <div>Not live data</div>
                </div>
              </div>
            </div>

            {/* Animated Progress Bars */}
            <div className="mt-5 space-y-4">
              {PROGRESS_METRICS.map((metric, idx) => (
                <div key={metric.label}>
                  <div className="mb-1.5 flex items-center justify-between text-xs font-semibold sm:text-sm">
                    <span className="text-slate-700">{metric.label}</span>
                    <span className="text-slate-900">{metric.target}%</span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <motion.div
                      initial={{ width: prefersReducedMotion ? `${metric.target}%` : "0%" }}
                      whileInView={{ width: `${metric.target}%` }}
                      viewport={{ once: true, amount: 0.3 }}
                      transition={{ duration: 0.8, delay: idx * 0.1, ease: "easeOut" }}
                      className={`h-full rounded-full bg-gradient-to-r ${metric.color}`}
                    />
                  </div>
                </div>
              ))}
            </div>

            {/* Sequentially Appearing Matched & Missing Skill Tags */}
            <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="rounded-xl border border-emerald-100 bg-emerald-50/50 p-4">
                <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-emerald-800">
                  <CheckCircle2 size={14} strokeWidth={2} />
                  <span>Matched Skills (Sample)</span>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {DEMO_MATCHED_SKILLS.map((skill, idx) => (
                    <motion.span
                      key={skill}
                      initial={prefersReducedMotion ? false : { opacity: 0, scale: 0.9 }}
                      whileInView={{ opacity: 1, scale: 1 }}
                      viewport={{ once: true, amount: 0.3 }}
                      transition={{ duration: 0.25, delay: 0.1 + idx * 0.06 }}
                      className="inline-flex items-center rounded-full border border-emerald-200 bg-white px-2.5 py-1 text-xs font-semibold text-emerald-700"
                    >
                      {skill}
                    </motion.span>
                  ))}
                </div>
              </div>

              <div className="rounded-xl border border-amber-100 bg-amber-50/50 p-4">
                <div className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-800">
                  <AlertCircle size={14} strokeWidth={2} />
                  <span>Missing Skills (Sample)</span>
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {DEMO_MISSING_SKILLS.map((skill, idx) => (
                    <motion.span
                      key={skill}
                      initial={prefersReducedMotion ? false : { opacity: 0, scale: 0.9 }}
                      whileInView={{ opacity: 1, scale: 1 }}
                      viewport={{ once: true, amount: 0.3 }}
                      transition={{ duration: 0.25, delay: 0.25 + idx * 0.06 }}
                      className="inline-flex items-center rounded-full border border-amber-200 bg-white px-2.5 py-1 text-xs font-semibold text-amber-800"
                    >
                      {skill}
                    </motion.span>
                  ))}
                </div>
              </div>
            </div>

            {/* Sample Improvement Suggestions */}
            <div className="mt-5 flex items-start gap-3 rounded-xl border border-blue-100 bg-blue-50/60 p-4 text-xs text-slate-700 sm:text-sm">
              <Lightbulb size={18} strokeWidth={2} className="mt-0.5 shrink-0 text-blue-600" />
              <div>
                <span className="font-bold text-slate-900">Sample Improvement Suggestion: </span>
                Document containerization hands-on work with Docker and note automated CI/CD
                testing steps in project descriptions to close core infrastructure gaps.
              </div>
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
