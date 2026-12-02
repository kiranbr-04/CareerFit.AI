import React, { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import { FileCheck2, History, Home, LogIn, LogOut, Menu, SearchCheck, UserCheck, X } from "lucide-react";
import { useAnalysis } from "../context/AnalysisContext";

export default function Navbar() {
  const location = useLocation();
  const { user, signIn, register, signOut } = useAnalysis();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authMode, setAuthMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    setSubmitting(true);
    try {
      if (authMode === "register") {
        await register({ name, email, password });
      } else {
        await signIn({ email, password });
      }
      setAuthModalOpen(false);
      setName("");
      setEmail("");
      setPassword("");
    } catch (err) {
      setAuthError(err.message || "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <header className="navbar">
        <div className="navbar-inner">
          <NavLink to="/" className="brand">
            <span className="brand-mark" aria-hidden="true">
              <FileCheck2 size={18} />
            </span>
            <span>CareerFit AI</span>
          </NavLink>

          <button
            type="button"
            className="nav-toggle"
            aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={mobileMenuOpen}
            onClick={() => setMobileMenuOpen((prev) => !prev)}
          >
            {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>

          <nav className={`nav-links${mobileMenuOpen ? " open" : ""}`} aria-label="Primary Navigation">
            <NavLink
              to="/"
              end
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <Home size={16} />
              <span>Home</span>
            </NavLink>
            <NavLink
              to="/analyze"
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <SearchCheck size={16} />
              <span>Resume Analysis</span>
            </NavLink>
            <NavLink
              to="/results"
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <FileCheck2 size={16} />
              <span>Latest Report</span>
            </NavLink>
            <NavLink
              to="/history"
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <History size={16} />
              <span>Analysis History</span>
            </NavLink>

            <div className="nav-account">
              {user?.email ? (
                <>
                  <span className="badge badge-green">
                    <UserCheck size={13} />
                    <span>{user.name}</span>
                  </span>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={signOut}
                    title="Sign out"
                  >
                    <LogOut size={14} />
                    <span>Sign Out</span>
                  </button>
                </>
              ) : (
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setAuthError("");
                    setAuthModalOpen(true);
                    setMobileMenuOpen(false);
                  }}
                >
                  <LogIn size={14} />
                  <span>Sign In</span>
                </button>
              )}
            </div>
          </nav>
        </div>
      </header>

      {authModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="User Account"
          style={{
            position: "fixed",
            inset: 0,
            zIndex: 50,
            backgroundColor: "rgba(15, 23, 42, 0.45)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: "16px",
          }}
        >
          <div className="card" style={{ width: "100%", maxWidth: "420px", position: "relative" }}>
            <button
              type="button"
              onClick={() => setAuthModalOpen(false)}
              aria-label="Close"
              style={{
                position: "absolute",
                top: "14px",
                right: "14px",
                background: "transparent",
                border: "none",
                cursor: "pointer",
                color: "#64748b",
              }}
            >
              <X size={18} />
            </button>

            <h2 style={{ margin: "0 0 6px", fontSize: "19px", fontWeight: 700 }}>
              {authMode === "login" ? "Sign In to CareerFit AI" : "Create Personal Account"}
            </h2>
            <p style={{ margin: "0 0 14px", fontSize: "13px", color: "#475569" }}>
              Save your resumes, job descriptions, and analysis reports under your PostgreSQL user account.
            </p>

            {authError && (
              <div className="alert alert-error" style={{ marginBottom: "12px", fontSize: "13px" }}>
                {authError}
              </div>
            )}

            <form onSubmit={handleAuthSubmit} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              {authMode === "register" && (
                <div>
                  <label className="form-label" htmlFor="auth-name">Full Name</label>
                  <input
                    id="auth-name"
                    type="text"
                    className="input"
                    required
                    minLength={2}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Alex Taylor"
                  />
                </div>
              )}

              <div>
                <label className="form-label" htmlFor="auth-email">Email</label>
                <input
                  id="auth-email"
                  type="email"
                  className="input"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@example.com"
                />
              </div>

              <div>
                <label className="form-label" htmlFor="auth-password">Password</label>
                <input
                  id="auth-password"
                  type="password"
                  className="input"
                  required
                  minLength={authMode === "register" ? 6 : 1}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                />
              </div>

              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting
                  ? "Please wait..."
                  : authMode === "login"
                  ? "Sign In"
                  : "Create Account"}
              </button>
            </form>

            <div style={{ marginTop: "12px", fontSize: "13px", color: "#475569", textAlign: "center" }}>
              {authMode === "login" ? (
                <>
                  Need an account?{" "}
                  <button
                    type="button"
                    onClick={() => {
                      setAuthError("");
                      setAuthMode("register");
                    }}
                    style={{ background: "none", border: "none", color: "#2563eb", fontWeight: 600, cursor: "pointer" }}
                  >
                    Register
                  </button>
                </>
              ) : (
                <>
                  Already have an account?{" "}
                  <button
                    type="button"
                    onClick={() => {
                      setAuthError("");
                      setAuthMode("login");
                    }}
                    style={{ background: "none", border: "none", color: "#2563eb", fontWeight: 600, cursor: "pointer" }}
                  >
                    Sign In
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
