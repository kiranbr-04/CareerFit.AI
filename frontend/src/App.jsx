import React from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import { AnalysisProvider } from "./context/AnalysisContext";
import HomePage from "./pages/HomePage";
import ResumeAnalysisPage from "./pages/ResumeAnalysisPage";
import AnalysisResultsPage from "./pages/AnalysisResultsPage";
import AnalysisHistoryPage from "./pages/AnalysisHistoryPage";
import AnalysisDetailsPage from "./pages/AnalysisDetailsPage";
import NotFoundPage from "./pages/NotFoundPage";

export default function App() {
  return (
    <BrowserRouter>
      <AnalysisProvider>
        <div className="app-shell">
          <Navbar />
          <main className="main-container">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/analyze" element={<ResumeAnalysisPage />} />
              <Route path="/results" element={<AnalysisResultsPage />} />
              <Route path="/history" element={<AnalysisHistoryPage />} />
              <Route path="/analyses/:id" element={<AnalysisDetailsPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </main>
          <footer className="footer">
            <div className="footer-inner">
              <span>CareerFit AI – Resume &amp; Job Description Matching Analyzer</span>
              <span>Personal Job-Seeker Tool · Objective, Evidence-Based Matching</span>
            </div>
          </footer>
        </div>
      </AnalysisProvider>
    </BrowserRouter>
  );
}
