import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Plus, CheckSquare, Trash2, Clock, ChevronRight } from 'lucide-react'
import { useStore } from '../lib/store'
import { tasksAPI } from '../lib/api'
import toast from 'react-hot-toast'

const TYPE_COLORS = {
  deep_work: 'bg-glow-cyan/10 text-glow-cyan border-glow-cyan/20',
  communication: 'bg-glow-violet/10 text-glow-violet border-glow-violet/20',
  admin: 'bg-glow-amber/10 text-glow-amber border-glow-amber/20',
  review: 'bg-glow-green/10 text-glow-green border-glow-green/20',
  creative: 'bg-pink-500/10 text-pink-400 border-pink-500/20',
}

const STATUS_FILTERS = ['all', 'pending', 'in_progress', 'completed', 'deferred']

function TaskCard({ task, onComplete, onDefer, onDelete }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, x: -20 }}
      className="glass rounded-xl border border-white/5 hover:border-white/10 transition-all overflow-hidden"
    >
      <div
        className="flex items-center gap-3 p-4 cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        {/* Complete checkbox */}
        <button
          onClick={(e) => { e.stopPropagation(); onComplete(task.id) }}
          className={`w-5 h-5 rounded-md border flex items-center justify-center flex-shrink-0 transition-all
            ${task.status === 'completed'
              ? 'bg-glow-green border-glow-green text-ink-950'
              : 'border-white/20 hover:border-glow-green/50'
            }`}
        >
          {task.status === 'completed' && <CheckSquare className="w-3 h-3" />}
        </button>

        {/* Difficulty dot */}
        <div
          className="w-2 h-2 rounded-full flex-shrink-0"
          style={{
            backgroundColor: `hsl(${120 - (task.difficulty / 10) * 120}, 70%, 55%)`
          }}
        />

        <p className={`flex-1 text-sm font-body ${task.status === 'completed' ? 'line-through text-white/30' : 'text-white/85'}`}>
          {task.title}
        </p>

        <div className="flex items-center gap-2 flex-shrink-0">
          {task.estimated_minutes && (
            <span className="flex items-center gap-1 text-[10px] text-white/30 font-mono">
              <Clock className="w-3 h-3" />{task.estimated_minutes}m
            </span>
          )}
          <span className={`tag border ${TYPE_COLORS[task.task_type] || 'bg-white/5 text-white/40 border-white/10'}`}>
            {task.task_type?.replace('_', ' ')}
          </span>
          <ChevronRight className={`w-3 h-3 text-white/20 transition-transform ${expanded ? 'rotate-90' : ''}`} />
        </div>
      </div>

      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="px-4 pb-4 border-t border-white/5"
          >
            <div className="pt-3 flex items-center justify-between">
              <div className="flex items-center gap-3 text-xs text-white/40">
                <span>Difficulty: <span className="text-white/60">{task.difficulty}/10</span></span>
                {task.tags?.length > 0 && (
                  <span className="flex gap-1">
                    {task.tags.map(t => <span key={t} className="px-2 py-0.5 rounded-full bg-white/5 text-white/40">#{t}</span>)}
                  </span>
                )}
              </div>
              <div className="flex items-center gap-2">
                {task.status !== 'deferred' && task.status !== 'completed' && (
                  <button
                    onClick={() => onDefer(task.id)}
                    className="text-xs px-3 py-1.5 rounded-lg bg-glow-amber/10 text-glow-amber border border-glow-amber/20 hover:bg-glow-amber/20 transition-all"
                  >
                    Defer
                  </button>
                )}
                <button
                  onClick={() => onDelete(task.id)}
                  className="text-xs px-3 py-1.5 rounded-lg bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 transition-all flex items-center gap-1"
                >
                  <Trash2 className="w-3 h-3" /> Delete
                </button>
              </div>
            </div>
            {task.description && <p className="text-xs text-white/40 mt-2">{task.description}</p>}
            {task.subtasks?.length > 0 && (
              <div className="mt-3 space-y-1">
                {task.subtasks.map((st, i) => (
                  <div key={i} className="flex items-center gap-2 text-xs text-white/50">
                    <div className={`w-1.5 h-1.5 rounded-full ${st.completed ? 'bg-glow-green' : 'bg-white/20'}`} />
                    <span className={st.completed ? 'line-through text-white/25' : ''}>{st.title}</span>
                  </div>
                ))}
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}

export default function TasksPage() {
  const { tasks, updateTask, removeTask, addTask } = useStore()
  const [filter, setFilter] = useState('pending')
  const [showAdd, setShowAdd] = useState(false)
  const [newTask, setNewTask] = useState({ title: '', description: '', estimated_minutes: '' })
  const [adding, setAdding] = useState(false)

  const filtered = filter === 'all' ? tasks : tasks.filter(t => t.status === filter)

  const handleComplete = async (id) => {
    try {
      await tasksAPI.update(id, { status: 'completed' })
      updateTask(id, { status: 'completed' })
      toast.success('Task completed! 🎉')
    } catch { toast.error('Failed to update task') }
  }

  const handleDefer = async (id) => {
    try {
      await tasksAPI.update(id, { status: 'deferred' })
      updateTask(id, { status: 'deferred' })
      toast('Task deferred to tomorrow ↩️')
    } catch { toast.error('Failed to defer task') }
  }

  const handleDelete = async (id) => {
    try {
      await tasksAPI.delete(id)
      removeTask(id)
      toast.success('Task deleted')
    } catch { toast.error('Failed to delete task') }
  }

  const handleAdd = async () => {
    if (!newTask.title.trim()) return
    setAdding(true)
    try {
      const res = await tasksAPI.create({
        title: newTask.title,
        description: newTask.description || undefined,
        estimated_minutes: newTask.estimated_minutes ? parseInt(newTask.estimated_minutes) : undefined,
      })
      addTask(res.data)
      setNewTask({ title: '', description: '', estimated_minutes: '' })
      setShowAdd(false)
      toast.success('Task created ✅')
    } catch { toast.error('Failed to create task') } finally { setAdding(false) }
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-display font-bold text-white">Tasks</h1>
          <p className="text-white/40 text-sm mt-0.5">{filtered.length} {filter === 'all' ? 'total' : filter}</p>
        </div>
        <button onClick={() => setShowAdd(!showAdd)} className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" /> Add Task
        </button>
      </div>

      {/* Add form */}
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
                placeholder="Task title..."
                value={newTask.title}
                onChange={e => setNewTask({ ...newTask, title: e.target.value })}
                onKeyDown={e => e.key === 'Enter' && handleAdd()}
                className="input-field"
              />
              <div className="flex gap-3">
                <input
                  placeholder="Description (optional)"
                  value={newTask.description}
                  onChange={e => setNewTask({ ...newTask, description: e.target.value })}
                  className="input-field flex-1"
                />
                <input
                  placeholder="Minutes"
                  type="number"
                  value={newTask.estimated_minutes}
                  onChange={e => setNewTask({ ...newTask, estimated_minutes: e.target.value })}
                  className="input-field w-28"
                />
              </div>
              <div className="flex justify-end gap-2">
                <button onClick={() => setShowAdd(false)} className="btn-ghost">Cancel</button>
                <button onClick={handleAdd} disabled={adding} className="btn-primary">
                  {adding ? 'Scoring with AI...' : 'Create'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Filters */}
      <div className="flex gap-2 mb-5 flex-wrap">
        {STATUS_FILTERS.map(f => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`text-xs px-3 py-1.5 rounded-full font-display capitalize transition-all ${
              filter === f
                ? 'bg-glow-cyan text-ink-950 font-semibold'
                : 'border border-white/10 text-white/40 hover:text-white hover:border-white/20'
            }`}
          >
            {f}
          </button>
        ))}
      </div>

      {/* Task list */}
      <AnimatePresence>
        {filtered.length === 0 ? (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center py-16 text-white/20">
            <CheckSquare className="w-12 h-12 mx-auto mb-3 opacity-20" />
            <p>No {filter} tasks. Add one via the button above or chat with Dexa.</p>
          </motion.div>
        ) : (
          <div className="space-y-2">
            {filtered.map((task, i) => (
              <motion.div key={task.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.03 }}>
                <TaskCard
                  task={task}
                  onComplete={handleComplete}
                  onDefer={handleDefer}
                  onDelete={handleDelete}
                />
              </motion.div>
            ))}
          </div>
        )}
      </AnimatePresence>
    </div>
  )
}
