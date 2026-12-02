import React, { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  CheckCircle2,
  FileUp,
  Loader2,
  Play,
  SlidersHorizontal,
} from "lucide-react";
import { analyzeResume, fetchJobDescriptions, fetchResumes } from "../services/api";
import { useAnalysis } from "../context/AnalysisContext";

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

export default function ResumeAnalysisPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setLatestAnalysis, user } = useAnalysis();

  const [savedResumes, setSavedResumes] = useState([]);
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
  const [error, setError] = useState("");

  useEffect(() => {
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
      .catch(() => {});
  }, [user, location.state]);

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
      setError("Please upload a PDF or DOCX resume before analyzing.");
      return;
    }
    if (resumeMode === "existing" && !selectedResumeId) {
      setError("Please select a previously uploaded resume.");
      return;
    }
    if (jdMode === "new" && jobDescription.trim().length < 30) {
      setError("Please paste a complete job description (at least 30 characters).");
      return;
    }
    if (jdMode === "existing" && !selectedJdId) {
      setError("Please select a saved job description.");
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
      setError(err.message || "Failed to analyze resume and job description.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Resume &amp; Job Description Analysis</h1>
          <p className="page-subtitle">
            Upload your resume (PDF or DOCX) and paste or reuse a target job description. All analyses
            and extracted details are stored in PostgreSQL.
          </p>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          <AlertCircle size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
        <div className="grid-2">
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
              <h2 className="section-title" style={{ margin: 0 }}>
                1. Resume Input
              </h2>
              {savedResumes.length > 0 && (
                <div style={{ display: "flex", gap: "6px" }}>
                  <button
                    type="button"
                    className={`btn btn-sm ${resumeMode === "upload" ? "btn-primary" : "btn-secondary"}`}
                    onClick={() => setResumeMode("upload")}
                  >
                    Upload New
                  </button>
                  <button
                    type="button"
                    className={`btn btn-sm ${resumeMode === "existing" ? "btn-primary" : "btn-secondary"}`}
                    onClick={() => setResumeMode("existing")}
                  >
                    Saved ({savedResumes.length})
                  </button>
                </div>
              )}
            </div>

            {resumeMode === "upload" ? (
              <>
                <label
                  htmlFor="resume-file-input"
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
                  <FileUp size={28} color="#2563eb" style={{ marginBottom: "8px" }} />
                  <div style={{ fontWeight: 600, color: "#0f172a" }}>
                    Click to select or drag &amp; drop your resume
                  </div>
                  <div style={{ fontSize: "13px", color: "#64748b", marginTop: "4px" }}>
                    Supports single &amp; multi-column PDF (.pdf) and Word (.docx) files up to 5 MB
                  </div>
                </label>

                {selectedFile && (
                  <div className="alert alert-success">
                    <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
                    <div>
                      <strong>{selectedFile.name}</strong> (
                      {(selectedFile.size / 1024).toFixed(1)} KB) ready for extraction
                    </div>
                  </div>
                )}
              </>
            ) : (
              <div>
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
              </div>
            )}

            <div className="card-subtle" style={{ fontSize: "13px", color: "#475569" }}>
              <strong>Privacy &amp; Safety:</strong> Private contact fields are masked, original
              document text is preserved for sentence-level evidence, and records are saved to PostgreSQL.
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
              <h2 className="section-title" style={{ margin: 0 }}>
                2. Job Description Input
              </h2>
              <div style={{ display: "flex", gap: "6px", flexWrap: "wrap" }}>
                {savedJds.length > 0 && (
                  <>
                    <button
                      type="button"
                      className={`btn btn-sm ${jdMode === "new" ? "btn-primary" : "btn-secondary"}`}
                      onClick={() => setJdMode("new")}
                    >
                      Paste New
                    </button>
                    <button
                      type="button"
                      className={`btn btn-sm ${jdMode === "existing" ? "btn-primary" : "btn-secondary"}`}
                      onClick={() => setJdMode("existing")}
                    >
                      Saved ({savedJds.length})
                    </button>
                  </>
                )}
                {jdMode === "new" && (
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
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

            {jdMode === "new" ? (
              <>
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
                  <div style={{ fontSize: "12px", color: "#64748b", marginTop: "4px" }}>
                    {jobDescription.length} characters
                  </div>
                </div>
              </>
            ) : (
              <div>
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
              </div>
            )}
          </div>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 600 }}>
              <SlidersHorizontal size={17} color="#2563eb" />
              <span>Scoring Weight Configuration</span>
            </div>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setShowWeights((v) => !v)}
            >
              {showWeights ? "Hide Weights" : "Customize Weights"}
            </button>
          </div>

          {showWeights && (
            <div style={{ marginTop: "16px" }}>
              <p style={{ margin: "0 0 12px", fontSize: "13px", color: "#475569" }}>
                Adjust the relative emphasis of each matching category (weights are normalized
                automatically to sum to 100%).
              </p>
              <div className="grid-3">
                {Object.entries(weights).map(([key, val]) => (
                  <div key={key} className="card-subtle">
                    <label className="form-label" htmlFor={`w-${key}`} style={{ textTransform: "capitalize" }}>
                      {key.replaceAll("_", " ")}
                    </label>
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
          )}
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: "12px" }}>
          <button type="submit" className="btn btn-success" disabled={loading} style={{ minWidth: "220px" }}>
            {loading ? (
              <>
                <Loader2 size={17} />
                <span>Analyzing Match...</span>
              </>
            ) : (
              <>
                <Play size={17} />
                <span>Analyze Resume &amp; JD</span>
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
