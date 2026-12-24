import { http } from "@/lib/api/axios";
import { ENDPOINTS } from "@/lib/api/endpoints";
import { TaskStatus } from "@/types/common.types";
import {
  CreatePreprocessingConfigPayload,
  DatasetFeature,
  PreprocessedPreview,
  PreprocessingConfig,
  PreprocessingRun,
} from "../types/preprocessing.types";

export const preprocessingApi = {
  getRunsByDataset: (datasetId: string) =>
    http.get<PreprocessingRun[]>(ENDPOINTS.DATASETS.PREPROCESSING_RUNS(datasetId)),
  getFeatures: (datasetId: string) =>
    http.get<DatasetFeature[]>(ENDPOINTS.DATASETS.FEATURES(datasetId)),
  createConfig: (datasetId: string, payload: CreatePreprocessingConfigPayload) =>
    http.post<
      { preprocessing_config_id: string; dataset_id: string; name: string },
      CreatePreprocessingConfigPayload
    >(ENDPOINTS.DATASETS.PREPROCESSING_CONFIGS(datasetId), payload),

  listConfigs: (datasetId: string) =>
    http.get<PreprocessingConfig[]>(
      ENDPOINTS.DATASETS.PREPROCESSING_CONFIGS(datasetId)
    ),

  getConfigDetail: (configId: string) =>
    http.get<PreprocessingConfig>(ENDPOINTS.PREPROCESSING.CONFIG_DETAIL(configId)),

  updateConfig: (configId: string, payload: CreatePreprocessingConfigPayload) =>
    http.put<PreprocessingConfig, CreatePreprocessingConfigPayload>(
      ENDPOINTS.PREPROCESSING.CONFIG_DETAIL(configId),
      payload
    ),

  deleteConfig: (configId: string) =>
    http.delete(ENDPOINTS.PREPROCESSING.CONFIG_DETAIL(configId)),

  executeRun: (datasetId: string, preprocessingConfigId: string) =>
    http.post<
      { preprocessing_run_id: string; status: TaskStatus },
      { preprocessing_config_id: string }
    >(ENDPOINTS.DATASETS.PREPROCESSING_RUNS(datasetId), {
      preprocessing_config_id: preprocessingConfigId,
    }),

  getRunStatus: (runId: string) =>
    http.get<PreprocessingRun>(ENDPOINTS.PREPROCESSING.RUN_DETAIL(runId)),

  previewRun: (runId: string, params?: { limit?: number; offset?: number }) =>
    http.get<PreprocessedPreview>(ENDPOINTS.PREPROCESSING.RUN_PREVIEW(runId), {
      params,
    }),
};
