import React from "react";

interface PageHeaderProps {
  title: string;
  description: string;
  badge?: string;
  actions?: React.ReactNode;
}

export function PageHeader({ title, description, badge, actions }: PageHeaderProps) {
  return (
    <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight text-brand-navy">{title}</h1>
          {badge && (
            <span className="rounded-md border border-brand-mist bg-white px-2 py-0.5 text-xs font-semibold text-brand-indigo">
              {badge}
            </span>
          )}
        </div>
        <p className="mt-1 text-sm text-brand-navy/70">{description}</p>
      </div>
      {actions && <div className="flex items-center gap-3">{actions}</div>}
    </div>
  );
}