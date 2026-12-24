import { create } from "zustand";
import { persist } from "zustand/middleware";

interface WorkspaceState {
  sidebarCollapsed: boolean;
  activeDatasetId: string | null;
  activePreprocessingRunId: string | null;
  activeExperimentId: string | null;
  selectedOptimalK: number | null;
  toggleSidebar: () => void;
  setActiveDatasetId: (id: string | null) => void;
  setActivePreprocessingRunId: (id: string | null) => void;
  setActiveExperimentId: (id: string | null) => void;
  setSelectedOptimalK: (k: number | null) => void;
}

export const useWorkspaceStore = create<WorkspaceState>()(
  persist(
    (set) => ({
      sidebarCollapsed: false,
      activeDatasetId: null,
      activePreprocessingRunId: null,
      activeExperimentId: null,
      selectedOptimalK: null,
      toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      setActiveDatasetId: (id) =>
        set((s) => ({
          activeDatasetId: id,
          activePreprocessingRunId: s.activeDatasetId === id ? s.activePreprocessingRunId : null,
          selectedOptimalK: s.activeDatasetId === id ? s.selectedOptimalK : null,
        })),
      setActivePreprocessingRunId: (id) => set({ activePreprocessingRunId: id }),
      setActiveExperimentId: (id) => set({ activeExperimentId: id }),
      setSelectedOptimalK: (k) => set({ selectedOptimalK: k }),
    }),
    {
      name: "clusterlab-workspace-storage",
    }
  )
);