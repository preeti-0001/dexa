import { create } from 'zustand'

export const useStore = create((set, get) => ({
  // Auth
  user: JSON.parse(localStorage.getItem('dexa_user') || 'null'),
  token: localStorage.getItem('dexa_token'),
  setAuth: (user, token) => {
    localStorage.setItem('dexa_token', token)
    localStorage.setItem('dexa_user', JSON.stringify(user))
    set({ user, token })
  },
  logout: () => {
    localStorage.removeItem('dexa_token')
    localStorage.removeItem('dexa_user')
    set({ user: null, token: null })
  },

  // Persona
  persona: null,
  setPersona: (persona) => set({ persona }),

  // Tasks
  tasks: [],
  setTasks: (tasks) => set({ tasks }),
  addTask: (task) => set((s) => ({ tasks: [task, ...s.tasks] })),
  updateTask: (id, updates) => set((s) => ({
    tasks: s.tasks.map(t => t.id === id ? { ...t, ...updates } : t)
  })),
  removeTask: (id) => set((s) => ({ tasks: s.tasks.filter(t => t.id !== id) })),

  // Goals
  goals: [],
  setGoals: (goals) => set({ goals }),
  addGoal: (goal) => set((s) => ({ goals: [goal, ...s.goals] })),
  updateGoal: (id, updates) => set((s) => ({
    goals: s.goals.map(g => g.id === id ? { ...g, ...updates } : g)
  })),
  removeGoal: (id) => set((s) => ({ goals: s.goals.filter(g => g.id !== id) })),

  // Schedule
  schedule: null,
  setSchedule: (schedule) => set({ schedule }),

  // Stats
  stats: null,
  setStats: (stats) => set({ stats }),

  // Activity
  activity: [],
  setActivity: (activity) => set({ activity }),

  // UI
  sidebarOpen: true,
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  activeTab: 'dashboard',
  setActiveTab: (tab) => set({ activeTab: tab }),
}))
