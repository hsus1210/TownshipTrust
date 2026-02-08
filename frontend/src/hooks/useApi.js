import { useState, useEffect } from 'react'

const API_BASE = '/api'

export function useApi(endpoint, options = {}) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true)
        const response = await fetch(`${API_BASE}${endpoint}`)
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`)
        }
        const json = await response.json()
        setData(json)
        setError(null)
      } catch (e) {
        setError(e.message)
        setData(null)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [endpoint])

  return { data, loading, error }
}

export function useDashboard(townshipId = 1) {
  return useApi(`/townships/${townshipId}/dashboard`)
}

export function useTrustScores(townshipId = 1, periodType = 'monthly') {
  return useApi(`/townships/${townshipId}/trust-scores?period_type=${periodType}`)
}

export function useScoreBreakdown(townshipId = 1) {
  return useApi(`/townships/${townshipId}/score-breakdown`)
}

export function useMeetings(townshipId = 1, limit = 50) {
  return useApi(`/townships/${townshipId}/meetings?limit=${limit}`)
}

export function useMeetingDetails(meetingId) {
  return useApi(`/meetings/${meetingId}`)
}

export function useOfficials(townshipId = 1) {
  return useApi(`/townships/${townshipId}/officials`)
}

export function useComparison() {
  return useApi('/comparison')
}

export function useBudget(townshipId = 1, fiscalYear = 2025) {
  return useApi(`/townships/${townshipId}/budget/${fiscalYear}`)
}

export function useFinancialMotions(townshipId = 1, limit = 50) {
  return useApi(`/townships/${townshipId}/financial-motions?limit=${limit}`)
}

export function useIssues(townshipId = 1) {
  return useApi(`/townships/${townshipId}/issues`)
}

// Ordinance hooks
export function useOrdinances(townshipId = 1, category = null, status = 'active') {
  const params = new URLSearchParams({ status })
  if (category) params.append('category', category)
  return useApi(`/townships/${townshipId}/ordinances?${params}`)
}

export function useOrdinance(ordinanceId) {
  return useApi(`/ordinances/${ordinanceId}`)
}

export function useOrdinanceAnalysis(ordinanceId) {
  return useApi(`/ordinances/${ordinanceId}/constitutional-analysis`)
}

// Constitutional analysis hooks
export function useConstitutionalSummary(townshipId = 1) {
  return useApi(`/townships/${townshipId}/constitutional-summary`)
}

export function useHighRiskItems(townshipId = 1, riskLevel = 'moderate') {
  return useApi(`/townships/${townshipId}/high-risk-items?risk_level=${riskLevel}`)
}

// Scraping hooks
export function useScrapeJobs(townshipId = 1) {
  return useApi(`/scrape-jobs?township_id=${townshipId}`)
}
