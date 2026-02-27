import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Plus, Target, Trash2, CheckCircle } from 'lucide-react'
import { useStore } from '../lib/store'
import { goalsAPI } from '../lib/api'
import toast from 'react-hot-toast'

const PRIORITY_LABELS = { 1: 'Critical', 2: 'High', 3: 'Medium', 4: 'Low', 5: 'Someday' }
const PRIORITY_COLORS = {
  1: 'text-red-400 bg-red-500/10 border-red-500/20',
  2: 'text-glow-amber bg-glow-amber/10 border-glow-amber/20',
  3: 'text-glow-cyan bg-glow-cyan/10 border-glow-cyan/20',
  4: 'text-glow-green bg-glow-green/10 border-glow-green/20',
  5: 'text-white/40 bg-white/5 border-white/10',
}

function GoalCard({ goal, onComplete, onDelete }) {
  const taskCount = goal.task_ids?.length || 0
  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.95 }}
      className="glass rounded-2xl p-5 border border-white/5 hover:border-white/10 transition-all group"
    >
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-3 flex-1 min-w-0">
          <div className="w-10 h-10 rounded-xl bg-glow-violet/10 border border-glow-violet/20 flex items-center justify-center flex-shrink-0">
            <Target className="w-4 h-4 text-glow-violet" />
          </div>
          <div className="min-w-0">
            <h3 className="font-display font-semibold text-white text-sm truncate">{goal.title}</h3>
            {goal.description && <p className="text-xs text-white/40 truncate mt-0.5">{goal.description}</p>}
          </div>
        </div>
        <span className={`tag border flex-shrink-0 ${PRIORITY_COLORS[goal.priority] || PRIORITY_COLORS[3]}`}>
          {PRIORITY_LABELS[goal.priority] || 'Medium'}
        </span>
      </div>

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3 text-xs text-white/30">
          <span>{taskCount} task{taskCount !== 1 ? 's' : ''}</span>
          {goal.clarity_score && <span>Clarity: {goal.clarity_score}%</span>}
          {goal.tags?.length > 0 && (
            <div className="flex gap-1">
              {goal.tags.slice(0, 3).map(t => (
                <span key={t} className="px-2 py-0.5 rounded-full bg-white/5">#{t}</span>
              ))}
            </div>
          )}
        </div>
        <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-all">
          <button
            onClick={() => onComplete(goal.id)}
            className="text-xs px-3 py-1.5 rounded-lg bg-glow-green/10 text-glow-green border border-glow-green/20 hover:bg-glow-green/20 transition-all flex items-center gap-1"
          >
            <CheckCircle className="w-3 h-3" /> Complete
          </button>
          <button
            onClick={() => onDelete(goal.id)}
            className="text-xs px-3 py-1.5 rounded-lg bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 transition-all"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      </div>
    </motion.div>
  )
}

export default function GoalsPage() {
  const { goals, addGoal, updateGoal, removeGoal } = useStore()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({ title: '', description: '', priority: 3, tags: '' })
  const [adding, setAdding] = useState(false)

  const activeGoals = goals.filter(g => g.status === 'active')
  const completedGoals = goals.filter(g => g.status === 'completed')

  const handleAdd = async () => {
    if (!form.title.trim()) return
    setAdding(true)
    try {
      const res = await goalsAPI.create({
        title: form.title,
        description: form.description || undefined,
        priority: form.priority,
        tags: form.tags ? form.tags.split(',').map(t => t.trim()).filter(Boolean) : [],
      })
      addGoal(res.data)
      setForm({ title: '', description: '', priority: 3, tags: '' })
      setShowAdd(false)
      toast.success('Goal created 🎯')
    } catch { toast.error('Failed to create goal') } finally { setAdding(false) }
  }

  const handleComplete = async (id) => {
    try {
      await goalsAPI.update(id, { status: 'completed' })
      updateGoal(id, { status: 'completed' })
      toast.success('Goal completed! 🏆')
    } catch { toast.error('Failed to update goal') }
  }

  const handleDelete = async (id) => {
    try {
      await goalsAPI.delete(id)
      removeGoal(id)
      toast.success('Goal deleted')
    } catch { toast.error('Failed to delete goal') }
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-display font-bold text-white">Goals</h1>
          <p className="text-white/40 text-sm mt-0.5">{activeGoals.length} active</p>
        </div>
        <button onClick={() => setShowAdd(!showAdd)} className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" /> New Goal
        </button>
      </div>

      <AnimatePresence>
        {showAdd && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden mb-5"
          >
            <div className="glass-raised rounded-2xl p-5 glow-border space-y-3">
              <input
                autoFocus
                placeholder="Goal title..."
                value={form.title}
                onChange={e => setForm({ ...form, title: e.target.value })}
                className="input-field"
              />
              <textarea
                placeholder="Description (optional)"
                value={form.description}
                onChange={e => setForm({ ...form, description: e.target.value })}
                rows={2}
                className="input-field resize-none"
              />
              <div className="flex gap-3">
                <div className="flex-1">
                  <label className="text-xs text-white/40 mb-1 block">Priority</label>
                  <select
                    value={form.priority}
                    onChange={e => setForm({ ...form, priority: parseInt(e.target.value) })}
                    className="input-field"
                  >
                    {[1,2,3,4,5].map(p => <option key={p} value={p}>{PRIORITY_LABELS[p]}</option>)}
                  </select>
                </div>
                <div className="flex-1">
                  <label className="text-xs text-white/40 mb-1 block">Tags (comma-separated)</label>
                  <input
                    placeholder="work, robotics, research"
                    value={form.tags}
                    onChange={e => setForm({ ...form, tags: e.target.value })}
                    className="input-field"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-2">
                <button onClick={() => setShowAdd(false)} className="btn-ghost">Cancel</button>
                <button onClick={handleAdd} disabled={adding} className="btn-primary">
                  {adding ? 'Creating...' : 'Create Goal'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {activeGoals.length === 0 && !showAdd ? (
        <div className="text-center py-16 text-white/20">
          <Target className="w-12 h-12 mx-auto mb-3 opacity-20" />
          <p>No active goals. Create one above or tell Dexa in chat.</p>
        </div>
      ) : (
        <div className="space-y-3">
          <AnimatePresence>
            {activeGoals.map((goal, i) => (
              <motion.div key={goal.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}>
                <GoalCard goal={goal} onComplete={handleComplete} onDelete={handleDelete} />
              </motion.div>
            ))}
          </AnimatePresence>
        </div>
      )}

      {completedGoals.length > 0 && (
        <div className="mt-8">
          <p className="section-title">Completed</p>
          <div className="space-y-2 opacity-50">
            {completedGoals.map(goal => (
              <div key={goal.id} className="glass rounded-xl p-4 flex items-center gap-3">
                <CheckCircle className="w-4 h-4 text-glow-green flex-shrink-0" />
                <span className="text-sm text-white/60 line-through">{goal.title}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
