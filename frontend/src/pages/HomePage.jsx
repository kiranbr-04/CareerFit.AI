import React, { useEffect } from "react";
import { Link, useLocation } from "react-router-dom";
import { motion, useReducedMotion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  BriefcaseBusiness,
  CheckCircle2,
  Compass,
  FileSearch,
  FileText,
  FileUp,
  GitCompare,
  Layers,
  Target,
  TrendingUp,
} from "lucide-react";
import PublicLayout from "../layouts/PublicLayout";
import CareerMatch3D from "../components/CareerMatch3D";
import CareerMatchingDemoSection from "../components/CareerMatchingDemoSection";
import InteractiveSkillsSection from "../components/InteractiveSkillsSection";

const FEATURES = [
  {
    icon: FileText,
    title: "Resume Analysis",
    description:
      "Understand your resume content, skills, education and experience.",
    accent: "from-blue-600 to-blue-700",
    glow: "bg-blue-50 text-blue-600 group-hover:bg-blue-600 group-hover:text-white",
  },
  {
    icon: GitCompare,
    title: "Job Description Matching",
    description:
      "Compare your resume with a target job description and understand the compatibility.",
    accent: "from-indigo-600 to-violet-600",
    glow: "bg-indigo-50 text-indigo-600 group-hover:bg-indigo-600 group-hover:text-white",
  },
  {
    icon: Target,
    title: "Skill Gap Identification",
    description:
      "Discover important skills mentioned in job descriptions that are missing from your resume.",
    accent: "from-cyan-600 to-blue-600",
    glow: "bg-cyan-50 text-cyan-700 group-hover:bg-cyan-600 group-hover:text-white",
  },
  {
    icon: TrendingUp,
    title: "Career Insights",
    description:
      "Get understandable insights to help you identify areas for professional improvement.",
    accent: "from-violet-600 to-purple-600",
    glow: "bg-violet-50 text-violet-600 group-hover:bg-violet-600 group-hover:text-white",
  },
];

const STEPS = [
  {
    step: "01",
    icon: FileUp,
    title: "01 – Upload Your Resume",
    description: "Upload your existing resume in PDF or DOCX format.",
    accent: "from-blue-600 to-indigo-600",
  },
  {
    step: "02",
    icon: BriefcaseBusiness,
    title: "02 – Add Your Target Job",
    description:
      "Provide a job description to compare your profile against the required qualifications.",
    accent: "from-indigo-600 to-violet-600",
  },
  {
    step: "03",
    icon: BarChart3,
    title: "03 – Understand Your Match",
    description:
      "Review matching skills, missing keywords, qualifications and improvement suggestions.",
    accent: "from-violet-600 to-blue-600",
  },
];

const ABOUT_PILLARS = [
  {
    icon: FileSearch,
    title: "Evidence-Grounded Analysis",
    description:
      "Every requirement evaluation points directly back to the exact phrases detected in your uploaded resume.",
  },
  {
    icon: Layers,
    title: "Clear Skill Distinctions",
    description:
      "Exact skills, equivalent competencies, and missing job criteria are separated clearly rather than merged.",
  },
  {
    icon: Compass,
    title: "Focused Career Clarity",
    description:
      "Built to help candidates evaluate real job descriptions objectively and prioritize practical skill growth.",
  },
];

export default function HomePage() {
  const prefersReducedMotion = useReducedMotion();
  const location = useLocation();

  useEffect(() => {
    if (!location.hash) return;
    const id = location.hash.replace("#", "");
    const el = document.getElementById(id);
    if (el) {
      el.scrollIntoView({ behavior: prefersReducedMotion ? "auto" : "smooth" });
    }
  }, [location.hash, prefersReducedMotion]);

  const scrollToHowItWorks = () => {
    const el = document.getElementById("how-it-works");
    if (el) {
      el.scrollIntoView({ behavior: prefersReducedMotion ? "auto" : "smooth" });
    }
  };

  return (
    <PublicLayout showFooter>
      {/* 1. Split Hero Section */}
      <section
        id="home"
        className="relative overflow-hidden bg-gradient-to-b from-blue-50/60 via-white to-white"
      >
        <div
          className="pointer-events-none absolute -top-24 left-1/4 h-72 w-72 rounded-full bg-blue-100/70 blur-3xl"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute right-0 top-16 h-72 w-72 rounded-full bg-violet-100/65 blur-3xl"
          aria-hidden="true"
        />

        <div className="relative mx-auto max-w-7xl px-4 pb-14 pt-10 sm:px-6 sm:pb-20 sm:pt-14 lg:px-8 lg:pb-24 lg:pt-20">
          <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-12 lg:gap-12">
            {/* Left Copy */}
            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
              className="lg:col-span-6"
            >
              <div className="mb-4 inline-flex max-w-full items-center gap-2 rounded-full border border-blue-200/80 bg-blue-50/90 px-3.5 py-1.5 text-xs font-bold uppercase tracking-wider text-blue-700">
                <Compass size={14} strokeWidth={2} className="shrink-0" />
                <span>SMARTER CAREER DECISIONS</span>
              </div>

              <h1 className="font-display text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl lg:text-5xl lg:leading-[1.12]">
                Find the Career That{" "}
                <span className="gradient-text">Fits Your Skills.</span>
              </h1>

              <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-600 sm:mt-5 sm:text-base lg:text-lg">
                Understand your strengths, analyze job requirements, discover skill gaps, and make
                smarter career decisions with CareerFit.
              </p>

              <div className="mt-7 flex flex-col gap-3 sm:mt-8 sm:flex-row sm:items-center">
                <Link
                  to="/analyze"
                  className="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-6 py-3 text-sm font-semibold text-white no-underline shadow-glass transition hover:brightness-105"
                >
                  <FileSearch size={17} strokeWidth={2} />
                  <span>Analyze My Resume</span>
                  <ArrowRight size={16} strokeWidth={2} />
                </Link>
                <button
                  type="button"
                  onClick={scrollToHowItWorks}
                  className="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-xl border border-slate-300 bg-white px-6 py-3 text-sm font-semibold text-slate-700 transition hover:border-blue-300 hover:bg-blue-50/40"
                >
                  <span>Explore How It Works</span>
                </button>
              </div>

              <p className="mt-6 flex items-center gap-2 text-xs font-medium text-slate-500 sm:text-sm">
                <CheckCircle2 size={16} strokeWidth={2} className="shrink-0 text-blue-600" />
                <span>Built to help you understand your career potential.</span>
              </p>
            </motion.div>

            {/* Right Interactive 3D Career Visualization */}
            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, scale: 0.97 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: 0.08 }}
              className="lg:col-span-6"
            >
              <CareerMatch3D />
            </motion.div>
          </div>
        </div>
      </section>

      {/* 2. Animated Career Matching Section */}
      <CareerMatchingDemoSection />

      {/* 3. Features Section */}
      <section id="features" className="py-16 sm:py-20 lg:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.4 }}
            className="mx-auto max-w-2xl text-center"
          >
            <span className="text-xs font-bold uppercase tracking-wider text-blue-600">
              Platform Capabilities
            </span>
            <h2 className="font-display mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl lg:text-4xl">
              Everything You Need to Move Forward.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
              Purpose-built career analysis tools that help you inspect qualifications clearly and
              prepare intentionally for your target roles.
            </p>
          </motion.div>

          <div className="mt-10 grid grid-cols-1 gap-5 sm:mt-12 sm:grid-cols-2 lg:grid-cols-4 lg:gap-6">
            {FEATURES.map((feat, idx) => {
              const Icon = feat.icon;
              return (
                <motion.div
                  key={feat.title}
                  initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{ duration: 0.35, delay: idx * 0.06 }}
                  className="group flex h-full flex-col rounded-2xl border border-slate-200/90 bg-white p-6 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-blue-200 hover:shadow-md"
                >
                  <div
                    className={`mb-5 flex h-12 w-12 shrink-0 items-center justify-center rounded-xl transition-colors duration-200 ${feat.glow}`}
                  >
                    <Icon size={22} strokeWidth={2} />
                  </div>
                  <h3 className="text-base font-bold text-slate-900">{feat.title}</h3>
                  <p className="mt-2.5 flex-1 text-sm leading-relaxed text-slate-600">
                    {feat.description}
                  </p>
                </motion.div>
              );
            })}
          </div>
        </div>
      </section>

      {/* 4. How It Works Section */}
      <section
        id="how-it-works"
        className="border-t border-slate-100 bg-slate-50/70 py-16 sm:py-20 lg:py-24"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.4 }}
            className="mx-auto max-w-2xl text-center"
          >
            <span className="text-xs font-bold uppercase tracking-wider text-violet-600">
              How It Works
            </span>
            <h2 className="font-display mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl lg:text-4xl">
              Your Career Analysis in Three Simple Steps.
            </h2>
          </motion.div>

          <div className="relative mt-10 sm:mt-14">
            {/* Desktop Horizontal Connector Track + Animated Fill */}
            <div
              className="pointer-events-none absolute left-[16.66%] right-[16.66%] top-11 hidden h-0.5 bg-slate-200 md:block"
              aria-hidden="true"
            >
              <motion.div
                initial={{ width: prefersReducedMotion ? "100%" : "0%" }}
                whileInView={{ width: "100%" }}
                viewport={{ once: true, amount: 0.35 }}
                transition={{ duration: 0.9, ease: "easeOut" }}
                className="h-full bg-gradient-to-r from-blue-600 via-indigo-500 to-violet-600"
              />
            </div>

            <div className="grid grid-cols-1 gap-6 md:grid-cols-3 md:gap-8">
              {STEPS.map((item, idx) => {
                const Icon = item.icon;
                return (
                  <motion.div
                    key={item.step}
                    initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true, amount: 0.2 }}
                    transition={{ duration: 0.35, delay: idx * 0.08 }}
                    className="relative flex flex-col items-start rounded-2xl border border-slate-200/90 bg-white p-6 shadow-sm md:items-center md:text-center"
                  >
                    <div
                      className={`relative z-10 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br ${item.accent} text-white shadow-sm`}
                    >
                      <Icon size={24} strokeWidth={2} />
                    </div>
                    <span className="mt-4 inline-flex rounded-full border border-blue-100 bg-blue-50 px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider text-blue-700">
                      Step {item.step}
                    </span>
                    <h3 className="mt-2.5 text-lg font-bold text-slate-900">{item.title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">
                      {item.description}
                    </p>
                  </motion.div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* 5. Interactive Skills Visualization */}
      <InteractiveSkillsSection />

      {/* 6. About CareerFit Principles */}
      <section id="about" className="border-t border-slate-100 bg-white py-14 sm:py-18">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-8 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-4">
              <span className="text-xs font-bold uppercase tracking-wider text-blue-600">
                About CareerFit
              </span>
              <h2 className="font-display mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                Transparent Career Alignment Without Guesswork.
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
                CareerFit is built for candidates who want clear, grounded explanations of how their
                resumes align with actual role requirements.
              </p>
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 lg:col-span-8">
              {ABOUT_PILLARS.map((pillar) => {
                const Icon = pillar.icon;
                return (
                  <div
                    key={pillar.title}
                    className="rounded-2xl border border-slate-200 bg-slate-50/70 p-5"
                  >
                    <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-white text-blue-600 shadow-sm">
                      <Icon size={18} strokeWidth={2} />
                    </div>
                    <h3 className="text-sm font-bold text-slate-900">{pillar.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-600 sm:text-sm">
                      {pillar.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* 7. Final Call-to-Action Section */}
      <section className="pb-16 pt-4 sm:pb-20 lg:pb-24">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600 px-6 py-12 text-white shadow-glass sm:px-10 sm:py-14 lg:px-14">
            <div
              className="pointer-events-none absolute -right-12 -top-12 h-56 w-56 rounded-full bg-cyan-300/20 blur-3xl"
              aria-hidden="true"
            />
            <div className="relative grid grid-cols-1 items-center gap-8 lg:grid-cols-12">
              <div className="lg:col-span-8">
                <h2 className="font-display text-2xl font-bold tracking-tight sm:text-3xl lg:text-4xl">
                  Your Next Career Move Starts Here.
                </h2>
                <p className="mt-3 max-w-2xl text-sm leading-relaxed text-blue-100 sm:text-base">
                  Stop guessing where you stand. Understand your skills, evaluate your opportunities
                  and plan your next step.
                </p>
                <div className="mt-7">
                  <Link
                    to="/analyze"
                    className="inline-flex min-h-[46px] items-center justify-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-bold text-blue-700 no-underline shadow-sm transition hover:bg-blue-50"
                  >
                    <span>Start Your Career Analysis</span>
                    <ArrowRight size={16} strokeWidth={2} />
                  </Link>
                </div>
              </div>

              {/* Floating Career Summary Preview Visual */}
              <div className="animate-float-slow lg:col-span-4">
                <div className="rounded-2xl border border-white/25 bg-white/10 p-5 backdrop-blur-md">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/20 text-white">
                      <TrendingUp size={20} strokeWidth={2} />
                    </div>
                    <div>
                      <div className="text-xs font-semibold uppercase tracking-wider text-blue-100">
                        Career Readiness
                      </div>
                      <div className="text-sm font-bold text-white">
                        Resume · Skills · Role Fit
                      </div>
                    </div>
                  </div>
                  <div className="mt-4 space-y-2 text-xs text-blue-50">
                    <div className="flex items-center justify-between rounded-lg bg-white/10 px-3 py-2">
                      <span>Resume Parsing</span>
                      <span className="font-semibold text-white">PDF / DOCX</span>
                    </div>
                    <div className="flex items-center justify-between rounded-lg bg-white/10 px-3 py-2">
                      <span>Requirement Mapping</span>
                      <span className="font-semibold text-white">Evidence-Backed</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
