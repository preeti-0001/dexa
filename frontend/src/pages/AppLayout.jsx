import { useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  LayoutDashboard, CheckSquare, Target, Calendar, 
  Activity, MessageSquare, LogOut, Zap, ChevronLeft, ChevronRight
} from 'lucide-react'
import { useStore } from '../lib/store'
import { tasksAPI, goalsAPI, activityAPI, personaAPI } from '../lib/api'
import Dashboard from './Dashboard'
import TasksPage from './TasksPage'
import GoalsPage from './GoalsPage'
import SchedulePage from './SchedulePage'
import ActivityPage from './ActivityPage'
import ChatPanel from '../components/chat/ChatPanel'

const NAV = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { id: 'chat', label: 'Chat with Dexa', icon: MessageSquare },
  { id: 'tasks', label: 'Tasks', icon: CheckSquare },
  { id: 'goals', label: 'Goals', icon: Target },
  { id: 'schedule', label: 'Schedule', icon: Calendar },
  { id: 'activity', label: 'Activity', icon: Activity },
]

const MODE_COLORS = {
  deep_work: 'text-glow-cyan',
  recovery: 'text-glow-violet',
  deadline: 'text-glow-amber',
  maintenance: 'text-glow-green',
}
const MODE_LABELS = {
  deep_work: '⚡ Deep Work',
  recovery: '🧘 Recovery',
  deadline: '🔥 Deadline',
  maintenance: '⚖️ Maintenance',
}

export default function AppLayout() {
  const { 
    user, logout, activeTab, setActiveTab, 
    setTasks, setGoals, setStats, setActivity, setPersona,
    persona, sidebarOpen, toggleSidebar
  } = useStore()

  useEffect(() => {
    const loadData = async () => {
      try {
        const [tasks, goals, stats, activity, p] = await Promise.all([
          tasksAPI.list(),
          goalsAPI.list(),
          activityAPI.stats(),
          activityAPI.list(30),
          personaAPI.get(),
        ])
        setTasks(tasks.data)
        setGoals(goals.data)
        setStats(stats.data)
        setActivity(activity.data)
        setPersona(p.data)
      } catch (e) {
        console.error('Data load error', e)
      }
    }
    loadData()
  }, [])

  const PAGE = {
    dashboard: Dashboard,
    tasks: TasksPage,
    goals: GoalsPage,
    schedule: SchedulePage,
    activity: ActivityPage,
    chat: ChatPanel,
  }
  const ActivePage = PAGE[activeTab] || Dashboard

  return (
    <div className="flex h-screen bg-ink-950 overflow-hidden scanline">
      {/* Sidebar */}
      <motion.aside
        initial={false}
        animate={{ width: sidebarOpen ? 240 : 68 }}
        className="flex flex-col glass border-r border-white/5 z-20 flex-shrink-0 overflow-hidden"
      >
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-5 border-b border-white/5">
          <div className="w-8 h-8 rounded-xl bg-glow-cyan/20 border border-glow-cyan/30 flex items-center justify-center flex-shrink-0">
            <span className="text-glow-cyan text-sm font-display font-bold">D</span>
          </div>
          <AnimatePresence>
            {sidebarOpen && (
              <motion.span
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -10 }}
                className="font-display text-lg font-bold text-white tracking-tight"
              >
                Dexa
              </motion.span>
            )}
          </AnimatePresence>
        </div>

        {/* Mode indicator */}
        {persona && sidebarOpen && (
          <div className="mx-3 mt-3 px-3 py-2 rounded-xl bg-ink-800/40 border border-white/5">
            <div className="flex items-center gap-2">
              <Zap className="w-3 h-3 text-glow-cyan flex-shrink-0" />
              <span className={`text-xs font-display font-semibold ${MODE_COLORS[persona.current_mode] || 'text-white'}`}>
                {MODE_LABELS[persona.current_mode] || persona.current_mode}
              </span>
            </div>
            <div className="flex items-center gap-1.5 mt-1.5">
              <div className="flex-1 h-1 bg-ink-700 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-glow-cyan rounded-full transition-all duration-500"
                  style={{ width: `${(persona.energy_level / 10) * 100}%` }}
                />
              </div>
              <span className="text-[10px] text-white/40 font-mono">{persona.energy_level}/10</span>
            </div>
          </div>
        )}

        {/* Nav */}
        <nav className="flex-1 px-2 py-3 space-y-0.5 overflow-y-auto">
          {NAV.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition-all duration-200 group
                ${activeTab === id 
                  ? 'bg-glow-cyan/10 text-glow-cyan border border-glow-cyan/20' 
                  : 'text-white/50 hover:text-white hover:bg-white/5'
                }`}
            >
              <Icon className="w-4 h-4 flex-shrink-0" />
              <AnimatePresence>
                {sidebarOpen && (
                  <motion.span
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -8 }}
                    className="font-body text-sm whitespace-nowrap"
                  >
                    {label}
                  </motion.span>
                )}
              </AnimatePresence>
            </button>
          ))}
        </nav>

        {/* User + logout */}
        <div className="border-t border-white/5 p-3 space-y-1">
          {sidebarOpen && (
            <div className="px-3 py-2">
              <p className="text-sm font-display font-semibold text-white truncate">{user?.name}</p>
              <p className="text-xs text-white/30 truncate">{user?.email}</p>
            </div>
          )}
          <button
            onClick={logout}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-white/40 hover:text-red-400 hover:bg-red-500/5 transition-all duration-200 text-sm"
          >
            <LogOut className="w-4 h-4 flex-shrink-0" />
            {sidebarOpen && <span>Logout</span>}
          </button>
        </div>
      </motion.aside>

      {/* Toggle button */}
      <button
        onClick={toggleSidebar}
        className="absolute left-0 top-1/2 -translate-y-1/2 z-30 ml-[2px] w-5 h-12 bg-ink-800 border border-white/10 rounded-r-lg flex items-center justify-center text-white/30 hover:text-white/60 transition-all"
        style={{ left: sidebarOpen ? '236px' : '64px', transition: 'left 0.3s' }}
      >
        {sidebarOpen ? <ChevronLeft className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
      </button>

      {/* Main content */}
      <main className="flex-1 overflow-hidden flex flex-col">
        <div className="flex-1 overflow-y-auto">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="h-full"
            >
              <ActivePage />
            </motion.div>
          </AnimatePresence>
        </div>
      </main>
    </div>
  )
}
