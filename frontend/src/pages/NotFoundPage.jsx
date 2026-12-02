import React from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, FileQuestion, SearchCheck } from "lucide-react";

export default function NotFoundPage() {
  return (
    <div className="card" style={{ textAlign: "center", padding: "56px 24px", maxWidth: "620px", margin: "24px auto" }}>
      <div style={{ display: "inline-flex", padding: "14px", borderRadius: "999px", backgroundColor: "#eff6ff", marginBottom: "14px" }}>
        <FileQuestion size={34} color="#2563eb" />
      </div>
      <div className="badge badge-blue" style={{ marginBottom: "10px" }}>404 · Page Not Found</div>
      <h1 style={{ margin: "0 0 10px", fontSize: "26px", fontWeight: 700, color: "#0f172a" }}>
        Route Not Found
      </h1>
      <p style={{ margin: "0 0 24px", fontSize: "15px", color: "#475569", lineHeight: 1.6 }}>
        The page you requested does not exist. Use the navigation bar or return to one of the main
        analyzer pages below.
      </p>
      <div style={{ display: "flex", justifyContent: "center", gap: "12px", flexWrap: "wrap" }}>
        <Link to="/" className="btn btn-primary">
          <ArrowLeft size={16} />
          <span>Back to Home</span>
        </Link>
        <Link to="/analyze" className="btn btn-secondary">
          <SearchCheck size={16} />
          <span>Go to Resume Analysis</span>
        </Link>
      </div>
    </div>
  );
}
