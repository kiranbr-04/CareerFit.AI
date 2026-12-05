import React, { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  AlertCircle,
  Briefcase,
  CheckCircle2,
  FileText,
  FileUp,
  Loader2,
  Play,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { analyzeResume, fetchJobDescriptions, fetchResumes } from "../services/api";
import { useAnalysis } from "../context/AnalysisContext";
import { useAuth } from "../hooks/useAuth";

const ALLOWED_EXTENSIONS = [".pdf", ".docx"];
const MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024;

const SAMPLE_JD = `Senior Python & React Full-Stack Engineer

Responsibilities:
- Design and build RESTful backend services using Python and FastAPI.
- Develop responsive web interfaces with React, TypeScript, and CSS.
- Manage relational schemas and queries in PostgreSQL using SQLAlchemy.
- Containerize services with Docker and collaborate via Git and CI/CD pipelines.

Required Qualifications:
- Bachelor's degree in Computer Science or related engineering field.
- 3+ years of software engineering experience building production web applications.
- Proficiency in Python, FastAPI, SQL, PostgreSQL, React, JavaScript, and Git.
- Experience with automated testing (Pytest or Jest) and REST API design.

Preferred Qualifications:
- Experience with NLP libraries such as spaCy, scikit-learn, XGBoost, or Sentence Transformers.
- Familiarity with Docker, Kubernetes, or AWS cloud deployments.
- Strong problem-solving and cross-functional communication skills.`;

const DEFAULT_WEIGHTS = {
  technical_skills: 0.30,
  tools_and_technologies: 0.15,
  education: 0.15,
  experience: 0.20,
  other_requirements: 0.20,
};

const PIPELINE_STAGES = [
  "Parsing resume sections and extracting skills",
  "Evaluating job requirements and experience fit",
  "Generating sentence-level evidence report",
];

export default function ResumeAnalysisPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const prefersReducedMotion = useReducedMotion();
  const errorBannerRef = useRef(null);
  const { setLatestAnalysis } = useAnalysis();
  const { user } = useAuth();

  const [savedResumes, setSavedResumes] = useState([]);
  const [loadingSaved, setLoadingSaved] = useState(true);
  const [resumeMode, setResumeMode] = useState("upload");
  const [selectedResumeId, setSelectedResumeId] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);

  const [savedJds, setSavedJds] = useState([]);
  const [jdMode, setJdMode] = useState("new");
  const [selectedJdId, setSelectedJdId] = useState("");
  const [jobTitle, setJobTitle] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [jobDescription, setJobDescription] = useState("");

  const [showWeights, setShowWeights] = useState(false);
  const [weights, setWeights] = useState(DEFAULT_WEIGHTS);

  const [loading, setLoading] = useState(false);
  const [activeStage, setActiveStage] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoadingSaved(true);
    Promise.all([fetchResumes(), fetchJobDescriptions()])
      .then(([resList, jdList]) => {
        setSavedResumes(resList || []);
        if (resList && resList.length > 0) {
          setSelectedResumeId(resList[0].id);
        }
        setSavedJds(jdList || []);
        if (location.state?.jdId) {
          setJdMode("existing");
          setSelectedJdId(location.state.jdId);
        } else if (jdList && jdList.length > 0) {
          setSelectedJdId(jdList[0].id);
        }
      })
      .catch(() => {})
      .finally(() => setLoadingSaved(false));
  }, [user, location.state]);

  useEffect(() => {
    if (!loading) {
      setActiveStage(0);
      return undefined;
    }
    const timer = setInterval(() => {
      setActiveStage((prev) => (prev < PIPELINE_STAGES.length - 1 ? prev + 1 : prev));
    }, 1200);
    return () => clearInterval(timer);
  }, [loading]);

  const showSubmitError = (msg) => {
    setError(msg);
    requestAnimationFrame(() => {
      errorBannerRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  };

  const validateAndSetFile = (file) => {
    setError("");
    if (!file) return;
    const lowerName = file.name.toLowerCase();
    const validExt = ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext));
    if (!validExt) {
      setSelectedFile(null);
      setError("Unsupported file format. Please select a PDF (.pdf) or Word (.docx) resume.");
      return;
    }
    if (file.size === 0) {
      setSelectedFile(null);
      setError("The selected file is empty.");
      return;
    }
    if (file.size > MAX_FILE_SIZE_BYTES) {
      setSelectedFile(null);
      setError("File exceeds the 5 MB size limit.");
      return;
    }
    setSelectedFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleWeightChange = (key, value) => {
    const num = Math.max(0, Math.min(1, Number(value) || 0));
    setWeights((prev) => ({ ...prev, [key]: num }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (resumeMode === "upload" && !selectedFile) {
      showSubmitError("Please upload a PDF or DOCX resume before analyzing.");
      return;
    }
    if (resumeMode === "existing" && !selectedResumeId) {
      showSubmitError("Please select a previously uploaded resume.");
      return;
    }
    if (jdMode === "new" && jobDescription.trim().length < 30) {
      showSubmitError("Please paste a complete job description (at least 30 characters).");
      return;
    }
    if (jdMode === "existing" && !selectedJdId) {
      showSubmitError("Please select a saved job description.");
      return;
    }

    setLoading(true);
    try {
      const result = await analyzeResume({
        file: resumeMode === "upload" ? selectedFile : null,
        resumeId: resumeMode === "existing" ? selectedResumeId : null,
        jobDescription: jdMode === "new" ? jobDescription : null,
        jobDescriptionId: jdMode === "existing" ? selectedJdId : null,
        jobTitle: jdMode === "new" ? jobTitle : null,
        companyName: jdMode === "new" ? companyName : null,
        weights: showWeights ? weights : null,
      });
      setLatestAnalysis(result);
      navigate(`/analyses/${result.id}`, { state: { analysis: result } });
    } catch (err) {
      showSubmitError(err.message || "Failed to analyze resume and job description.");
    } finally {
      setLoading(false);
    }
  };

  const resumeReady =
    (resumeMode === "upload" && Boolean(selectedFile)) ||
    (resumeMode === "existing" && Boolean(selectedResumeId));
  const jdReady =
    (jdMode === "new" && jobDescription.trim().length >= 30) ||
    (jdMode === "existing" && Boolean(selectedJdId));
  const jdProgressPct = Math.min(100, Math.round((jobDescription.trim().length / 30) * 100));

  const fadeSlide = prefersReducedMotion
    ? {}
    : {
        initial: { opacity: 0, y: 12 },
        animate: { opacity: 1, y: 0 },
        transition: { duration: 0.35 },
      };

  const modeTransition = prefersReducedMotion
    ? {}
    : {
        initial: { opacity: 0, y: 6 },
        animate: { opacity: 1, y: 0 },
        exit: { opacity: 0, y: -6 },
        transition: { duration: 0.2 },
      };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      {/* Animated Header & Step Readiness Pill */}
      <motion.div
        {...fadeSlide}
        className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"
      >
        <div>
          <h1 className="page-title">Resume &amp; Job Description Analysis</h1>
          <p className="page-subtitle">
            Upload your resume (PDF or DOCX) and paste or reuse a target job description. All
            analyses and extracted details are securely saved to your account.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition-colors ${
              resumeReady
                ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                : "border-slate-200 bg-white text-slate-600"
            }`}
          >
            {resumeReady ? (
              <CheckCircle2 size={14} strokeWidth={2} />
            ) : (
              <FileText size={14} strokeWidth={2} />
            )}
            <span>1. Resume {resumeReady ? "Ready" : "Pending"}</span>
          </span>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition-colors ${
              jdReady
                ? "border-emerald-200 bg-emerald-50 text-emerald-700"
                : "border-slate-200 bg-white text-slate-600"
            }`}
          >
            {jdReady ? (
              <CheckCircle2 size={14} strokeWidth={2} />
            ) : (
              <Briefcase size={14} strokeWidth={2} />
            )}
            <span>2. Job Description {jdReady ? "Ready" : "Pending"}</span>
          </span>
        </div>
      </motion.div>

      <div ref={errorBannerRef}>
        <AnimatePresence>
          {error && (
            <motion.div
              key="analysis-error"
              initial={prefersReducedMotion ? false : { opacity: 0, y: -8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={prefersReducedMotion ? false : { opacity: 0, y: -6 }}
              transition={{ duration: 0.2 }}
              className="alert alert-error"
              role="alert"
            >
              <AlertCircle size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
              <span>{error}</span>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
        <div className="grid-2">
          {/* Card 1: Resume Input */}
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.05 }}
            className="card"
            style={{ display: "flex", flexDirection: "column", gap: "14px" }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "10px",
                flexWrap: "wrap",
              }}
            >
              <h2 className="section-title" style={{ margin: 0 }}>
                1. Resume Input
              </h2>
              {loadingSaved ? (
                <span className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400">
                  <Loader2 size={13} className="animate-spin" />
                  <span>Loading saved...</span>
                </span>
              ) : savedResumes.length > 0 && (
                <div style={{ display: "flex", gap: "6px" }}>
                  <button
                    type="button"
                    className={`btn btn-sm min-h-[38px] ${
                      resumeMode === "upload" ? "btn-primary" : "btn-secondary"
                    }`}
                    onClick={() => setResumeMode("upload")}
                  >
                    Upload New
                  </button>
                  <button
                    type="button"
                    className={`btn btn-sm min-h-[38px] ${
                      resumeMode === "existing" ? "btn-primary" : "btn-secondary"
                    }`}
                    onClick={() => setResumeMode("existing")}
                  >
                    Saved ({savedResumes.length})
                  </button>
                </div>
              )}
            </div>

            <AnimatePresence mode="wait">
              {resumeMode === "upload" ? (
                <motion.div
                  key="resume-upload-mode"
                  {...modeTransition}
                  style={{ display: "flex", flexDirection: "column", gap: "12px" }}
                >
                  <motion.label
                    htmlFor="resume-file-input"
                    animate={
                      prefersReducedMotion
                        ? undefined
                        : { scale: dragActive ? 1.015 : 1 }
                    }
                    transition={{ duration: 0.18 }}
                    className={`dropzone${dragActive ? " active" : ""}`}
                    onDragOver={(e) => {
                      e.preventDefault();
                      setDragActive(true);
                    }}
                    onDragLeave={() => setDragActive(false)}
                    onDrop={handleDrop}
                  >
                    <input
                      id="resume-file-input"
                      type="file"
                      accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                      style={{ display: "none" }}
                      onChange={(e) => validateAndSetFile(e.target.files?.[0])}
                    />
                    <motion.div
                      animate={
                        prefersReducedMotion
                          ? undefined
                          : { y: dragActive ? -5 : 0 }
                      }
                      transition={{ duration: 0.2 }}
                      style={{ display: "inline-flex", marginBottom: "8px" }}
                    >
                      <FileUp size={28} color="#2563eb" strokeWidth={2} />
                    </motion.div>
                    <div style={{ fontWeight: 600, color: "#0f172a" }}>
                      {dragActive
                        ? "Release to attach your resume"
                        : "Click to select or drag & drop your resume"}
                    </div>
                    <div style={{ fontSize: "13px", color: "#64748b", marginTop: "4px" }}>
                      Supports single &amp; multi-column PDF (.pdf) and Word (.docx) files up to 5 MB
                    </div>
                  </motion.label>

                  <AnimatePresence>
                    {selectedFile && (
                      <motion.div
                        key={selectedFile.name}
                        initial={prefersReducedMotion ? false : { opacity: 0, y: 8, scale: 0.98 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={prefersReducedMotion ? false : { opacity: 0, y: -6 }}
                        transition={{ duration: 0.22 }}
                        className="alert alert-success"
                        style={{ justifyContent: "space-between", alignItems: "center" }}
                      >
                        <div style={{ display: "flex", alignItems: "flex-start", gap: "10px", minWidth: 0 }}>
                          <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
                          <div style={{ minWidth: 0, overflowWrap: "anywhere" }}>
                            <strong>{selectedFile.name}</strong> (
                            {(selectedFile.size / 1024).toFixed(1)} KB) ready for extraction
                          </div>
                        </div>
                        <button
                          type="button"
                          aria-label="Remove selected file"
                          onClick={() => setSelectedFile(null)}
                          className="rounded-lg p-1 text-emerald-700 transition hover:bg-emerald-100"
                        >
                          <X size={16} strokeWidth={2} />
                        </button>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </motion.div>
              ) : (
                <motion.div key="resume-existing-mode" {...modeTransition}>
                  <label className="form-label" htmlFor="saved-resume-select">
                    Select a previously uploaded resume
                  </label>
                  <select
                    id="saved-resume-select"
                    className="select"
                    value={selectedResumeId}
                    onChange={(e) => setSelectedResumeId(e.target.value)}
                  >
                    {savedResumes.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.file_name} [{r.version_label}] ({r.file_type.toUpperCase()} —{" "}
                        {r.structured_data.technical_skills.length} skills detected)
                      </option>
                    ))}
                  </select>
                </motion.div>
              )}
            </AnimatePresence>

            <div className="card-subtle" style={{ fontSize: "13px", color: "#475569" }}>
              <strong>Privacy &amp; Safety:</strong> Private contact fields are masked, original
              document text is preserved for sentence-level evidence, and records are securely saved
              to your account.
            </div>
          </motion.div>

          {/* Card 2: Job Description Input */}
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.1 }}
            className="card"
            style={{ display: "flex", flexDirection: "column", gap: "14px" }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "10px",
                flexWrap: "wrap",
              }}
            >
              <h2 className="section-title" style={{ margin: 0 }}>
                2. Job Description Input
              </h2>
              <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                {savedJds.length > 0 && (
                  <>
                    <button
                      type="button"
                      className={`btn btn-sm min-h-[38px] ${
                        jdMode === "new" ? "btn-primary" : "btn-secondary"
                      }`}
                      onClick={() => setJdMode("new")}
                    >
                      Paste New
                    </button>
                    <button
                      type="button"
                      className={`btn btn-sm min-h-[38px] ${
                        jdMode === "existing" ? "btn-primary" : "btn-secondary"
                      }`}
                      onClick={() => setJdMode("existing")}
                    >
                      Saved ({savedJds.length})
                    </button>
                  </>
                )}
                {jdMode === "new" && (
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm min-h-[38px]"
                    onClick={() => {
                      setJobTitle("Senior Python & React Full-Stack Engineer");
                      setJobDescription(SAMPLE_JD);
                    }}
                  >
                    Load Sample JD
                  </button>
                )}
              </div>
            </div>

            <AnimatePresence mode="wait">
              {jdMode === "new" ? (
                <motion.div
                  key="jd-new-mode"
                  {...modeTransition}
                  style={{ display: "flex", flexDirection: "column", gap: "14px" }}
                >
                  <div className="grid-2" style={{ gap: "10px" }}>
                    <div>
                      <label className="form-label" htmlFor="job-title-input">
                        Job Title (optional)
                      </label>
                      <input
                        id="job-title-input"
                        type="text"
                        className="input"
                        placeholder="e.g., Backend Python Engineer"
                        value={jobTitle}
                        onChange={(e) => setJobTitle(e.target.value)}
                      />
                    </div>
                    <div>
                      <label className="form-label" htmlFor="company-name-input">
                        Company Name (optional)
                      </label>
                      <input
                        id="company-name-input"
                        type="text"
                        className="input"
                        placeholder="e.g., Acme Corp"
                        value={companyName}
                        onChange={(e) => setCompanyName(e.target.value)}
                      />
                    </div>
                  </div>

                  <div>
                    <label className="form-label" htmlFor="jd-textarea">
                      Paste Full Job Description
                    </label>
                    <textarea
                      id="jd-textarea"
                      className="textarea"
                      placeholder="Paste required skills, preferred qualifications, responsibilities, and experience requirements..."
                      value={jobDescription}
                      onChange={(e) => setJobDescription(e.target.value)}
                    />
                    <div className="mt-2 flex items-center justify-between gap-3">
                      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-100">
                        <motion.div
                          initial={false}
                          animate={{ width: `${jdProgressPct}%` }}
                          transition={{ duration: 0.25 }}
                          className={`h-full rounded-full ${
                            jdProgressPct >= 100 ? "bg-emerald-500" : "bg-blue-500"
                          }`}
                        />
                      </div>
                      <span className="shrink-0 text-xs text-slate-500">
                        {jobDescription.length} chars{" "}
                        {jobDescription.trim().length < 30 ? "(min 30)" : "· Ready"}
                      </span>
                    </div>
                  </div>
                </motion.div>
              ) : (
                <motion.div key="jd-existing-mode" {...modeTransition}>
                  <label className="form-label" htmlFor="saved-jd-select">
                    Select a saved job description
                  </label>
                  <select
                    id="saved-jd-select"
                    className="select"
                    value={selectedJdId}
                    onChange={(e) => setSelectedJdId(e.target.value)}
                  >
                    {savedJds.map((jd) => (
                      <option key={jd.id} value={jd.id}>
                        {jd.title}
                        {jd.company_name ? ` — ${jd.company_name}` : ""} (
                        {new Date(jd.created_at).toLocaleDateString()})
                      </option>
                    ))}
                  </select>
                </motion.div>
              )}
            </AnimatePresence>
          </motion.div>
        </div>

        {/* Animated Scoring Weight Accordion */}
        <motion.div
          initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.14 }}
          className="card"
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 600 }}>
              <SlidersHorizontal size={17} color="#2563eb" strokeWidth={2} />
              <span>Scoring Weight Configuration</span>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm min-h-[38px]"
              onClick={() => setShowWeights((v) => !v)}
            >
              {showWeights ? "Hide Weights" : "Customize Weights"}
            </button>
          </div>

          <AnimatePresence initial={false}>
            {showWeights && (
              <motion.div
                key="weights-panel"
                initial={prefersReducedMotion ? false : { opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={prefersReducedMotion ? false : { opacity: 0, height: 0 }}
                transition={{ duration: 0.25, ease: "easeInOut" }}
                style={{ overflow: "hidden" }}
              >
                <div style={{ marginTop: "16px" }}>
                  <p style={{ margin: "0 0 12px", fontSize: "13px", color: "#475569" }}>
                    Adjust the relative emphasis of each matching category (weights are normalized
                    automatically to sum to 100%).
                  </p>
                  <div className="grid-3">
                    {Object.entries(weights).map(([key, val]) => (
                      <div key={key} className="card-subtle">
                        <div className="mb-1.5 flex items-center justify-between gap-2">
                          <label
                            className="form-label"
                            htmlFor={`w-${key}`}
                            style={{ margin: 0, textTransform: "capitalize" }}
                          >
                            {key.replaceAll("_", " ")}
                          </label>
                          <span className="text-xs font-semibold text-blue-700">
                            {Math.round(val * 100)}%
                          </span>
                        </div>
                        <input
                          id={`w-${key}`}
                          type="number"
                          step="0.05"
                          min="0"
                          max="1"
                          className="input"
                          value={val}
                          onChange={(e) => handleWeightChange(key, e.target.value)}
                        />
                      </div>
                    ))}
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>

        {/* Submit Action Bar */}
        <div className="flex flex-col-reverse items-stretch justify-between gap-3 sm:flex-row sm:items-center">
          <div className="min-w-0 text-xs font-medium text-slate-500">
            {error ? (
              <span className="inline-flex items-center gap-1.5 text-rose-600">
                <AlertCircle size={14} strokeWidth={2} className="shrink-0" />
                <span>{error}</span>
              </span>
            ) : (
              <span>
                {resumeReady && jdReady
                  ? "Inputs ready. Click Analyze Resume & JD to generate your match report."
                  : "Attach a resume and provide a target job description to continue."}
              </span>
            )}
          </div>

          <motion.button
            type="submit"
            disabled={loading}
            whileHover={prefersReducedMotion || loading ? undefined : { scale: 1.015 }}
            whileTap={prefersReducedMotion || loading ? undefined : { scale: 0.985 }}
            className={`inline-flex min-h-[46px] min-w-[230px] items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600 px-6 py-3 text-sm font-semibold text-white shadow-glass transition hover:brightness-105 ${
              loading ? "cursor-wait opacity-95" : "cursor-pointer"
            }`}
          >
            {loading ? (
              <>
                <Loader2 size={17} className="animate-spin shrink-0" />
                <span>Analyzing Match...</span>
              </>
            ) : (
              <>
                <Play size={17} strokeWidth={2} className="shrink-0" />
                <span>Analyze Resume &amp; JD</span>
              </>
            )}
          </motion.button>
        </div>

        {/* Live Animated Pipeline Progress Panel Below Submit (No Button Jump) */}
        <AnimatePresence>
          {loading && (
            <motion.div
              key="analysis-loading-progress"
              initial={prefersReducedMotion ? false : { opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={prefersReducedMotion ? false : { opacity: 0, y: -6 }}
              transition={{ duration: 0.22 }}
              className="rounded-2xl border border-blue-200 bg-gradient-to-r from-blue-50 via-white to-violet-50 p-5 shadow-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2.5 text-sm font-bold text-slate-900">
                  <Loader2 size={18} className="animate-spin text-blue-600" />
                  <span>Running Compatibility Analysis...</span>
                </div>
                <span className="text-xs font-semibold text-blue-700">
                  Stage {activeStage + 1} of {PIPELINE_STAGES.length} ·{" "}
                  {[30, 62, 86][activeStage] ?? 86}%
                </span>
              </div>

              <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-200/80">
                <motion.div
                  initial={{ width: "18%" }}
                  animate={{
                    width: `${[30, 62, 86][activeStage] ?? 86}%`,
                  }}
                  transition={{ duration: 0.5, ease: "easeOut" }}
                  className="h-full animate-pulse rounded-full bg-gradient-to-r from-blue-600 via-indigo-600 to-violet-600"
                />
              </div>

              <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
                {PIPELINE_STAGES.map((stageLabel, idx) => {
                  const completed = idx < activeStage;
                  const current = idx === activeStage;
                  return (
                    <div
                      key={stageLabel}
                      className={`flex items-center gap-2 rounded-xl border px-3 py-2 text-xs transition-colors ${
                        current
                          ? "border-blue-300 bg-white font-semibold text-blue-800 shadow-sm"
                          : completed
                            ? "border-emerald-200 bg-emerald-50/70 text-emerald-800"
                            : "border-slate-200/70 bg-white/60 text-slate-500"
                      }`}
                    >
                      {completed ? (
                        <CheckCircle2 size={14} className="shrink-0 text-emerald-600" />
                      ) : current ? (
                        <Loader2 size={14} className="shrink-0 animate-spin text-blue-600" />
                      ) : (
                        <span className="h-2 w-2 shrink-0 rounded-full bg-slate-300" />
                      )}
                      <span>{stageLabel}</span>
                    </div>
                  );
                })}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </form>
    </div>
  );
}
