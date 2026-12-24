import { useEffect, useRef } from "react";
import { useQuery, QueryKey } from "@tanstack/react-query";
import { TaskStatus, TERMINAL_TASK_STATUSES } from "@/types/common.types";

interface UseTaskPollingOptions<T extends { status: TaskStatus }> {
  queryKey: QueryKey;
  fetcher: () => Promise<T>;
  enabled?: boolean;
  intervalMs?: number;
  onComplete?: (data: T) => void;
  onErrorStatus?: (data: T) => void;
}

export function useTaskPolling<T extends { status: TaskStatus }>({
  queryKey,
  fetcher,
  enabled = true,
  intervalMs = 2000,
  onComplete,
  onErrorStatus,
}: UseTaskPollingOptions<T>) {
  const notifiedRef = useRef<string | null>(null);

  const query = useQuery({
    queryKey,
    queryFn: fetcher,
    enabled,
    refetchInterval: (q) => {
      const status = q.state.data?.status;
      if (!status || !TERMINAL_TASK_STATUSES.includes(status)) {
        return intervalMs;
      }
      return false;
    },
  });

  useEffect(() => {
    const data = query.data;
    if (!data) return;

    const statusKey = `${JSON.stringify(queryKey)}:${data.status}`;
    if (notifiedRef.current === statusKey) return;

    if (data.status === "COMPLETED") {
      notifiedRef.current = statusKey;
      onComplete?.(data);
    } else if (data.status === "FAILED" || data.status === "CANCELLED") {
      notifiedRef.current = statusKey;
      onErrorStatus?.(data);
    }
  }, [query.data, queryKey, onComplete, onErrorStatus]);

  return query;
}