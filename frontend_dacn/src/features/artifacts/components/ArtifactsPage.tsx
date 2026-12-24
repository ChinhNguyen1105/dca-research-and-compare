"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import {
  Archive,
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  FileSpreadsheet,
  Filter,
  Trash2,
  X,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { formatBytes } from "@/lib/utils";
import { artifactApi } from "../api/artifact.api";
import { useArtifactList, useDeleteArtifact } from "../hooks/useArtifacts";
import { WorkspaceArtifact } from "../types/artifact.types";

export function ArtifactsPage() {
  const [ownerFilter, setOwnerFilter] = useState<string>("");
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const [inspectedArtifact, setInspectedArtifact] =
    useState<WorkspaceArtifact | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | number | null>(
    null
  );

  const {
    data: artifactRes,
    isLoading,
    error,
    refetch,
  } = useArtifactList({
    page,
    page_size: pageSize,
    artifact_type: typeFilter || undefined,
  });

  const deleteMutation = useDeleteArtifact();

  const rawArtifacts = artifactRes?.data ?? [];

  // Client-side owner filter (e.g. experiment:3, preprocessing_run:2)
  const artifacts = useMemo(() => {
    if (!ownerFilter) return rawArtifacts;
    return rawArtifacts.filter((item) => {
      if (!item.owner) return false;
      return `${item.owner.type}:${item.owner.id}` === ownerFilter;
    });
  }, [rawArtifacts, ownerFilter]);

  const ownerOptions = useMemo(() => {
    const map = new Map<string, string>();
    for (const item of rawArtifacts) {
      if (item.owner) {
        const key = `${item.owner.type}:${item.owner.id}`;
        const label =
          item.owner.type === "experiment"
            ? `Experiment #${item.owner.id} (exp_${item.owner.id})`
            : `${item.owner.type} #${item.owner.id}`;
        map.set(key, label);
      }
    }
    return Array.from(map.entries());
  }, [rawArtifacts]);

  const totalItems = artifactRes?.pagination?.total_items ?? artifacts.length;
  const totalPages = Math.max(1, artifactRes?.pagination?.total_pages ?? 1);

  const handleDownload = (item: WorkspaceArtifact) => {
    const baseHost =
      process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/api\/ip-dca$/, "") ||
      "http://localhost:8000";
    const targetUrl = item.download_url
      ? item.download_url.startsWith("http")
        ? item.download_url
        : `${baseHost}${item.download_url}`
      : artifactApi.getDownloadUrl(item.artifact_id);

    window.open(targetUrl, "_blank");
  };

  const handleConfirmDelete = async (artifactId: string | number) => {
    await deleteMutation.mutateAsync(String(artifactId));
    setConfirmDeleteId(null);
    if (inspectedArtifact?.artifact_id === artifactId) {
      setInspectedArtifact(null);
    }
  };

  const formatOwnerLabel = (item: WorkspaceArtifact) => {
    if (item.owner) {
      const prefix =
        item.owner.type === "experiment"
          ? "exp"
          : item.owner.type;
      return `${prefix}_${item.owner.id}`;
    }
    return item.experiment_id ? String(item.experiment_id) : "—";
  };

  return (
    <div className="space-y-8">
      <PageHeader
        title="Workspace Artifacts & Exports"
        description="Browse, inspect, download, and manage generated centroids, memberships, and labels."
        badge="Artifacts"
      />

      {/* Filter & Actions Bar */}
      <Card>
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-brand-navy">
              <Filter className="h-4 w-4 text-brand-indigo" />
              <span>Filter Artifacts:</span>
            </div>

            <select
              value={ownerFilter}
              onChange={(e) => setOwnerFilter(e.target.value)}
              className="h-9 rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy focus:border-brand-indigo focus:outline-none"
            >
              <option value="">All artifact owners</option>
              {ownerOptions.map(([val, label]) => (
                <option key={val} value={val}>
                  {label}
                </option>
              ))}
            </select>

            <select
              value={typeFilter}
              onChange={(e) => {
                setTypeFilter(e.target.value);
                setPage(1);
              }}
              className="h-9 rounded-lg border border-brand-mist bg-white px-3 text-xs text-brand-navy focus:border-brand-indigo focus:outline-none"
            >
              <option value="">All Artifact Types</option>
              <option value="CLUSTER_CENTERS">CLUSTER_CENTERS</option>
              <option value="OBJECTIVE_HISTORY">OBJECTIVE_HISTORY</option>
              <option value="MEMBERSHIPS">MEMBERSHIPS</option>
              <option value="LABELS">LABELS</option>
              <option value="INITIALIZATION_RESULT">INITIALIZATION_RESULT</option>
              <option value="LABELS_CSV">LABELS_CSV</option>
              <option value="CENTROIDS_CSV">CENTROIDS_CSV</option>
            </select>
          </div>

          <div className="flex items-center gap-2">
            <Button size="sm" variant="outline" onClick={() => refetch()}>
              Refresh
            </Button>
            <Link href="/experiments">
              <Button size="sm">
                <FileSpreadsheet className="h-3.5 w-3.5" />
                <span>Generate CSV Export</span>
              </Button>
            </Link>
          </div>
        </div>
      </Card>

      {error && (
        <ErrorAlert
          error={error}
          title="Failed to Load Workspace Artifacts"
          onRetry={() => refetch()}
        />
      )}

      {deleteMutation.error && (
        <ErrorAlert
          error={deleteMutation.error}
          title="Failed to Delete Artifact"
        />
      )}

      {/* Artifacts Table */}
      <Card className="space-y-4">
        <div className="overflow-x-auto rounded-xl border border-brand-mist/50">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-brand-mist/50 bg-brand-canvas/70 text-brand-navy">
                <th className="px-4 py-3 font-semibold">Artifact File</th>
                <th className="px-4 py-3 font-semibold">Type</th>
                <th className="px-4 py-3 font-semibold">Owner Resource</th>
                <th className="px-4 py-3 font-semibold">Format / Size</th>
                <th className="px-4 py-3 font-semibold">Created At</th>
                <th className="px-4 py-3 text-right font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-mist/30 bg-white">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-10 text-center text-brand-indigo">
                    Loading workspace artifacts...
                  </td>
                </tr>
              ) : artifacts.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-12 text-center">
                    <Archive className="mx-auto h-8 w-8 text-brand-indigo/70" />
                    <p className="mt-2 font-semibold text-brand-navy">
                      No Artifacts Found
                    </p>
                    <p className="mt-1 text-xs text-brand-indigo">
                      Run a clustering experiment to generate downloadable artifacts.
                    </p>
                  </td>
                </tr>
              ) : (
                artifacts.map((item) => {
                  const isDeletingThis = confirmDeleteId === item.artifact_id;
                  const byteSize = item.size_bytes ?? item.file_size_bytes;

                  return (
                    <tr key={item.artifact_id} className="hover:bg-brand-canvas/40">
                      <td className="px-4 py-3">
                        <p className="font-semibold text-brand-navy">{item.file_name}</p>
                        <p className="font-mono text-[11px] text-brand-indigo">
                          artifact_{item.artifact_id}
                        </p>
                      </td>
                      <td className="px-4 py-3">
                        <span className="rounded-md bg-brand-canvas px-2 py-0.5 font-mono text-[11px] font-semibold text-brand-navy">
                          {item.artifact_type}
                        </span>
                      </td>
                      <td className="px-4 py-3 font-mono font-medium text-brand-indigo">
                        {formatOwnerLabel(item)}
                      </td>
                      <td className="px-4 py-3 font-mono text-brand-navy">
                        <span className="uppercase text-brand-indigo">
                          {item.file_format ?? "file"}
                        </span>{" "}
                        •{" "}
                        {byteSize !== undefined && byteSize !== null
                          ? formatBytes(byteSize)
                          : "—"}
                      </td>
                      <td className="px-4 py-3 text-brand-indigo">
                        {item.created_at
                          ? new Date(item.created_at).toLocaleString()
                          : "—"}
                      </td>
                      <td className="px-4 py-3 text-right">
                        {isDeletingThis ? (
                          <div className="inline-flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="danger"
                              disabled={deleteMutation.isPending}
                              onClick={() => handleConfirmDelete(item.artifact_id)}
                            >
                              Confirm
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => setConfirmDeleteId(null)}
                            >
                              Cancel
                            </Button>
                          </div>
                        ) : (
                          <div className="inline-flex items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => setInspectedArtifact(item)}
                              title="Inspect Metadata"
                            >
                              <Eye className="h-3.5 w-3.5" />
                            </Button>
                            <Button
                              size="sm"
                              variant="primary"
                              onClick={() => handleDownload(item)}
                              title="Download Artifact"
                            >
                              <Download className="h-3.5 w-3.5" />
                              <span>Download</span>
                            </Button>
                            <Button
                              size="sm"
                              variant="outline"
                              onClick={() => setConfirmDeleteId(item.artifact_id)}
                              title="Delete Artifact"
                            >
                              <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                            </Button>
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {artifacts.length > 0 && (
          <div className="flex items-center justify-between text-xs text-brand-indigo">
            <span>
              Showing <strong className="text-brand-navy">{artifacts.length}</strong> of{" "}
              <strong className="text-brand-navy">{totalItems}</strong> artifacts
            </span>
            <div className="flex items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                <span>Prev</span>
              </Button>
              <span className="px-2 font-medium text-brand-navy">
                Page {page} / {totalPages}
              </span>
              <Button
                size="sm"
                variant="outline"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                <span>Next</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Artifact Metadata Inspector Card */}
      {inspectedArtifact && (
        <Card className="border-brand-indigo/50 bg-brand-canvas/40">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-brand-navy">
              Artifact Metadata Details: {inspectedArtifact.file_name}
            </h3>
            <button
              type="button"
              onClick={() => setInspectedArtifact(null)}
              className="rounded-lg p-1 text-brand-indigo hover:bg-brand-mist/40 hover:text-brand-navy"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <div className="grid grid-cols-2 gap-4 text-xs sm:grid-cols-5">
            <div>
              <span className="text-brand-indigo">Artifact ID</span>
              <p className="mt-0.5 font-mono font-semibold text-brand-navy">
                artifact_{inspectedArtifact.artifact_id}
              </p>
            </div>
            <div>
              <span className="text-brand-indigo">Artifact Type</span>
              <p className="mt-0.5 font-mono font-semibold text-brand-navy">
                {inspectedArtifact.artifact_type}
              </p>
            </div>
            <div>
              <span className="text-brand-indigo">Owner Resource</span>
              <p className="mt-0.5 font-mono font-semibold text-brand-navy">
                {formatOwnerLabel(inspectedArtifact)}
              </p>
            </div>
            <div>
              <span className="text-brand-indigo">MIME / Format</span>
              <p className="mt-0.5 font-mono font-semibold text-brand-navy">
                {inspectedArtifact.mime_type ?? inspectedArtifact.file_format ?? "—"}
              </p>
            </div>
            <div>
              <span className="text-brand-indigo">File Size</span>
              <p className="mt-0.5 font-mono font-semibold text-brand-navy">
                {(inspectedArtifact.size_bytes ?? inspectedArtifact.file_size_bytes) !== undefined &&
                (inspectedArtifact.size_bytes ?? inspectedArtifact.file_size_bytes) !== null
                  ? formatBytes(
                      Number(
                        inspectedArtifact.size_bytes ??
                          inspectedArtifact.file_size_bytes
                      )
                    )
                  : "—"}
              </p>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
