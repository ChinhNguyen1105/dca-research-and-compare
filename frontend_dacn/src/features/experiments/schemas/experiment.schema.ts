import { z } from "zod";

export const createExperimentSchema = z.object({
  name: z.string().min(2, "Experiment name must be at least 2 characters").max(255),
  dataset_id: z.string().min(1, "Dataset ID is required"),
  preprocessing_run_id: z.string().optional(),
  algorithm_code: z.enum(["IP_DCA", "KMEANS", "MW_KMEANS", "GK_RDCA"]),
  n_clusters: z.number().int().min(2),
  max_iter: z.number().int().min(1).max(10000),
  n_init: z.number().int().min(1).max(200),
  random_state: z.number().int(),
  t: z.number().positive(),
  tol: z.number().min(0),
  beta: z.number().gt(0).lt(1),
  theta: z.number().positive(),
  remove_noise: z.boolean(),
  sigma: z.number().positive(),
  rho: z.number().positive().nullable().optional(),
  tau: z.number().positive(),
});

export type CreateExperimentFormValues = z.infer<typeof createExperimentSchema>;
