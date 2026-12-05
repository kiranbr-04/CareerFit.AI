import React from "react";
import Navbar from "../components/Navbar";

export default function DashboardLayout({ children }) {
  return (
    <div className="flex min-h-screen flex-col overflow-x-hidden bg-slate-50/50 text-slate-900">
      <Navbar variant="authenticated" />
      <main className="main-container flex-1">{children}</main>
    </div>
  );
}
