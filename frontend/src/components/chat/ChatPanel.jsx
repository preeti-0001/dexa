import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, Zap, Bot, User, Mic, MicOff, Volume2 } from 'lucide-react'
import { chatAPI } from '../../lib/api'
import { useStore } from '../../lib/store'
import toast from 'react-hot-toast'

const SUGGESTIONS = [
  "What should I do today?",
  "I'm tired",
  "Add task: Review PRs",
  "Show my pending tasks",
  "I'm feeling energized and ready",
  "Defer the last task to tomorrow",
]

function Message({ msg }) {
  const isUser = msg.role === 'user'
  const [speaking, setSpeaking] = useState(false)

  const speak = async () => {
    if (speaking) return
    setSpeaking(true)
    try {
      const res = await chatAPI.tts(msg.content)
      const url = URL.createObjectURL(res.data)
      const audio = new Audio(url)
      audio.onended = () => { setSpeaking(false); URL.revokeObjectURL(url) }
      audio.play()
    } catch { setSpeaking(false) }
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 8, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}
    >
      {/* Avatar */}
      <div className={`w-8 h-8 rounded-xl flex-shrink-0 flex items-center justify-center ${
        isUser ? 'bg-glow-violet/20 border border-glow-violet/30' : 'bg-glow-cyan/20 border border-glow-cyan/30'
      }`}>
        {isUser ? <User className="w-4 h-4 text-glow-violet" /> : <Bot className="w-4 h-4 text-glow-cyan" />}
      </div>

      <div className={`max-w-[75%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed ${
          isUser
            ? 'bg-glow-violet/15 border border-glow-violet/20 text-white/90 rounded-tr-sm'
            : 'glass-raised border border-glow-cyan/10 text-white/85 rounded-tl-sm'
        }`}>
          {/* Render markdown-ish bold */}
          <span dangerouslySetInnerHTML={{
            __html: msg.content
              .replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>')
              .replace(/\n/g, '<br/>')
          }} />
        </div>

        {/* Action badge */}
        {msg.action_taken && (
          <span className="tag bg-glow-green/10 text-glow-green border border-glow-green/20">
            {msg.action_taken.replace(/_/g, ' ')}
          </span>
        )}

        {/* Data preview */}
        {msg.data && msg.action_taken === 'tasks_fetched' && Array.isArray(msg.data) && (
          <div className="w-full mt-1 space-y-1">
            {msg.data.slice(0, 4).map((task) => (
              <div key={task.id} className="px-3 py-1.5 rounded-lg bg-ink-800/60 border border-white/5 text-xs text-white/60 flex items-center gap-2">
                <span className={`w-1.5 h-1.5 rounded-full ${
                  task.task_type === 'deep_work' ? 'bg-glow-cyan' : 'bg-glow-amber'
                }`} />
                {task.title}
                <span className="ml-auto font-mono text-white/30">{task.difficulty}/10</span>
              </div>
            ))}
            {msg.data.length > 4 && (
              <p className="text-[10px] text-white/30 px-1">+{msg.data.length - 4} more</p>
            )}
          </div>
        )}

        {/* Energy update data */}
        {msg.data && msg.action_taken === 'energy_updated' && (
          <div className="px-3 py-2 rounded-lg bg-ink-800/60 border border-white/5 text-xs flex items-center gap-3">
            <Zap className="w-3 h-3 text-glow-amber" />
            <span className="text-white/60">Energy: {msg.data.energy_level}/10</span>
            <span className="text-white/60">Mode: {msg.data.current_mode?.replace('_', ' ')}</span>
          </div>
        )}

        <div className="flex items-center gap-2">
          <p className="text-[10px] text-white/20 px-1">
            {new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          </p>
          {!isUser && (
            <button
              onClick={speak}
              disabled={speaking}
              className="text-white/20 hover:text-glow-cyan transition-colors disabled:opacity-30"
            >
              <Volume2 className={`w-3 h-3 ${speaking ? 'text-glow-cyan animate-pulse' : ''}`} />
            </button>
          )}
        </div>
      </div>
    </motion.div>
  )
}

function TypingIndicator() {
  return (
    <div className="flex gap-3">
      <div className="w-8 h-8 rounded-xl bg-glow-cyan/20 border border-glow-cyan/30 flex items-center justify-center flex-shrink-0">
        <Bot className="w-4 h-4 text-glow-cyan" />
      </div>
      <div className="px-4 py-3 glass-raised rounded-2xl rounded-tl-sm border border-glow-cyan/10">
        <div className="flex gap-1.5 items-center">
          {[0, 1, 2].map(i => (
            <motion.div
              key={i}
              className="w-1.5 h-1.5 rounded-full bg-glow-cyan/60"
              animate={{ y: [0, -4, 0] }}
              transition={{ duration: 0.6, delay: i * 0.15, repeat: Infinity }}
            />
          ))}
        </div>
      </div>
    </div>
  )
}

export default function ChatPanel() {
  const [messages, setMessages] = useState([
    {
      id: '0',
      role: 'assistant',
      content: "Hey! I'm Dexa, your digital executive assistant. Tell me how you're feeling, add tasks, or ask what you should work on today. I'll handle the rest.",
      timestamp: new Date().toISOString()
    }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [recording, setRecording] = useState(false)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)
  const mediaRecorderRef = useRef(null)
  const chunksRef = useRef([])
  const { setTasks, addTask, setPersona } = useStore()

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const handleVoice = async () => {
    if (recording) {
      mediaRecorderRef.current?.stop()
      setRecording(false)
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const mr = new MediaRecorder(stream)
      chunksRef.current = []
      mr.ondataavailable = e => chunksRef.current.push(e.data)
      mr.onstop = async () => {
        stream.getTracks().forEach(t => t.stop())
        const blob = new Blob(chunksRef.current, { type: 'audio/wav' })
        setLoading(true)
        try {
          const res = await chatAPI.sendVoice(blob)
          const { reply, action_taken, data } = res.data
          if (action_taken === 'task_created' && data) addTask(data)
          if (action_taken === 'energy_updated' && data) setPersona(prev => ({ ...prev, ...data }))
          if (action_taken === 'tasks_fetched' && Array.isArray(data)) setTasks(data)
          setMessages(prev => [...prev, {
            id: Date.now().toString(), role: 'assistant', content: reply,
            action_taken, data, timestamp: new Date().toISOString()
          }])
        } catch { toast.error('Voice message failed') }
        finally { setLoading(false) }
      }
      mr.start()
      mediaRecorderRef.current = mr
      setRecording(true)
    } catch { toast.error('Microphone access denied') }
  }

  const send = async (text) => {
    const msg = text || input.trim()
    if (!msg || loading) return
    setInput('')

    const userMsg = { id: Date.now().toString(), role: 'user', content: msg, timestamp: new Date().toISOString() }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)

    try {
      const res = await chatAPI.send(msg)
      const { reply, action_taken, data } = res.data

      // Update store based on action
      if (action_taken === 'task_created' && data) addTask(data)
      if (action_taken === 'energy_updated' && data) {
        setPersona(prev => ({ ...prev, ...data }))
      }
      if (action_taken === 'tasks_fetched' && Array.isArray(data)) setTasks(data)

      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: reply,
        action_taken,
        data,
        timestamp: new Date().toISOString()
      }])
    } catch (err) {
      toast.error('Failed to reach Dexa')
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: "Sorry, I'm having trouble connecting right now. Please check the backend is running.",
        timestamp: new Date().toISOString()
      }])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  return (
    <div className="flex flex-col h-full max-h-screen">
      {/* Header */}
      <div className="border-b border-white/5 px-6 py-4 glass flex items-center gap-3 flex-shrink-0">
        <div className="w-8 h-8 rounded-xl bg-glow-cyan/20 border border-glow-cyan/30 flex items-center justify-center">
          <Bot className="w-4 h-4 text-glow-cyan" />
        </div>
        <div>
          <h2 className="font-display font-semibold text-white text-sm">Dexa</h2>
          <p className="text-xs text-white/30">Powered by LLaMA3 via Ollama</p>
        </div>
        <div className="ml-auto flex items-center gap-1.5">
          <div className="w-1.5 h-1.5 rounded-full bg-glow-green animate-pulse" />
          <span className="text-xs text-white/30">online</span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-6 py-5 space-y-5">
        <AnimatePresence initial={false}>
          {messages.map(msg => <Message key={msg.id} msg={msg} />)}
        </AnimatePresence>
        {loading && <TypingIndicator />}
        <div ref={bottomRef} />
      </div>

      {/* Suggestions */}
      {messages.length <= 2 && (
        <div className="px-6 pb-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map(s => (
            <button
              key={s}
              onClick={() => send(s)}
              className="text-xs px-3 py-1.5 rounded-full border border-white/10 text-white/40 hover:text-white hover:border-glow-cyan/30 hover:bg-glow-cyan/5 transition-all"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="px-6 pb-6 pt-3 flex-shrink-0">
        <div className="flex gap-3 items-end glass-raised rounded-2xl p-2 glow-border">
          <textarea
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }}
            placeholder="Tell Dexa something... ('I'm tired', 'Add task: write report', 'What should I do?')"
            rows={1}
            className="flex-1 bg-transparent text-sm text-white placeholder-white/20 resize-none outline-none px-2 py-1.5 font-body leading-relaxed"
            style={{ maxHeight: '120px' }}
          />
          <button
            onClick={handleVoice}
            disabled={loading && !recording}
            className={`w-9 h-9 rounded-xl flex items-center justify-center transition-all flex-shrink-0 disabled:opacity-30 disabled:cursor-not-allowed ${
              recording
                ? 'bg-red-500 text-white animate-pulse'
                : 'bg-white/5 border border-white/10 text-white/40 hover:text-white hover:border-glow-cyan/30'
            }`}
          >
            {recording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>
          <button
            onClick={() => send()}
            disabled={!input.trim() || loading}
            className="w-9 h-9 rounded-xl bg-glow-cyan text-ink-950 flex items-center justify-center hover:bg-glow-cyan/90 disabled:opacity-30 disabled:cursor-not-allowed transition-all flex-shrink-0 shadow-glow-sm"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-center text-[10px] text-white/15 mt-2 font-mono">ENTER to send · SHIFT+ENTER for new line</p>
      </div>
    </div>
  )
}
