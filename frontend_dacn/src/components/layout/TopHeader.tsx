"use client";

import { usePathname } from "next/navigation";
import { Database, PlayCircle } from "lucide-react";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";

export function TopHeader() {
  const pathname = usePathname();
  const { activeDatasetId, activeExperimentId } = useWorkspaceStore();

  const routeSegment =
    pathname === "/"
      ? "Overview"
      : pathname
          .replace("/", "")
          .split("-")
          .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
          .join(" ");

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-brand-mist/45 bg-white/85 px-8 backdrop-blur-md">
      <div className="flex items-center gap-2 text-xs font-medium text-brand-indigo">
        <span>ClusterLab Platform</span>
        <span>/</span>
        <span className="font-semibold text-brand-navy">{routeSegment}</span>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden items-center gap-2 rounded-full border border-brand-mist/60 bg-brand-canvas px-3 py-1 text-xs text-brand-navy md:flex">
          <Database className="h-3.5 w-3.5 text-brand-indigo" />
          <span className="text-brand-indigo">Dataset:</span>
          <span className="font-semibold">{activeDatasetId ?? "None selected"}</span>
        </div>

        <div className="hidden items-center gap-2 rounded-full border border-brand-mist/60 bg-brand-canvas px-3 py-1 text-xs text-brand-navy lg:flex">
          <PlayCircle className="h-3.5 w-3.5 text-brand-indigo" />
          <span className="text-brand-indigo">Experiment:</span>
          <span className="font-semibold">{activeExperimentId ?? "None selected"}</span>
        </div>

        <div className="flex items-center gap-2 rounded-full border border-brand-mist/60 bg-white px-3 py-1 text-xs font-medium text-brand-navy">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          <span>REST /api/ip-dca</span>
        </div>
      </div>
    </header>
  );
}