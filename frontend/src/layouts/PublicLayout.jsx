import React from "react";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";

export default function PublicLayout({ children, showFooter = false }) {
  return (
    <div className="flex min-h-screen flex-col overflow-x-hidden bg-white text-slate-900">
      <Navbar variant="public" />
      <main className="flex-1">{children}</main>
      {showFooter && <Footer />}
    </div>
  );
}
