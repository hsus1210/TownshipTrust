import { useState, useEffect, useCallback } from 'react'

const API_BASE = '/api'
const POLL_INTERVAL = 10000 // Check every 10 seconds

export function useAutoRefresh() {
  const [lastUpdate, setLastUpdate] = useState(null)
  const [status, setStatus] = useState(null)

  const checkForUpdates = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE}/status`)
      if (response.ok) {
        const data = await response.json()
        setStatus(data)

        // Check if there's new data
        if (lastUpdate && data.last_score_update !== lastUpdate) {
          // New data available - trigger refresh
          window.dispatchEvent(new CustomEvent('data-updated', { detail: data }))
        }
        setLastUpdate(data.last_score_update)
      }
    } catch (e) {
      console.error('Failed to check for updates:', e)
    }
  }, [lastUpdate])

  useEffect(() => {
    // Initial check
    checkForUpdates()

    // Set up polling
    const interval = setInterval(checkForUpdates, POLL_INTERVAL)

    return () => clearInterval(interval)
  }, [checkForUpdates])

  return { status, lastUpdate }
}

export function useDataRefresh(fetchCallback) {
  useEffect(() => {
    const handleUpdate = () => {
      console.log('Data updated, refreshing...')
      fetchCallback()
    }

    window.addEventListener('data-updated', handleUpdate)
    return () => window.removeEventListener('data-updated', handleUpdate)
  }, [fetchCallback])
}
