import { create } from 'zustand';

interface GroupState {
  selectedGroupId: string | null;
  setSelectedGroupId: (id: string | null) => void;
}

export const useGroupStore = create<GroupState>((set) => ({
  selectedGroupId: null,
  setSelectedGroupId: (id) => set({ selectedGroupId: id }),
}));
