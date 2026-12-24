"use client";

import React from "react";
import Link from "next/link";
import {
  Activity,
  Archive,
  ArrowRight,
  BarChart3,
  BookOpen,
  Database,
  GitCompare,
  Play,
  Sliders,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { Card } from "@/components/ui/Card";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";
import { useDatasetList } from "@/features/datasets/hooks/useDatasets";
import { useExperimentList } from "@/features/experiments/hooks/useExperiments";

export default function DashboardOverviewPage() {
  const { activeDatasetId, activePreprocessingRunId, activeExperimentId } =
    useWorkspaceStore();

  const { data: datasetsRes } = useDatasetList({ page: 1, page_size: 5 });
  const { data: experimentsRes } = useExperimentList({ page: 1, page_size: 5 });

  const totalDatasets = datasetsRes?.pagination?.total_items ?? datasetsRes?.data?.length ?? 0;
  const totalExperiments = experimentsRes?.pagination?.total_items ?? experimentsRes?.data?.length ?? 0;

  const pipelineSteps = [
    {
      step: "01",
      title: "Datasets & Benchmarks",
      desc: "Import built-in benchmarks (Iris, Wine, Cancer, Yeast), load CSVs from URL, or upload custom datasets.",
      href: "/datasets",
      icon: Database,
      uc: "Benchmark Data",
    },
    {
      step: "02",
      title: "Preprocessing",
      desc: "Handle missing values, outliers, encoding, and Min-Max scaling.",
      href: "/preprocessing",
      icon: Sliders,
      uc: "Pipeline",
    },
    {
      step: "03",
      title: "Core Algorithm Experiments",
      desc: "Run IP-DCA, Classic K-Means, MW-K-Means, and GK-RDCA with solver diagnostics and convergence histories.",
      href: "/experiments",
      icon: Play,
      uc: "4 Core Models",
    },
    {
      step: "04",
      title: "Unified Model Comparison",
      desc: "Compare all 4 algorithms side-by-side or run the full benchmark suite across built-in datasets.",
      href: "/comparison",
      icon: GitCompare,
      uc: "Benchmark Suite",
    },
    {
      step: "05",
      title: "Evaluation",
      desc: "Compute Silhouette, Davies-Bouldin, ARI, Accuracy, Precision, Recall, and F1.",
      href: "/evaluation",
      icon: BarChart3,
      uc: "Metrics",
    },
    {
      step: "06",
      title: "Sensitivity & Stability",
      desc: "Sweep algorithm-specific hyperparameters (t, beta, theta, sigma, rho, tau) and assess multi-seed stability.",
      href: "/sensitivity",
      icon: Activity,
      uc: "Analysis",
    },
    {
      step: "07",
      title: "Artifacts & Exports",
      desc: "Manage generated labels, centers, convergence curves, comparison CSVs, and charts.",
      href: "/artifacts",
      icon: Archive,
      uc: "Outputs",
    },
  ];

  return (
    <div className="space-y-8">
      <PageHeader
        title="Clustering Algorithm Research Workbench"
        description="Unified benchmarking, evaluation, sensitivity analysis, and visualization platform for IP-DCA, K-Means, MW-K-Means, and GK-RDCA."
        badge="Research Suite v2.0"
      />

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="space-y-1">
          <span className="text-xs font-medium text-brand-indigo">Registered Datasets</span>
          <p className="font-mono text-2xl font-bold text-brand-navy">{totalDatasets}</p>
          <p className="font-mono text-[11px] text-brand-indigo">
            Active: {activeDatasetId ?? "None"}
          </p>
        </Card>

        <Card className="space-y-1">
          <span className="text-xs font-medium text-brand-indigo">Preprocessing Context</span>
          <p className="font-mono text-2xl font-bold text-brand-navy">
            {activePreprocessingRunId ?? "Raw"}
          </p>
          <p className="text-[11px] text-brand-indigo">
            {activePreprocessingRunId ? "Transformed matrix active" : "Using raw dataset features"}
          </p>
        </Card>

        <Card className="space-y-1">
          <span className="text-xs font-medium text-brand-indigo">Model Experiments</span>
          <p className="font-mono text-2xl font-bold text-brand-navy">{totalExperiments}</p>
          <p className="font-mono text-[11px] text-brand-indigo">
            Active: {activeExperimentId ?? "None"}
          </p>
        </Card>
      </div>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-brand-navy">
            Research Workflow
          </h2>
          <Link
            href="/algorithms"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-indigo hover:text-brand-navy"
          >
            <BookOpen className="h-3.5 w-3.5" />
            <span>View Core Algorithm Specifications</span>
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          {pipelineSteps.map((item) => {
            const Icon = item.icon;
            return (
              <Link key={item.step} href={item.href} className="group block">
                <Card className="flex h-full flex-col justify-between transition-all group-hover:border-brand-indigo group-hover:shadow-md">
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="rounded-md bg-brand-canvas px-2.5 py-1 font-mono text-xs font-bold text-brand-navy">
                        {item.step}
                      </span>
                      <span className="font-mono text-[11px] text-brand-indigo">
                        {item.uc}
                      </span>
                    </div>

                    <div className="flex items-center gap-2.5">
                      <Icon className="h-5 w-5 text-brand-indigo group-hover:text-brand-navy" />
                      <h3 className="text-sm font-bold text-brand-navy">
                        {item.title}
                      </h3>
                    </div>

                    <p className="text-xs leading-relaxed text-brand-navy/75">
                      {item.desc}
                    </p>
                  </div>

                  <div className="mt-4 flex items-center gap-1 text-xs font-semibold text-brand-indigo group-hover:text-brand-navy">
                    <span>Open Module</span>
                    <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-1" />
                  </div>
                </Card>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}
