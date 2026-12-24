import { z } from "zod";

export const uploadDatasetSchema = z.object({
  has_header: z.boolean(),
  delimiter: z
    .string()
    .min(1, "Delimiter is required")
    .max(5, "Delimiter is too long"),
  encoding: z.string().min(1, "Encoding is required"),
  target_column: z.string().optional(),
  description: z.string().max(1000, "Description cannot exceed 1000 characters").optional(),
});

export type UploadDatasetFormValues = z.infer<typeof uploadDatasetSchema>;

export const updateDatasetSchema = z.object({
  description: z.string().max(1000, "Description cannot exceed 1000 characters").optional(),
  target_column: z.string().optional(),
});

export type UpdateDatasetFormValues = z.infer<typeof updateDatasetSchema>;