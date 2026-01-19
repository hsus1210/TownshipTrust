import { useMemo } from 'react'

function getScoreColor(score) {
  if (score >= 80) return '#10b981' // excellent - green
  if (score >= 60) return '#22c55e' // good - light green
  if (score >= 40) return '#eab308' // fair - yellow
  if (score >= 20) return '#f97316' // poor - orange
  return '#ef4444' // critical - red
}

function getScoreLabel(score) {
  if (score >= 80) return 'Excellent'
  if (score >= 60) return 'Good'
  if (score >= 40) return 'Fair'
  if (score >= 20) return 'Poor'
  return 'Critical'
}

export default function TrustGauge({ score, label, size = 'large' }) {
  const dimensions = useMemo(() => {
    switch (size) {
      case 'small':
        return { width: 100, height: 60, strokeWidth: 8, fontSize: 16 }
      case 'medium':
        return { width: 140, height: 80, strokeWidth: 10, fontSize: 20 }
      default:
        return { width: 180, height: 100, strokeWidth: 12, fontSize: 28 }
    }
  }, [size])

  const { width, height, strokeWidth, fontSize } = dimensions
  const radius = (width - strokeWidth) / 2
  const circumference = Math.PI * radius
  const progress = (score / 100) * circumference
  const color = getScoreColor(score)

  return (
    <div className="flex flex-col items-center">
      <svg width={width} height={height} className="overflow-visible">
        {/* Background arc */}
        <path
          d={`M ${strokeWidth / 2} ${height - strokeWidth / 2} A ${radius} ${radius} 0 0 1 ${width - strokeWidth / 2} ${height - strokeWidth / 2}`}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        {/* Progress arc */}
        <path
          d={`M ${strokeWidth / 2} ${height - strokeWidth / 2} A ${radius} ${radius} 0 0 1 ${width - strokeWidth / 2} ${height - strokeWidth / 2}`}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference - progress}
          className="transition-all duration-1000 ease-out"
        />
        {/* Score text */}
        <text
          x={width / 2}
          y={height - strokeWidth}
          textAnchor="middle"
          fill={color}
          fontSize={fontSize}
          fontWeight="bold"
        >
          {Math.round(score)}
        </text>
      </svg>
      {label && (
        <div className="text-center mt-2">
          <p className="text-sm font-medium text-slate-700">{label}</p>
          <p className="text-xs" style={{ color }}>{getScoreLabel(score)}</p>
        </div>
      )}
    </div>
  )
}
