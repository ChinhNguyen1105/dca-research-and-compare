"use client";

import { QueryClient, QueryClientProvider, QueryCache, MutationCache } from "@tanstack/react-query";
import { useState } from "react";
import { normalizeError } from "@/lib/api/errors";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        queryCache: new QueryCache({
          onError: (err) => {
            const normalized = normalizeError(err);
            if (process.env.NODE_ENV === "development") {
              console.warn(`[API Query Error] ${normalized.code}: ${normalized.message}`);
            }
          },
        }),
        mutationCache: new MutationCache({
          onError: (err) => {
            const normalized = normalizeError(err);
            if (process.env.NODE_ENV === "development") {
              console.warn(`[API Mutation Error] ${normalized.code}: ${normalized.message}`);
            }
          },
        }),
        defaultOptions: {
          queries: {
            staleTime: 15_000,
            refetchOnWindowFocus: false,
            retry: (failureCount, error) => {
              const normalized = normalizeError(error);
              // Do not retry on 4xx client/business validation errors
              if (normalized.statusCode >= 400 && normalized.statusCode < 500) {
                return false;
              }
              return failureCount < 1;
            },
          },
        },
      })
  );

  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}