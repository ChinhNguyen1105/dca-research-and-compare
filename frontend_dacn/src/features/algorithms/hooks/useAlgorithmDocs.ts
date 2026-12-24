import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/api/queryKeys";
import { algorithmApi } from "../api/algorithm.api";

export function useAlgorithmList() {
  return useQuery({
    queryKey: queryKeys.algorithms.list(),
    queryFn: () => algorithmApi.list(),
  });
}

export function useAlgorithmDocumentation(code = "IP_DCA") {
  return useQuery({
    queryKey: queryKeys.algorithms.doc(code),
    queryFn: () => algorithmApi.getDocumentation(code),
    enabled: Boolean(code),
  });
}

export function useAlgorithmObjective(code = "IP_DCA") {
  return useQuery({
    queryKey: queryKeys.algorithms.objective(code),
    queryFn: () => algorithmApi.getObjectiveFunction(code),
    enabled: Boolean(code),
  });
}

export function useAlgorithmUpdateProcess(code = "IP_DCA") {
  return useQuery({
    queryKey: queryKeys.algorithms.updateProcess(code),
    queryFn: () => algorithmApi.getUpdateProcess(code),
    enabled: Boolean(code),
  });
}

export function useAlgorithmParameters(code = "IP_DCA") {
  return useQuery({
    queryKey: queryKeys.algorithms.parameters(code),
    queryFn: () => algorithmApi.getParameters(code),
    enabled: Boolean(code),
  });
}
