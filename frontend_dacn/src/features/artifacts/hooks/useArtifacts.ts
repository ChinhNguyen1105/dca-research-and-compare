import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/api/queryKeys";
import { artifactApi } from "../api/artifact.api";
import { ArtifactListParams } from "../types/artifact.types";

function isNotFoundError(err: unknown): boolean {
  const status =
    (err as { statusCode?: number; status?: number; response?: { status?: number } })?.statusCode ??
    (err as { status?: number })?.status ??
    (err as { response?: { status?: number } })?.response?.status;
  return (
    status === 404 ||
    (err instanceof Error && err.message.toLowerCase().includes("not found"))
  );
}

export function useArtifactList(params?: ArtifactListParams) {
  return useQuery({
    queryKey: queryKeys.artifacts.list(params as Record<string, unknown>),
    queryFn: async () => {
      try {
        return await artifactApi.list(params);
      } catch (err: unknown) {
        if (isNotFoundError(err)) {
          return {
            success: true as const,
            data: [],
            pagination: { page: 1, page_size: 20, total_items: 0, total_pages: 1 },
            _notMounted: true,
          };
        }
        throw err;
      }
    },
    retry: false,
  });
}

export function useDeleteArtifact() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (artifactId: string) => artifactApi.delete(artifactId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.artifacts.all });
    },
  });
}