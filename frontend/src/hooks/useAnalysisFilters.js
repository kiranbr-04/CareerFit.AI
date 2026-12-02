import { useMemo, useState } from "react";

export function useAnalysisFilters(requirementMatches = []) {
  const [classFilter, setClassFilter] = useState("all");
  const [importanceFilter, setImportanceFilter] = useState("all");
  const [evidenceFilter, setEvidenceFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");

  const filteredRequirements = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return requirementMatches.filter((rm) => {
      if (classFilter !== "all" && rm.match_classification !== classFilter) {
        return false;
      }
      if (importanceFilter !== "all" && rm.importance_level !== importanceFilter) {
        return false;
      }
      if (evidenceFilter !== "all" && rm.evidence_classification !== evidenceFilter) {
        return false;
      }
      if (q) {
        const hay = `${rm.requirement_text} ${rm.explanation} ${(rm.matched_skills || []).join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [requirementMatches, classFilter, importanceFilter, evidenceFilter, searchQuery]);

  return {
    classFilter,
    setClassFilter,
    importanceFilter,
    setImportanceFilter,
    evidenceFilter,
    setEvidenceFilter,
    searchQuery,
    setSearchQuery,
    filteredRequirements,
  };
}
