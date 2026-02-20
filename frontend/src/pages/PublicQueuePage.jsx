import { useEffect, useState } from 'react'
import { api } from '../services/api'

export function PublicQueuePage() {
  const [queue, setQueue] = useState({ items: [], accepting_walkins: true })

  const load = async () => {
    try {
      const { data } = await api.get('/public/queue')
      setQueue(data)
    } catch {
      setQueue({ items: [], accepting_walkins: false })
    }
  }

  useEffect(() => {
    load()
    const id = setInterval(load, 5000)
    return () => clearInterval(id)
  }, [])

  return (
    <div style={{ padding: 16 }}>
      <h2>Live Queue</h2>
      <p>Accepting walk-ins: {queue.accepting_walkins ? 'Yes' : 'No'}</p>
      {queue.items.map((item) => (
        <div key={item.position} style={{ border: '1px solid #ddd', borderRadius: 8, padding: 10, marginBottom: 8 }}>
          <strong>{item.display_name}</strong> — Position {item.position} — ETA {item.eta_minutes} min — {item.status} — {item.barber || 'Any barber'}
        </div>
      ))}
    </div>
  )
}
