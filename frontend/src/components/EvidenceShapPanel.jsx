import React, { useState } from "react";
import { ChevronDown, ChevronRight, Filter } from "lucide-react";
import { useAnalysisFilters } from "../hooks/useAnalysisFilters";

function MatchClassBadge({ classification }) {
  if (classification === "Exact match") {
    return <span className="badge badge-green">Exact match</span>;
  }
  if (classification === "Equivalent skill") {
    return <span className="badge badge-blue">Equivalent skill</span>;
  }
  if (classification === "Related skill") {
    return <span className="badge badge-blue">Related skill</span>;
  }
  if (classification === "Mentioned but insufficient evidence") {
    return <span className="badge badge-amber">Mentioned · Insufficient evidence</span>;
  }
  if (classification === "Uncertain") {
    return <span className="badge badge-amber">Uncertain</span>;
  }
  return <span className="badge badge-red">Missing (Not found)</span>;
}

export default function EvidenceShapPanel({ requirementMatches = [] }) {
  const {
    classFilter,
    setClassFilter,
    importanceFilter,
    setImportanceFilter,
    evidenceFilter,
    setEvidenceFilter,
    searchQuery,
    setSearchQuery,
    filteredRequirements,
  } = useAnalysisFilters(requirementMatches);

  const [expandedIdx, setExpandedIdx] = useState(0);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
      {/* Filter Bar */}
      <div className="card-subtle" style={{ display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "flex-end" }}>
        <div style={{ flex: "1 1 200px" }}>
          <label className="form-label" htmlFor="ev-search">
            <Filter size={12} style={{ marginRight: "4px" }} />
            Search Requirement or Skill
          </label>
          <input
            id="ev-search"
            type="text"
            className="input"
            placeholder="Filter requirements..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
        </div>

        <div style={{ flex: "1 1 190px" }}>
          <label className="form-label" htmlFor="ev-class-filter">
            Match Classification
          </label>
          <select
            id="ev-class-filter"
            className="select"
            value={classFilter}
            onChange={(e) => setClassFilter(e.target.value)}
          >
            <option value="all">All Classifications ({requirementMatches.length})</option>
            <option value="Exact match">Exact match</option>
            <option value="Equivalent skill">Equivalent skill</option>
            <option value="Related skill">Related skill</option>
            <option value="Mentioned but insufficient evidence">Mentioned but insufficient evidence</option>
            <option value="Uncertain">Uncertain</option>
            <option value="Missing">Missing</option>
          </select>
        </div>

        <div style={{ flex: "0 1 150px" }}>
          <label className="form-label" htmlFor="ev-imp-filter">
            JD Importance
          </label>
          <select
            id="ev-imp-filter"
            className="select"
            value={importanceFilter}
            onChange={(e) => setImportanceFilter(e.target.value)}
          >
            <option value="all">All Levels</option>
            <option value="mandatory">Mandatory</option>
            <option value="preferred">Preferred</option>
            <option value="general">General</option>
          </select>
        </div>

        <div style={{ flex: "1 1 190px" }}>
          <label className="form-label" htmlFor="ev-ctx-filter">
            Evidence Context
          </label>
          <select
            id="ev-ctx-filter"
            className="select"
            value={evidenceFilter}
            onChange={(e) => setEvidenceFilter(e.target.value)}
          >
            <option value="all">All Context Types</option>
            <option value="Demonstrated professional experience">Demonstrated professional experience</option>
            <option value="Demonstrated internship experience">Demonstrated internship experience</option>
            <option value="Demonstrated project experience">Demonstrated project experience</option>
            <option value="Skills-section mention">Skills-section mention</option>
            <option value="Learning or interest">Learning or interest</option>
            <option value="Negated mention">Negated mention</option>
            <option value="Unclear evidence">Unclear evidence</option>
          </select>
        </div>
      </div>

      {/* Expandable Requirement-by-Requirement Evidence Cards */}
      {filteredRequirements.length === 0 ? (
        <p style={{ color: "#64748b", fontSize: "14px" }}>
          No requirement matches correspond to the active filters.
        </p>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
          {filteredRequirements.map((rm, idx) => {
            const isExpanded = expandedIdx === idx;
            const topEvidence = rm.evidence_records?.[0];
            const foundSection = rm.source_section || topEvidence?.section_type || "Not found";

            return (
              <div
                key={`${rm.requirement_text.slice(0, 40)}-${idx}`}
                className="card"
                style={{ padding: "16px" }}
              >
                <button
                  type="button"
                  onClick={() => setExpandedIdx(isExpanded ? -1 : idx)}
                  style={{
                    width: "100%",
                    textAlign: "left",
                    background: "transparent",
                    border: "none",
                    padding: 0,
                    cursor: "pointer",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    gap: "12px",
                  }}
                >
                  <div style={{ display: "flex", gap: "10px", alignItems: "flex-start", flex: 1 }}>
                    {isExpanded ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, fontSize: "14px", color: "#0f172a", marginBottom: "6px" }}>
                        {rm.requirement_text}
                      </div>
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "6px" }}>
                        <MatchClassBadge classification={rm.match_classification} />
                        <span className="badge badge-neutral">{rm.importance_level}</span>
                        <span className="badge badge-neutral">Section: {foundSection}</span>
                        <span className="badge badge-neutral">{rm.evidence_classification}</span>
                      </div>
                      <div style={{ fontSize: "13px", color: "#475569" }}>
                        <strong>Evidence:</strong>{" "}
                        {topEvidence
                          ? `"${topEvidence.sentence_text}"`
                          : "Not found in uploaded resume"}
                      </div>
                      <div style={{ fontSize: "12.5px", color: "#334155", marginTop: "3px" }}>
                        <strong>Decision:</strong> {rm.explanation}
                      </div>
                    </div>
                  </div>
                </button>

                {isExpanded && (
                  <div
                    style={{
                      marginTop: "14px",
                      paddingTop: "14px",
                      borderTop: "1px solid #e2e8f0",
                      display: "flex",
                      flexDirection: "column",
                      gap: "12px",
                    }}
                  >
                    <div className="card-subtle">
                      <div style={{ fontWeight: 600, fontSize: "13px", marginBottom: "8px" }}>
                        Matching Resume Evidence ({rm.evidence_records?.length || 0})
                      </div>
                      {rm.evidence_records && rm.evidence_records.length > 0 ? (
                        <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                          {rm.evidence_records.map((ev, eIdx) => (
                            <div
                              key={eIdx}
                              style={{
                                padding: "10px",
                                backgroundColor: "#ffffff",
                                border: "1px solid #e2e8f0",
                                borderRadius: "8px",
                                fontSize: "13px",
                              }}
                            >
                              <div style={{ display: "flex", flexWrap: "wrap", gap: "6px", marginBottom: "5px" }}>
                                <span className="badge badge-blue">Section: {ev.section_type}</span>
                                <span className="badge badge-neutral">{ev.evidence_classification}</span>
                                {ev.page_number && (
                                  <span className="badge badge-neutral">
                                    Page {ev.page_number} · Sent #{ev.sentence_index + 1}
                                  </span>
                                )}
                              </div>
                              <div style={{ color: "#0f172a" }}>"{ev.sentence_text}"</div>
                              {ev.matched_terms?.length > 0 && (
                                <div style={{ fontSize: "12px", color: "#15803d", marginTop: "4px" }}>
                                  Matched terms: {ev.matched_terms.join(", ")}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p style={{ margin: 0, fontSize: "13px", color: "#64748b" }}>
                          Not found in the uploaded resume. (Absence of text does not confirm the candidate lacks this qualification.)
                        </p>
                      )}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
