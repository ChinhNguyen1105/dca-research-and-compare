"use client";

import React, { useState } from "react";
import { BookOpen, Cpu, FunctionSquare, ListOrdered, Sliders } from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { Card } from "@/components/ui/Card";
import {
  useAlgorithmDocumentation,
  useAlgorithmList,
  useAlgorithmObjective,
  useAlgorithmParameters,
  useAlgorithmUpdateProcess,
} from "../hooks/useAlgorithmDocs";
import { AlgorithmParameterSpec, AlgorithmSummary } from "../types/algorithm.types";

const FALLBACK_ALGORITHMS: AlgorithmSummary[] = [
  { algorithm_code: "IP_DCA", name: "Improved Proximal Difference-of-Convex Algorithm", category: "PARTITIONAL_CLUSTERING", description: "Penalized MSSC with k-means++ starts and simplex/ball projections." },
  { algorithm_code: "KMEANS", name: "K-Means", category: "PARTITIONAL_CLUSTERING", description: "Classical Lloyd K-Means baseline with multi-start inertia selection." },
  { algorithm_code: "MW_KMEANS", name: "MW-K-Means", category: "WEIGHTED_PARTITIONAL_CLUSTERING", description: "Density-aware, max-min initialized, CV-weighted K-Means." },
  { algorithm_code: "GK_RDCA", name: "GK-RDCA", category: "KERNEL_DC_CLUSTERING", description: "Regularized DCA for Gaussian-kernel MSSC." },
];

function formatConstraints(p: AlgorithmParameterSpec): string {
  if (p.constraints) return p.constraints;
  const parts: string[] = [];
  if (p.required) parts.push("required");
  if (p.min_value !== undefined && p.min_value !== null) {
    parts.push(`${p.name} ${p.exclusive_minimum ? ">" : ">="} ${p.min_value}`);
  }
  if (p.max_value !== undefined && p.max_value !== null) {
    parts.push(`${p.name} <= ${p.max_value}`);
  }
  return parts.length > 0 ? parts.join(", ") : "—";
}

export function AlgorithmsPage() {
  const [selectedCode, setSelectedCode] = useState<string>("IP_DCA");

  const { data: algorithmList } = useAlgorithmList();
  const catalog = Array.isArray(algorithmList) && algorithmList.length > 0 ? algorithmList : FALLBACK_ALGORITHMS;

  const { data: doc } = useAlgorithmDocumentation(selectedCode);
  const { data: objective } = useAlgorithmObjective(selectedCode);
  const { data: updateDoc } = useAlgorithmUpdateProcess(selectedCode);
  const { data: paramData } = useAlgorithmParameters(selectedCode);

  const params = Array.isArray(paramData) ? paramData : [];

  return (
    <div className="space-y-8">
      <PageHeader
        title="Core Algorithms Reference"
        description="Mathematical formulations, objective functions, update rules, and hyperparameters synchronized directly with backend_dacn/app/algorithms/model."
        badge="4 Core Models"
      />

      <Card className="space-y-3">
        <div className="flex items-center gap-2 text-brand-navy">
          <Cpu className="h-4 w-4 text-brand-indigo" />
          <span className="text-xs font-bold uppercase tracking-wider text-brand-indigo">
            Core Algorithm Suite ({catalog.length})
          </span>
        </div>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
          {catalog.map((algo) => {
            const code = algo.algorithm_code ?? algo.code ?? "IP_DCA";
            const active = code === selectedCode;
            return (
              <button
                key={code}
                type="button"
                onClick={() => setSelectedCode(code)}
                className={`rounded-xl border p-4 text-left transition-all ${
                  active
                    ? "border-brand-navy bg-brand-navy text-white shadow-sm"
                    : "border-brand-mist/60 bg-white text-brand-navy hover:border-brand-indigo"
                }`}
              >
                <span className="font-mono text-xs font-bold">{code}</span>
                <p className="mt-1 text-sm font-bold">{algo.name}</p>
                {algo.description && (
                  <p className={`mt-1 line-clamp-2 text-xs ${active ? "text-white/80" : "text-brand-navy/70"}`}>
                    {algo.description}
                  </p>
                )}
              </button>
            );
          })}
        </div>
      </Card>

      {doc && (
        <Card className="space-y-4">
          <div className="flex items-center gap-2.5 text-brand-navy">
            <BookOpen className="h-5 w-5 text-brand-indigo" />
            <h2 className="text-base font-bold">1. Overview — {doc.algorithm_name ?? selectedCode}</h2>
          </div>
          <p className="text-sm leading-relaxed text-brand-navy/85">{doc.description}</p>
          {doc.key_properties && doc.key_properties.length > 0 && (
            <ul className="grid grid-cols-1 gap-2 md:grid-cols-2">
              {doc.key_properties.map((prop, i) => (
                <li key={i} className="rounded-xl border border-brand-mist/50 bg-brand-canvas/60 p-3 text-xs font-medium text-brand-navy">
                  {prop}
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}

      {objective && (
        <Card className="space-y-4">
          <div className="flex items-center gap-2.5 text-brand-navy">
            <FunctionSquare className="h-5 w-5 text-brand-indigo" />
            <h2 className="text-base font-bold">2. Objective Function — {objective.name}</h2>
          </div>
          <div className="overflow-x-auto rounded-xl border border-brand-navy/20 bg-brand-navy px-4 py-3.5 font-mono text-xs text-white">
            {objective.formula ?? objective.formula_text}
          </div>
          {objective.components && objective.components.length > 0 && (
            <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                    <th className="px-4 py-2.5 font-semibold">Symbol</th>
                    <th className="px-4 py-2.5 font-semibold">Definition</th>
                    <th className="px-4 py-2.5 font-semibold">Meaning</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-brand-mist/30 bg-white">
                  {objective.components.map((c) => (
                    <tr key={c.symbol}>
                      <td className="px-4 py-2.5 font-mono font-bold text-brand-navy">{c.symbol}</td>
                      <td className="px-4 py-2.5 font-mono text-brand-indigo">{c.formula}</td>
                      <td className="px-4 py-2.5 text-brand-navy/80">{c.meaning}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {updateDoc && (
        <Card className="space-y-4">
          <div className="flex items-center gap-2.5 text-brand-navy">
            <ListOrdered className="h-5 w-5 text-brand-indigo" />
            <h2 className="text-base font-bold">3. Iterative Update Procedure</h2>
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {(updateDoc.steps ?? []).map((item, idx) => (
              <div key={idx} className="flex items-start gap-3 rounded-xl border border-brand-mist/60 bg-white p-4">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-navy text-xs font-bold text-white">
                  {idx + 1}
                </span>
                <p className="text-xs leading-relaxed text-brand-navy/85">{typeof item === "string" ? item : item.description}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      <Card className="space-y-4">
        <div className="flex items-center gap-2.5 text-brand-navy">
          <Sliders className="h-5 w-5 text-brand-indigo" />
          <h2 className="text-base font-bold">4. Hyperparameter Specifications — {selectedCode}</h2>
        </div>
        <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                <th className="px-4 py-3 font-semibold">Parameter</th>
                <th className="px-4 py-3 font-semibold">Type</th>
                <th className="px-4 py-3 font-semibold">Default</th>
                <th className="px-4 py-3 font-semibold">Constraints</th>
                <th className="px-4 py-3 font-semibold">Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-mist/30 bg-white">
              {params.map((p) => (
                <tr key={p.name}>
                  <td className="px-4 py-2.5 font-mono font-bold text-brand-navy">{p.name}</td>
                  <td className="px-4 py-2.5 font-mono text-brand-indigo">{p.type}</td>
                  <td className="px-4 py-2.5 font-mono">{p.default_value === null || p.default_value === undefined ? "required" : String(p.default_value)}</td>
                  <td className="px-4 py-2.5 font-mono text-emerald-700">{formatConstraints(p)}</td>
                  <td className="px-4 py-2.5 text-brand-navy/80">{p.description}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
