import React from "react";
import { cn } from "@/lib/utils";

export function Card({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div
      className={cn(
        "rounded-xl border border-brand-mist/45 bg-white p-6 shadow-minimal transition-all",
        className
      )}
    >
      {children}
    </div>
  );
}