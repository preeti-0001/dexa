import { useState } from 'react'
import { motion } from 'framer-motion'
import toast from 'react-hot-toast'
import { authAPI } from '../lib/api'
import { useStore } from '../lib/store'

export default function AuthPage() {
  const [mode, setMode] = useState('login')
  const [loading, setLoading] = useState(false)
  const [form, setForm] = useState({ email: '', password: '', name: '' })
  const { setAuth } = useStore()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const res = mode === 'login'
        ? await authAPI.login({ email: form.email, password: form.password })
        : await authAPI.register(form)
      setAuth(res.data.user, res.data.access_token)
      toast.success(`Welcome${mode === 'register' ? ', ' + res.data.user.name : ' back'}!`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-ink-950 flex items-center justify-center relative overflow-hidden">
      {/* Background orbs */}
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-glow-cyan/5 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-glow-violet/5 rounded-full blur-3xl pointer-events-none" />
      
      {/* Grid pattern */}
      <div className="absolute inset-0 opacity-[0.03]" style={{
        backgroundImage: 'linear-gradient(rgba(0,229,255,1) 1px, transparent 1px), linear-gradient(90deg, rgba(0,229,255,1) 1px, transparent 1px)',
        backgroundSize: '60px 60px'
      }} />

      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-sm px-4"
      >
        {/* Logo */}
        <div className="text-center mb-10">
          <div className="inline-flex items-center gap-2 mb-3">
            <div className="w-8 h-8 rounded-xl bg-glow-cyan/20 border border-glow-cyan/30 flex items-center justify-center">
              <span className="text-glow-cyan text-sm font-display font-bold">D</span>
            </div>
            <span className="font-display text-2xl font-bold tracking-tight text-white">Dexa</span>
          </div>
          <p className="text-white/40 text-sm font-body">Digital Executive Assistant</p>
        </div>

        <div className="glass-raised rounded-2xl p-7 glow-border">
          {/* Tab toggle */}
          <div className="flex bg-ink-800/50 rounded-xl p-1 mb-6">
            {['login', 'register'].map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`flex-1 py-2 text-sm font-display font-semibold rounded-lg transition-all duration-200 capitalize ${
                  mode === m
                    ? 'bg-glow-cyan text-ink-950 shadow-glow-sm'
                    : 'text-white/40 hover:text-white'
                }`}
              >
                {m}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div>
                <label className="block text-xs text-white/50 mb-1.5 font-display tracking-wider">NAME</label>
                <input
                  type="text"
                  placeholder="Alex"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  required
                  className="input-field"
                />
              </div>
            )}
            <div>
              <label className="block text-xs text-white/50 mb-1.5 font-display tracking-wider">EMAIL</label>
              <input
                type="email"
                placeholder="alex@example.com"
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                required
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-xs text-white/50 mb-1.5 font-display tracking-wider">PASSWORD</label>
              <input
                type="password"
                placeholder="••••••••"
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                required
                className="input-field"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="btn-primary w-full justify-center flex items-center gap-2 mt-2"
            >
              {loading ? (
                <span className="w-4 h-4 border-2 border-ink-950/40 border-t-ink-950 rounded-full animate-spin" />
              ) : null}
              {mode === 'login' ? 'Sign In' : 'Create Account'}
            </button>
          </form>
        </div>

        <p className="text-center text-white/20 text-xs mt-6 font-body">
          Understand → Organize → Decide → Remember → Improve
        </p>
      </motion.div>
    </div>
  )
}
