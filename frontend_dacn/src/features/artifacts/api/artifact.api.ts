import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import { ArtifactListParams, WorkspaceArtifact } from "../types/artifact.types";

export const artifactApi = {
  list: (params?: ArtifactListParams) =>
    http.getPaginated<WorkspaceArtifact>(ENDPOINTS.ARTIFACTS.BASE, { params }),

  getById: (artifactId: string | number) =>
    http.get<WorkspaceArtifact>(ENDPOINTS.ARTIFACTS.DETAIL(String(artifactId))),

  delete: (artifactId: string | number) =>
    http.delete(ENDPOINTS.ARTIFACTS.DETAIL(String(artifactId))),

  getDownloadUrl: (artifactId: string | number) => {
    const base =
      process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/ip-dca";
    return `${base}${ENDPOINTS.ARTIFACTS.DOWNLOAD(String(artifactId))}`;
  },
};