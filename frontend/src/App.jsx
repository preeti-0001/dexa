import { Routes, Route, Navigate } from 'react-router-dom'
import { useStore } from './lib/store'
import AuthPage from './pages/AuthPage'
import AppLayout from './pages/AppLayout'

function App() {
  const { user } = useStore()
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" /> : <AuthPage />} />
      <Route path="/*" element={user ? <AppLayout /> : <Navigate to="/login" />} />
    </Routes>
  )
}

export default App
