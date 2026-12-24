import Link from "next/link";
import { usePathname } from "next/navigation";
import { PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { cn } from "@/lib/utils";
import { DASHBOARD_NAV_GROUPS } from "@/constants/navigation";
import { useWorkspaceStore } from "@/stores/useWorkspaceStore";

export function Sidebar() {
  const pathname = usePathname();
  const { sidebarCollapsed, toggleSidebar } = useWorkspaceStore();

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-30 flex flex-col border-r border-brand-mist/45 bg-white transition-all duration-200",
        sidebarCollapsed ? "w-20" : "w-64"
      )}
    >
      <div className="flex h-16 items-center justify-between border-b border-brand-mist/45 px-4">
        <Link href="/" className="flex items-center gap-3 overflow-hidden">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand-navy text-sm font-bold text-white">
            CL
          </div>
          {!sidebarCollapsed && (
            <div className="truncate">
              <p className="text-sm font-bold tracking-tight text-brand-navy">ClusterLab</p>
              <p className="text-[11px] text-brand-indigo">Algorithm Research</p>
            </div>
          )}
        </Link>

        <button
          onClick={toggleSidebar}
          title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="rounded-lg p-1.5 text-brand-indigo hover:bg-brand-canvas hover:text-brand-navy"
        >
          {sidebarCollapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
        </button>
      </div>

      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-5">
        {DASHBOARD_NAV_GROUPS.map((group) => (
          <div key={group.label}>
            {!sidebarCollapsed && (
              <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-brand-indigo">
                {group.label}
              </p>
            )}
            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;
                const active =
                  item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);

                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    title={sidebarCollapsed ? item.label : undefined}
                    className={cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                      sidebarCollapsed && "justify-center px-0",
                      active
                        ? "bg-brand-navy text-white shadow-sm"
                        : "text-brand-navy/80 hover:bg-brand-canvas hover:text-brand-navy"
                    )}
                  >
                    <Icon
                      className={cn(
                        "h-4 w-4 shrink-0",
                        active ? "text-brand-mist" : "text-brand-indigo"
                      )}
                    />
                    {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {!sidebarCollapsed && (
        <div className="border-t border-brand-mist/45 p-4">
          <div className="rounded-lg bg-brand-canvas p-3">
            <p className="text-xs font-semibold text-brand-navy">Core Suite v2.0</p>
            <p className="mt-0.5 text-[11px] text-brand-indigo">
              IP-DCA • K-Means • MW-K-Means • GK-RDCA
            </p>
          </div>
        </div>
      )}
    </aside>
  );
}
