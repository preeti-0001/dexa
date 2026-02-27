import { useEffect } from 'react'
import { motion } from 'framer-motion'
import { Activity, BarChart2 } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { useStore } from '../lib/store'
import { activityAPI } from '../lib/api'
import { formatDistanceToNow, format } from 'date-fns'

const EVENT_ICONS = {
  task_completed: { icon: '✅', color: 'text-glow-green', bg: 'bg-glow-green/10' },
  task_created: { icon: '➕', color: 'text-glow-cyan', bg: 'bg-glow-cyan/10' },
  task_deferred: { icon: '↩️', color: 'text-glow-amber', bg: 'bg-glow-amber/10' },
  task_skipped: { icon: '⏭️', color: 'text-white/40', bg: 'bg-white/5' },
  energy_update: { icon: '⚡', color: 'text-glow-amber', bg: 'bg-glow-amber/10' },
  goal_created: { icon: '🎯', color: 'text-glow-violet', bg: 'bg-glow-violet/10' },
  goal_completed: { icon: '🏆', color: 'text-glow-green', bg: 'bg-glow-green/10' },
  schedule_generated: { icon: '📅', color: 'text-glow-cyan', bg: 'bg-glow-cyan/10' },
  chat_message: { icon: '💬', color: 'text-white/40', bg: 'bg-white/5' },
  mode_switched: { icon: '🔄', color: 'text-glow-violet', bg: 'bg-glow-violet/10' },
}

const CustomTooltip = ({ active, payload }) => {
  if (active && payload?.length) {
    return (
      <div className="glass-raised px-3 py-2 rounded-xl border border-white/10 text-xs">
        <p className="text-white font-display font-semibold">{payload[0].value}</p>
        <p className="text-white/40">{payload[0].payload.name}</p>
      </div>
    )
  }
  return null
}

export default function ActivityPage() {
  const { activity, stats, setActivity, setStats } = useStore()

  useEffect(() => {
    Promise.all([activityAPI.list(50), activityAPI.stats()])
      .then(([a, s]) => { setActivity(a.data); setStats(s.data) })
      .catch(() => {})
  }, [])

  // Build chart data from weekly events
  const chartData = stats?.weekly_events
    ? Object.entries(stats.weekly_events)
        .filter(([k]) => k !== 'chat_message')
        .map(([k, v]) => ({ name: k.replace(/_/g, ' '), value: v, key: k }))
        .sort((a, b) => b.value - a.value)
        .slice(0, 8)
    : []

  const CHART_COLORS = ['#00E5FF', '#8B5CF6', '#10B981', '#F59E0B', '#EF4444']

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-display font-bold text-white">Activity Log</h1>
        <p className="text-white/40 text-sm mt-0.5">Your complete history</p>
      </div>

      {/* Stats overview */}
      {stats && (
        <div className="grid grid-cols-4 gap-3 mb-6">
          {[
            { label: 'Total Tasks', value: stats.total_tasks },
            { label: 'Completed', value: stats.completed_tasks, color: 'text-glow-green' },
            { label: 'Active Goals', value: stats.active_goals, color: 'text-glow-violet' },
            { label: 'Completion', value: `${stats.completion_rate}%`, color: 'text-glow-cyan' },
          ].map(({ label, value, color }, i) => (
            <motion.div
              key={label}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className="glass rounded-xl p-4 text-center"
            >
              <p className={`text-xl font-display font-bold ${color || 'text-white'}`}>{value}</p>
              <p className="text-xs text-white/40 mt-0.5">{label}</p>
            </motion.div>
          ))}
        </div>
      )}

      {/* Chart */}
      {chartData.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="glass rounded-2xl p-5 mb-6"
        >
          <div className="section-title flex items-center gap-2 mb-4">
            <BarChart2 className="w-3 h-3" /> Weekly Activity Breakdown
          </div>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={chartData} barSize={28}>
              <XAxis dataKey="name" tick={{ fill: 'rgba(255,255,255,0.3)', fontSize: 10, fontFamily: 'JetBrains Mono' }} axisLine={false} tickLine={false} />
              <YAxis hide />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
              <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                {chartData.map((_, i) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} fillOpacity={0.8} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </motion.div>
      )}

      {/* Log timeline */}
      <div className="glass rounded-2xl p-5">
        <div className="section-title flex items-center gap-2 mb-4">
          <Activity className="w-3 h-3" /> Event Timeline
        </div>

        {activity.length === 0 ? (
          <p className="text-center text-white/20 py-8">No activity yet. Start using Dexa!</p>
        ) : (
          <div className="space-y-1">
            {activity.map((log, i) => {
              const meta = EVENT_ICONS[log.event_type] || { icon: '•', color: 'text-white/30', bg: 'bg-white/5' }
              const title = log.payload?.task_title || log.payload?.goal_title || log.event_type.replace(/_/g, ' ')
              const detail = log.payload?.mood ? `Energy ${log.payload.energy_level}/10 · ${log.payload.mood}` :
                             log.payload?.new_mode ? `→ ${log.payload.new_mode}` : null
              return (
                <motion.div
                  key={log.id}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: Math.min(i * 0.02, 0.4) }}
                  className="flex items-center gap-3 py-2.5 border-b border-white/5 last:border-0 hover:bg-white/2 rounded-lg px-2 transition-all"
                >
                  <div className={`w-7 h-7 rounded-lg ${meta.bg} flex items-center justify-center text-sm flex-shrink-0`}>
                    {meta.icon}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className={`text-xs font-body capitalize truncate ${meta.color}`}>{title}</p>
                    {detail && <p className="text-[10px] text-white/25">{detail}</p>}
                  </div>
                  <div className="text-right flex-shrink-0">
                    <p className="text-[10px] text-white/25 font-mono">
                      {formatDistanceToNow(new Date(log.timestamp), { addSuffix: true })}
                    </p>
                    <p className="text-[10px] text-white/15">
                      {format(new Date(log.timestamp), 'HH:mm')}
                    </p>
                  </div>
                </motion.div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
