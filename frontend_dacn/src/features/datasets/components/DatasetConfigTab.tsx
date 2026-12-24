"use client";

import React, { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Save } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { useUpdateDataset } from "../hooks/useDatasets";
import { UpdateDatasetFormValues, updateDatasetSchema } from "../schemas/dataset.schema";
import { Dataset } from "../types/dataset.types";

interface DatasetConfigTabProps {
  dataset: Dataset;
}

export function DatasetConfigTab({ dataset }: DatasetConfigTabProps) {
  const [savedSuccess, setSavedSuccess] = useState(false);
  const updateMutation = useUpdateDataset(dataset.dataset_id);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<UpdateDatasetFormValues>({
    resolver: zodResolver(updateDatasetSchema),
    defaultValues: {
      description: dataset.description ?? "",
      target_column: dataset.target_column ?? "",
    },
  });

  useEffect(() => {
    reset({
      description: dataset.description ?? "",
      target_column: dataset.target_column ?? "",
    });
  }, [dataset, reset]);

  const onSubmit = async (values: UpdateDatasetFormValues) => {
    setSavedSuccess(false);
    await updateMutation.mutateAsync({
      description: values.description ?? "",
      target_column: values.target_column?.trim() ? values.target_column.trim() : null,
    });
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 3000);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="max-w-2xl space-y-5">
      {updateMutation.error && (
        <ErrorAlert error={updateMutation.error} title="Failed to Update Dataset" />
      )}

      {/* Read-only File Metadata */}
      <div className="grid grid-cols-2 gap-4 rounded-xl border border-brand-mist/50 bg-brand-canvas/50 p-4 text-xs sm:grid-cols-4">
        <div>
          <span className="text-brand-indigo">Delimiter</span>
          <p className="mt-0.5 font-mono font-bold text-brand-navy">{dataset.delimiter}</p>
        </div>
        <div>
          <span className="text-brand-indigo">Encoding</span>
          <p className="mt-0.5 font-mono font-bold text-brand-navy">{dataset.encoding}</p>
        </div>
        <div>
          <span className="text-brand-indigo">Has Header</span>
          <p className="mt-0.5 font-semibold text-brand-navy">{dataset.has_header ? "Yes" : "No"}</p>
        </div>
        <div>
          <span className="text-brand-indigo">Evaluation Mode</span>
          <p className="mt-0.5 font-semibold text-brand-navy">
            {dataset.target_column ? "Labeled (ARI Ready)" : "Unlabeled"}
          </p>
        </div>
      </div>

      <div>
        <label className="mb-1.5 block text-xs font-semibold text-brand-navy">
          Ground-Truth Target Column (Optional)
        </label>
        <input
          type="text"
          placeholder="Leave blank if dataset has no ground-truth labels"
          {...register("target_column")}
          className="h-10 w-full rounded-lg border border-brand-mist bg-white px-3 text-sm text-brand-navy placeholder:text-brand-indigo/60 focus:border-brand-indigo focus:outline-none"
        />
        <p className="mt-1 text-[11px] text-brand-indigo">
          Used exclusively for external evaluation (ARI & label comparison). Never fed into unsupervised clustering.
        </p>
      </div>

      <div>
        <label className="mb-1.5 block text-xs font-semibold text-brand-navy">
          Dataset Description
        </label>
        <textarea
          rows={3}
          {...register("description")}
          className="w-full rounded-lg border border-brand-mist bg-white p-3 text-sm text-brand-navy focus:border-brand-indigo focus:outline-none"
        />
        {errors.description && (
          <p className="mt-1 text-xs text-rose-600">{errors.description.message}</p>
        )}
      </div>

      <div className="flex items-center gap-3">
        <Button type="submit" disabled={updateMutation.isPending}>
          <Save className="h-4 w-4" />
          <span>{updateMutation.isPending ? "Saving..." : "Save Configuration"}</span>
        </Button>
        {savedSuccess && (
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-600">
            <Check className="h-4 w-4" />
            Metadata saved
          </span>
        )}
      </div>
    </form>
  );
}