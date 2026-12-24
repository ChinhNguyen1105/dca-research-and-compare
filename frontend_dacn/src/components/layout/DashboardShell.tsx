"use client";

import React from "react";
import { cn } from "@/lib/utils";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";
import { Sidebar } from "./Sidebar";
import { TopHeader } from "./TopHeader";

export function DashboardShell({ children }: { children: React.ReactNode }) {
  const sidebarCollapsed = useWorkspaceStore((s) => s.sidebarCollapsed);

  return (
    <div className="min-h-screen bg-brand-canvas text-brand-navy">
      <Sidebar />
      <div
        className={cn(
          "transition-all duration-200",
          sidebarCollapsed ? "pl-20" : "pl-64"
        )}
      >
        <TopHeader />
        <main className="mx-auto max-w-7xl p-8">{children}</main>
      </div>
    </div>
  );
}