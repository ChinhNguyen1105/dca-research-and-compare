import {
  Activity,
  BarChart3,
  BookOpen,
  Database,
  FolderArchive,
  GitCompare,
  LayoutDashboard,
  PlayCircle,
  SlidersHorizontal,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  href: string;
  label: string;
  icon: LucideIcon;
  badge?: string;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const DASHBOARD_NAV_GROUPS: NavGroup[] = [
  {
    label: "Overview",
    items: [
      { href: "/", label: "Research Hub", icon: LayoutDashboard },
    ],
  },
  {
    label: "Data Pipeline",
    items: [
      { href: "/datasets", label: "Datasets & Benchmarks", icon: Database },
      { href: "/preprocessing", label: "Preprocessing", icon: SlidersHorizontal },
    ],
  },
  {
    label: "Core Algorithms",
    items: [
      { href: "/algorithms", label: "Algorithm Docs", icon: BookOpen },
      { href: "/experiments", label: "Experiments", icon: PlayCircle },
    ],
  },
  {
    label: "Research & Benchmarks",
    items: [
      { href: "/comparison", label: "Model Comparison", icon: GitCompare },
      { href: "/evaluation", label: "Evaluation", icon: BarChart3 },
      { href: "/sensitivity", label: "Sensitivity & Stability", icon: Activity },
    ],
  },
  {
    label: "Outputs",
    items: [
      { href: "/artifacts", label: "Artifacts", icon: FolderArchive },
    ],
  },
];
