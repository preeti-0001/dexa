import { useEffect } from 'react'
import { motion } from 'framer-motion'
import { CheckSquare, Target, Zap, TrendingUp, Clock, Activity } from 'lucide-react'
import { useStore } from '../lib/store'
import { activityAPI, personaAPI } from '../lib/api'
import { formatDistanceToNow } from 'date-fns'

const EVENT_ICONS = {
  task_completed: '✅',
  task_created: '➕',
  task_deferred: '↩️',
  task_skipped: '⏭️',
  energy_update: '⚡',
  goal_created: '🎯',
  goal_completed: '🏆',
  schedule_generated: '📅',
  chat_message: '💬',
  mode_switched: '🔄',
}

function StatCard({ icon: Icon, label, value, sub, color = 'glow-cyan', delay = 0 }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay }}
      className="glass-raised rounded-2xl p-5 border border-white/5 hover:border-white/10 transition-all"
    >
      <div className={`w-9 h-9 rounded-xl bg-${color}/10 border border-${color}/20 flex items-center justify-center mb-4`}>
        <Icon className={`w-4 h-4 text-${color}`} />
      </div>
      <p className="text-2xl font-display font-bold text-white">{value}</p>
      <p className="text-sm text-white/50 mt-0.5">{label}</p>
      {sub && <p className="text-xs text-white/30 mt-1">{sub}</p>}
    </motion.div>
  )
}

export default function Dashboard() {
  const { stats, activity, tasks, goals, persona, setStats, setActivity, setPersona } = useStore()

  useEffect(() => {
    Promise.all([activityAPI.stats(), activityAPI.list(20), personaAPI.get()])
      .then(([s, a, p]) => {
        setStats(s.data)
        setActivity(a.data)
        setPersona(p.data)
      }).catch(() => {})
  }, [])

  const recentTasks = tasks.filter(t => t.status === 'pending').slice(0, 5)

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-xs text-white/30 font-mono mb-1"
        >
          {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
        </motion.p>
        <motion.h1
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-3xl font-display font-bold text-white"
        >
          Good {new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'}
        </motion.h1>
        {persona && (
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1, transition: { delay: 0.1 } }}
            className="text-white/40 text-sm mt-1"
          >
            Energy {persona.energy_level}/10 · {persona.mood} · {persona.current_mode?.replace('_', ' ')} mode
          </motion.p>
        )}
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard icon={CheckSquare} label="Pending Tasks" value={stats?.pending_tasks ?? '—'} color="glow-cyan" delay={0} />
        <StatCard icon={Target} label="Active Goals" value={stats?.active_goals ?? '—'} color="glow-violet" delay={0.05} />
        <StatCard icon={TrendingUp} label="Completion Rate" value={stats ? `${stats.completion_rate}%` : '—'} sub={`${stats?.completed_tasks ?? 0} completed`} color="glow-green" delay={0.1} />
        <StatCard icon={Zap} label="Energy Level" value={persona ? `${persona.energy_level}/10` : '—'} sub={persona?.mood || ''} color="glow-amber" delay={0.15} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pending tasks */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="glass rounded-2xl p-5"
        >
          <div className="section-title flex items-center gap-2">
            <Clock className="w-3 h-3" /> Upcoming Tasks
          </div>
          {recentTasks.length === 0 ? (
            <p className="text-white/30 text-sm py-4 text-center">No pending tasks — add some via chat!</p>
          ) : (
            <div className="space-y-2">
              {recentTasks.map((task, i) => (
                <motion.div
                  key={task.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.2 + i * 0.05 }}
                  className="flex items-center gap-3 p-3 rounded-xl bg-ink-800/40 hover:bg-ink-800/70 transition-all group"
                >
                  <div className={`w-2 h-2 rounded-full flex-shrink-0 ${
                    task.task_type === 'deep_work' ? 'bg-glow-cyan' :
                    task.task_type === 'communication' ? 'bg-glow-violet' :
                    task.task_type === 'admin' ? 'bg-glow-amber' : 'bg-glow-green'
                  }`} />
                  <p className="text-sm text-white/80 flex-1 truncate">{task.title}</p>
                  <span className="text-[10px] text-white/30 font-mono">{task.difficulty}/10</span>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>

        {/* Recent activity */}
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25 }}
          className="glass rounded-2xl p-5"
        >
          <div className="section-title flex items-center gap-2">
            <Activity className="w-3 h-3" /> Recent Activity
          </div>
          {activity.length === 0 ? (
            <p className="text-white/30 text-sm py-4 text-center">No activity yet</p>
          ) : (
            <div className="space-y-2">
              {activity.slice(0, 6).map((log, i) => (
                <motion.div
                  key={log.id}
                  initial={{ opacity: 0, x: 8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.25 + i * 0.05 }}
                  className="flex items-center gap-3 py-2 border-b border-white/5 last:border-0"
                >
                  <span className="text-base">{EVENT_ICONS[log.event_type] || '•'}</span>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs text-white/70 truncate">
                      {log.payload?.task_title || log.payload?.goal_title || log.event_type.replace(/_/g, ' ')}
                    </p>
                    <p className="text-[10px] text-white/30">
                      {formatDistanceToNow(new Date(log.timestamp), { addSuffix: true })}
                    </p>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>
      </div>
    </div>
  )
}
