import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import {
  AlgorithmDocumentation,
  AlgorithmParameterSpec,
  AlgorithmParametersPayload,
  AlgorithmSummary,
  ObjectiveFunctionDoc,
  UpdateProcessDoc,
} from "../types/algorithm.types";

export const algorithmApi = {
  list: () => http.get<AlgorithmSummary[]>(ENDPOINTS.ALGORITHMS.BASE),
  getDocumentation: (code = "IP_DCA") =>
    http.get<AlgorithmDocumentation>(ENDPOINTS.ALGORITHMS.DOC(code)),
  getObjectiveFunction: (code = "IP_DCA") =>
    http.get<ObjectiveFunctionDoc>(ENDPOINTS.ALGORITHMS.OBJECTIVE(code)),
  getUpdateProcess: (code = "IP_DCA") =>
    http.get<UpdateProcessDoc>(ENDPOINTS.ALGORITHMS.UPDATE_PROCESS(code)),
  getParameters: async (code = "IP_DCA"): Promise<AlgorithmParameterSpec[]> => {
    const res = await http.get<
      AlgorithmParametersPayload | AlgorithmParameterSpec[]
    >(ENDPOINTS.ALGORITHMS.PARAMETERS(code));
    if (Array.isArray(res)) return res;
    return Array.isArray(res?.parameters) ? res.parameters : [];
  },
};
