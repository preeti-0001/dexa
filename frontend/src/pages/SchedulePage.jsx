import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import { Calendar, RefreshCw, CheckCircle, Zap, Clock } from 'lucide-react'
import { scheduleAPI, personaAPI } from '../lib/api'
import { useStore } from '../lib/store'
import toast from 'react-hot-toast'

const BLOCK_STYLES = {
  deep_work: { bg: 'bg-glow-cyan/10', border: 'border-glow-cyan/20', dot: 'bg-glow-cyan', label: 'text-glow-cyan' },
  communication: { bg: 'bg-glow-violet/10', border: 'border-glow-violet/20', dot: 'bg-glow-violet', label: 'text-glow-violet' },
  admin: { bg: 'bg-glow-amber/10', border: 'border-glow-amber/20', dot: 'bg-glow-amber', label: 'text-glow-amber' },
  review: { bg: 'bg-glow-green/10', border: 'border-glow-green/20', dot: 'bg-glow-green', label: 'text-glow-green' },
  creative: { bg: 'bg-pink-500/10', border: 'border-pink-500/20', dot: 'bg-pink-400', label: 'text-pink-400' },
  break: { bg: 'bg-white/5', border: 'border-white/10', dot: 'bg-white/20', label: 'text-white/30' },
}

const STRATEGY_INFO = {
  deep_work: { emoji: '⚡', label: 'Deep Work Mode', desc: 'Maximum focus. 90-min blocks.' },
  recovery: { emoji: '🧘', label: 'Recovery Mode', desc: 'Light tasks only. Short blocks.' },
  deadline: { emoji: '🔥', label: 'Deadline Mode', desc: 'Priority tasks first.' },
  maintenance: { emoji: '⚖️', label: 'Maintenance Mode', desc: 'Balanced productive day.' },
}

const ENERGY_PRESETS = [
  { label: 'Exhausted', value: 2, mood: 'tired' },
  { label: 'Low', value: 4, mood: 'tired' },
  { label: 'OK', value: 6, mood: 'neutral' },
  { label: 'Good', value: 8, mood: 'focused' },
  { label: 'Peak', value: 10, mood: 'motivated' },
]

export default function SchedulePage() {
  const [schedule, setSchedule] = useState(null)
  const [loading, setLoading] = useState(true)
  const [regenerating, setRegenerating] = useState(false)
  const { persona, setPersona } = useStore()

  const load = async () => {
    setLoading(true)
    try {
      const res = await scheduleAPI.getToday()
      setSchedule(res.data)
    } catch { toast.error('Failed to load schedule') }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const handleRegenerate = async () => {
    setRegenerating(true)
    try {
      const res = await scheduleAPI.regenerate()
      setSchedule(res.data)
      toast.success('Schedule regenerated!')
    } catch { toast.error('Failed to regenerate') }
    finally { setRegenerating(false) }
  }

  const handleCompleteBlock = async (taskId) => {
    if (!taskId) return
    try {
      await scheduleAPI.completeBlock(taskId)
      setSchedule(prev => ({
        ...prev,
        time_blocks: prev.time_blocks.map(b =>
          b.task_id === taskId ? { ...b, status: 'completed' } : b
        )
      }))
      toast.success('Block completed! ✅')
    } catch { toast.error('Failed to complete block') }
  }

  const handleEnergyUpdate = async (value, mood) => {
    try {
      const res = await personaAPI.updateEnergy({ energy_level: value, mood })
      setPersona(prev => ({ ...prev, ...res.data }))
      await handleRegenerate()
    } catch { toast.error('Failed to update energy') }
  }

  const info = STRATEGY_INFO[schedule?.strategy] || STRATEGY_INFO.maintenance
  const completed = schedule?.time_blocks?.filter(b => b.status === 'completed').length || 0
  const total = schedule?.time_blocks?.filter(b => b.block_type !== 'break').length || 0

  return (
    <div className="p-6 max-w-3xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-display font-bold text-white">Today's Schedule</h1>
          <p className="text-white/40 text-sm mt-0.5">
            {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
          </p>
        </div>
        <button
          onClick={handleRegenerate}
          disabled={regenerating}
          className="btn-ghost flex items-center gap-2"
        >
          <RefreshCw className={`w-4 h-4 ${regenerating ? 'animate-spin' : ''}`} />
          Regenerate
        </button>
      </div>

      {/* Energy quick-set */}
      <div className="glass rounded-xl p-4 mb-5">
        <p className="text-xs text-white/40 mb-3 font-display tracking-wider">HOW ARE YOU FEELING?</p>
        <div className="flex gap-2 flex-wrap">
          {ENERGY_PRESETS.map(({ label, value, mood }) => (
            <button
              key={label}
              onClick={() => handleEnergyUpdate(value, mood)}
              className={`text-xs px-3 py-1.5 rounded-full border transition-all ${
                persona?.energy_level === value
                  ? 'bg-glow-cyan text-ink-950 border-glow-cyan font-semibold'
                  : 'border-white/10 text-white/50 hover:border-white/30 hover:text-white'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="w-8 h-8 border-2 border-glow-cyan/20 border-t-glow-cyan rounded-full animate-spin" />
        </div>
      ) : schedule ? (
        <>
          {/* Strategy card */}
          <motion.div
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            className="glass-raised rounded-2xl p-5 glow-border mb-5"
          >
            <div className="flex items-center justify-between">
              <div>
                <p className="font-display font-bold text-white text-lg">
                  {info.emoji} {info.label}
                </p>
                <p className="text-white/40 text-sm">{info.desc}</p>
              </div>
              <div className="text-right">
                <p className="text-2xl font-display font-bold text-glow-cyan">{completed}/{total}</p>
                <p className="text-xs text-white/30">completed</p>
              </div>
            </div>

            {/* Progress bar */}
            <div className="mt-4 h-1.5 bg-ink-800 rounded-full overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: total > 0 ? `${(completed / total) * 100}%` : '0%' }}
                transition={{ duration: 0.8, ease: 'easeOut' }}
                className="h-full bg-glow-cyan rounded-full"
              />
            </div>

            <div className="flex items-center gap-4 mt-3 text-xs text-white/30">
              <span className="flex items-center gap-1">
                <Zap className="w-3 h-3" /> Energy {schedule.persona_snapshot?.energy_level}/10
              </span>
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3" /> Load score: {schedule.total_load_score}
              </span>
            </div>
          </motion.div>

          {/* Time blocks */}
          <div className="space-y-2">
            {schedule.time_blocks?.map((block, i) => {
              const style = BLOCK_STYLES[block.block_type] || BLOCK_STYLES.deep_work
              const isDone = block.status === 'completed'
              return (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -8 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: i * 0.04 }}
                  className={`flex items-center gap-4 p-4 rounded-xl border transition-all
                    ${isDone ? 'opacity-50 bg-white/2' : `${style.bg} ${style.border}`}
                  `}
                >
                  {/* Time */}
                  <div className="w-20 text-right flex-shrink-0">
                    <p className="text-xs font-mono text-white/50">{block.start_time}</p>
                    <p className="text-[10px] font-mono text-white/25">{block.end_time}</p>
                  </div>

                  {/* Dot */}
                  <div className={`w-2 h-2 rounded-full flex-shrink-0 ${isDone ? 'bg-glow-green' : style.dot}`} />

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <p className={`text-sm font-body ${isDone ? 'line-through text-white/30' : 'text-white/85'}`}>
                      {block.task_title}
                    </p>
                    <p className={`text-[10px] capitalize ${style.label}`}>
                      {block.block_type.replace('_', ' ')}
                    </p>
                  </div>

                  {/* Complete button */}
                  {!isDone && block.task_id && (
                    <button
                      onClick={() => handleCompleteBlock(block.task_id)}
                      className="w-7 h-7 rounded-lg border border-white/10 flex items-center justify-center text-white/30 hover:border-glow-green/40 hover:text-glow-green hover:bg-glow-green/10 transition-all flex-shrink-0"
                    >
                      <CheckCircle className="w-4 h-4" />
                    </button>
                  )}
                  {isDone && <CheckCircle className="w-4 h-4 text-glow-green flex-shrink-0" />}
                </motion.div>
              )
            })}
          </div>
        </>
      ) : (
        <div className="text-center py-16 text-white/20">
          <Calendar className="w-12 h-12 mx-auto mb-3 opacity-20" />
          <p>No schedule generated yet. Click Regenerate.</p>
        </div>
      )}
    </div>
  )
}
