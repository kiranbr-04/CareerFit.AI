import React, { useState } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowUpRight, CheckCircle2, Info, Target } from "lucide-react";

const MATCHED_DEMO_SKILLS = [
  {
    name: "Python",
    context: "Verified in project & backend work experience (Demonstration example).",
  },
  {
    name: "MySQL",
    context: "Schema design and relational query optimization referenced (Demonstration example).",
  },
  {
    name: "HTML",
    context: "Semantic markup and accessible layout implementation (Demonstration example).",
  },
  {
    name: "REST APIs",
    context: "JSON endpoint design, validation, and status handling (Demonstration example).",
  },
];

const IMPROVE_DEMO_SKILLS = [
  {
    name: "Docker",
    context: "Requested in job requirements; absent from sample resume sections.",
  },
  {
    name: "Cloud Deployment",
    context: "Target role mentions production hosting and environment configuration.",
  },
  {
    name: "Automated Testing",
    context: "Adding unit or integration test evidence strengthens readiness clarity.",
  },
];

export default function InteractiveSkillsSection() {
  const prefersReducedMotion = useReducedMotion();
  const [filter, setFilter] = useState("all");
  const [selectedSkill, setSelectedSkill] = useState(MATCHED_DEMO_SKILLS[0]);

  const showMatched = filter === "all" || filter === "matched";
  const showImprove = filter === "all" || filter === "improve";

  return (
    <section
      id="skills-gap"
      className="border-t border-slate-100 bg-gradient-to-b from-white via-blue-50/35 to-white py-16 sm:py-20 lg:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-violet-200 bg-violet-50 px-3 py-1 text-xs font-bold uppercase tracking-wider text-violet-700">
              Example Skill Comparison
            </span>
            <h2 className="font-display mt-3 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl lg:text-4xl">
              Understand Your Skills. Identify What&apos;s Missing.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
              Interactive example comparing demonstrated resume competencies against missing
              target qualifications. Actual results are generated only after you upload your resume.
            </p>
          </div>

          {/* Interactive Filter Controls */}
          <div
            className="flex flex-wrap gap-2"
            role="group"
            aria-label="Filter demonstration skills"
          >
            {[
              { id: "all", label: "All Example Skills (7)" },
              { id: "matched", label: "Matched (4)" },
              { id: "improve", label: "To Improve (3)" },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setFilter(tab.id)}
                className={`min-h-[44px] rounded-xl px-4 py-2 text-xs font-semibold transition sm:text-sm ${
                  filter === tab.id
                    ? "bg-blue-600 text-white shadow-sm"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {/* Example Coverage Progress Indicator */}
        <div className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-semibold sm:text-sm">
            <span className="text-slate-700">
              Example Role Skill Coverage (4 of 7 demonstration items aligned)
            </span>
            <span className="text-blue-700">57% Example Coverage</span>
          </div>
          <div className="mt-3 h-3 w-full overflow-hidden rounded-full bg-slate-100">
            <motion.div
              initial={{ width: prefersReducedMotion ? "57%" : "0%" }}
              whileInView={{ width: "57%" }}
              viewport={{ once: true, amount: 0.4 }}
              transition={{ duration: 0.75, ease: "easeOut" }}
              className="h-full rounded-full bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600"
            />
          </div>
        </div>

        {/* Skill Groups Grid */}
        <div
          className={`mt-6 grid grid-cols-1 gap-6 ${
            showMatched && showImprove ? "lg:grid-cols-2" : "lg:grid-cols-1"
          }`}
        >
          {showMatched && (
            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.35 }}
              className="rounded-2xl border border-emerald-200/80 bg-white p-6 shadow-sm"
            >
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                    <CheckCircle2 size={18} strokeWidth={2} />
                  </span>
                  <div>
                    <h3 className="text-base font-bold text-slate-900">Matched Skills</h3>
                    <p className="text-xs text-slate-500">Example demonstrated proficiencies</p>
                  </div>
                </div>
                <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                  4 Items
                </span>
              </div>

              <div className="mt-5 flex flex-wrap gap-2.5">
                {MATCHED_DEMO_SKILLS.map((skill, idx) => {
                  const isActive = selectedSkill?.name === skill.name;
                  return (
                    <motion.button
                      key={skill.name}
                      type="button"
                      onClick={() => setSelectedSkill(skill)}
                      initial={prefersReducedMotion ? false : { opacity: 0, y: 8 }}
                      whileInView={{ opacity: 1, y: 0 }}
                      viewport={{ once: true, amount: 0.2 }}
                      transition={{ duration: 0.25, delay: idx * 0.05 }}
                      className={`inline-flex min-h-[42px] items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-semibold transition ${
                        isActive
                          ? "border-emerald-500 bg-emerald-50 text-emerald-800 shadow-sm"
                          : "border-slate-200 bg-slate-50/80 text-slate-800 hover:border-emerald-300 hover:bg-emerald-50/50"
                      }`}
                    >
                      <CheckCircle2 size={15} strokeWidth={2} className="text-emerald-600" />
                      <span>{skill.name}</span>
                    </motion.button>
                  );
                })}
              </div>
            </motion.div>
          )}

          {showImprove && (
            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.35, delay: 0.06 }}
              className="rounded-2xl border border-violet-200/80 bg-white p-6 shadow-sm"
            >
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-2.5">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-50 text-violet-600">
                    <Target size={18} strokeWidth={2} />
                  </span>
                  <div>
                    <h3 className="text-base font-bold text-slate-900">Skills to Improve</h3>
                    <p className="text-xs text-slate-500">Example target-role growth priorities</p>
                  </div>
                </div>
                <span className="rounded-full bg-violet-50 px-2.5 py-1 text-xs font-semibold text-violet-700">
                  3 Items
                </span>
              </div>

              <div className="mt-5 flex flex-wrap gap-2.5">
                {IMPROVE_DEMO_SKILLS.map((skill, idx) => {
                  const isActive = selectedSkill?.name === skill.name;
                  return (
                    <motion.button
                      key={skill.name}
                      type="button"
                      onClick={() => setSelectedSkill(skill)}
                      initial={prefersReducedMotion ? false : { opacity: 0, y: 8 }}
                      whileInView={{ opacity: 1, y: 0 }}
                      viewport={{ once: true, amount: 0.2 }}
                      transition={{ duration: 0.25, delay: idx * 0.05 }}
                      className={`inline-flex min-h-[42px] items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-semibold transition ${
                        isActive
                          ? "border-violet-500 bg-violet-50 text-violet-800 shadow-sm"
                          : "border-slate-200 bg-slate-50/80 text-slate-800 hover:border-violet-300 hover:bg-violet-50/50"
                      }`}
                    >
                      <ArrowUpRight size={15} strokeWidth={2} className="text-violet-600" />
                      <span>{skill.name}</span>
                    </motion.button>
                  );
                })}
              </div>
            </motion.div>
          )}
        </div>

        {/* Interactive Detail Note */}
        {selectedSkill && (
          <div className="mt-5 flex items-start gap-3 rounded-2xl border border-slate-200 bg-slate-50/80 px-4 py-3.5 text-xs text-slate-700 sm:text-sm">
            <Info size={17} strokeWidth={2} className="mt-0.5 shrink-0 text-blue-600" />
            <div>
              <span className="font-bold text-slate-900">{selectedSkill.name}: </span>
              <span>{selectedSkill.context}</span>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
