"use client";

import React, { useRef, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { FileSpreadsheet, UploadCloud, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorAlert } from "@/components/common/ErrorAlert";
import { formatBytes } from "@/lib/utils";
import { useUploadDataset } from "../hooks/useDatasets";
import { UploadDatasetFormValues, uploadDatasetSchema } from "../schemas/dataset.schema";
import { Dataset } from "../types/dataset.types";

interface DatasetUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onUploaded?: (dataset: Dataset) => void;
}

export function DatasetUploadModal({ isOpen, onClose, onUploaded }: DatasetUploadModalProps) {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);

  const uploadMutation = useUploadDataset();

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<UploadDatasetFormValues>({
    resolver: zodResolver(uploadDatasetSchema),
    defaultValues: {
      has_header: true,
      delimiter: ",",
      encoding: "utf-8",
      target_column: "",
      description: "",
    },
  });

  if (!isOpen) return null;

  const handleFileChange = (file: File | undefined) => {
    setFileError(null);
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setFileError("Only CSV (.csv) files are supported by the backend contract.");
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  };

  const handleClose = () => {
    setSelectedFile(null);
    setFileError(null);
    uploadMutation.reset();
    reset();
    onClose();
  };

  const onSubmit = async (values: UploadDatasetFormValues) => {
    if (!selectedFile) {
      setFileError("Please select a CSV file to upload.");
      return;
    }

    const created = await uploadMutation.mutateAsync({
      file: selectedFile,
      has_header: values.has_header,
      delimiter: values.delimiter,
      encoding: values.encoding,
      target_column: values.target_column || undefined,
      description: values.description || undefined,
    });

    onUploaded?.(created);
    handleClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-brand-navy/40 p-4 backdrop-blur-xs">
      <div className="w-full max-w-xl rounded-2xl border border-brand-mist bg-white p-6 shadow-elevated">
        <div className="flex items-center justify-between border-b border-brand-mist/45 pb-4">
          <div>
            <h2 className="text-lg font-bold text-brand-navy">Upload Dataset</h2>
            <p className="text-xs text-brand-indigo">
              Ingest CSV file into managed backend storage
            </p>
          </div>
          <button
            type="button"
            onClick={handleClose}
            className="rounded-lg p-1.5 text-brand-indigo hover:bg-brand-canvas hover:text-brand-navy"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="mt-5 space-y-4">
          {uploadMutation.error && (
            <ErrorAlert error={uploadMutation.error} title="Upload Failed" />
          )}

          {/* Drag & Drop File Zone */}
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-brand-navy">
              CSV Dataset File <span className="text-rose-500">*</span>
            </label>
            <div
              onClick={() => fileInputRef.current?.click()}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                handleFileChange(e.dataTransfer.files?.[0]);
              }}
              className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-brand-mist bg-brand-canvas/50 p-6 text-center transition-colors hover:border-brand-indigo hover:bg-brand-canvas"
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv,text/csv"
                className="hidden"
                onChange={(e) => handleFileChange(e.target.files?.[0])}
              />
              {selectedFile ? (
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-navy text-white">
                    <FileSpreadsheet className="h-5 w-5" />
                  </div>
                  <div className="text-left">
                    <p className="text-sm font-semibold text-brand-navy">{selectedFile.name}</p>
                    <p className="text-xs text-brand-indigo">{formatBytes(selectedFile.size)}</p>
                  </div>
                </div>
              ) : (
                <>
                  <UploadCloud className="h-8 w-8 text-brand-indigo" />
                  <p className="mt-2 text-sm font-medium text-brand-navy">
                    Click to select or drag and drop a CSV file
                  </p>
                  <p className="mt-1 text-xs text-brand-indigo">
                    UTF-8 encoded tabular dataset (.csv)
                  </p>
                </>
              )}
            </div>
            {fileError && <p className="mt-1 text-xs text-rose-600">{fileError}</p>}
          </div>

          {/* CSV Parsing Options */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Delimiter</label>
              <select
                {...register("delimiter")}
                className="h-10 w-full rounded-lg border border-brand-mist bg-white px-3 text-sm text-brand-navy focus:border-brand-indigo focus:outline-none"
              >
                <option value=",">Comma (,)</option>
                <option value=";">Semicolon (;)</option>
                <option value="\t">Tab (\t)</option>
                <option value="|">Pipe (|)</option>
              </select>
              {errors.delimiter && (
                <p className="mt-1 text-xs text-rose-600">{errors.delimiter.message}</p>
              )}
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-brand-navy">Encoding</label>
              <select
                {...register("encoding")}
                className="h-10 w-full rounded-lg border border-brand-mist bg-white px-3 text-sm text-brand-navy focus:border-brand-indigo focus:outline-none"
              >
                <option value="utf-8">UTF-8</option>
                <option value="utf-8-sig">UTF-8 BOM</option>
                <option value="latin1">Latin-1 (ISO-8859-1)</option>
              </select>
            </div>

            <div className="flex items-end pb-2">
              <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-brand-navy">
                <input
                  type="checkbox"
                  {...register("has_header")}
                  className="h-4 w-4 rounded border-brand-mist text-brand-navy focus:ring-brand-indigo"
                />
                <span>Has Header Row</span>
              </label>
            </div>
          </div>

          {/* Target Column & Description */}
          <div>
            <label className="mb-1 block text-xs font-semibold text-brand-navy">
              Target Label Column (Optional)
            </label>
            <input
              type="text"
              placeholder="Leave empty for unlabeled clustering data"
              {...register("target_column")}
              className="h-10 w-full rounded-lg border border-brand-mist bg-white px-3 text-sm text-brand-navy placeholder:text-brand-indigo/60 focus:border-brand-indigo focus:outline-none"
            />
            <p className="mt-1 text-[11px] text-brand-indigo">
              Note: System never assumes the last column is a label by default.
            </p>
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold text-brand-navy">
              Description (Optional)
            </label>
            <textarea
              rows={2}
              placeholder="e.g., Tabular dataset description and feature notes"
              {...register("description")}
              className="w-full rounded-lg border border-brand-mist bg-white p-3 text-sm text-brand-navy placeholder:text-brand-indigo/60 focus:border-brand-indigo focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-3 border-t border-brand-mist/45 pt-4">
            <Button type="button" variant="outline" onClick={handleClose}>
              Cancel
            </Button>
            <Button type="submit" disabled={uploadMutation.isPending}>
              {uploadMutation.isPending ? "Uploading..." : "Upload Dataset"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}