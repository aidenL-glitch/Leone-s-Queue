import { useEffect, useState } from 'react'
import { api, setToken } from '../services/api'

export function DashboardPage() {
  const [token, setTokenState] = useState(localStorage.getItem('token') || '')
  const [queue, setQueue] = useState([])
  const [appointments, setAppointments] = useState([])
  const [fees, setFees] = useState([])

  useEffect(() => {
    if (token) {
      setToken(token)
      localStorage.setItem('token', token)
      loadData()
    }
  }, [token])

  const login = async () => {
    const { data } = await api.post('/auth/login', { username: 'admin', password: 'admin123' })
    setTokenState(data.access_token)
  }

  const loadData = async () => {
    const q = await api.get('/queue/live')
    const a = await api.get('/appointments')
    const f = await api.get('/fees')
    setQueue(q.data.items)
    setAppointments(a.data)
    setFees(f.data)
  }

  const action = async (id, status) => {
    await api.patch(`/queue/${id}/status`, { status })
    await loadData()
  }

  if (!token) return <button onClick={login}>Login as Admin Demo</button>

  return (
    <div style={{ padding: 16 }}>
      <h2>Admin + Barber Dashboard</h2>
      <h3>Live Queue</h3>
      {queue.map((q) => (
        <div key={q.id} style={{ marginBottom: 8 }}>
          {q.display_name} ({q.status}) ETA {q.eta_minutes} min
          <button onClick={() => action(q.id, 'ready')}>Ready</button>
          <button onClick={() => action(q.id, 'in_service')}>Start</button>
          <button onClick={() => action(q.id, 'complete')}>Complete</button>
          <button onClick={() => action(q.id, 'no_show')}>No-show</button>
          <button onClick={() => action(q.id, 'cancelled')}>Cancel</button>
        </div>
      ))}
      <h3>Upcoming Appointments</h3>
      <pre>{JSON.stringify(appointments, null, 2)}</pre>
      <h3>Fee Alerts</h3>
      <pre>{JSON.stringify(fees, null, 2)}</pre>
    </div>
  )
}
