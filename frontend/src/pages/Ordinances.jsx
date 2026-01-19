import { useState } from 'react'
import { FileText, Search, AlertTriangle, CheckCircle, Clock, Filter } from 'lucide-react'
import Card from '../components/Card'
import { useOrdinances } from '../hooks/useApi'

const CATEGORIES = [
  { value: '', label: 'All Categories' },
  { value: 'zoning', label: 'Zoning' },
  { value: 'property', label: 'Property' },
  { value: 'firearms', label: 'Firearms' },
  { value: 'assembly', label: 'Assembly' },
  { value: 'noise', label: 'Noise' },
  { value: 'licensing', label: 'Licensing' },
  { value: 'animals', label: 'Animals' },
  { value: 'signs', label: 'Signs' },
  { value: 'utilities', label: 'Utilities' },
  { value: 'general', label: 'General' },
]

function StatusBadge({ status }) {
  const styles = {
    active: 'bg-green-100 text-green-700',
    amended: 'bg-yellow-100 text-yellow-700',
    repealed: 'bg-slate-100 text-slate-500',
  }

  return (
    <span className={`text-xs px-2 py-1 rounded ${styles[status] || styles.active}`}>
      {status}
    </span>
  )
}

function CategoryBadge({ category }) {
  if (!category) return null

  const colors = {
    zoning: 'bg-blue-100 text-blue-700',
    property: 'bg-purple-100 text-purple-700',
    firearms: 'bg-red-100 text-red-700',
    assembly: 'bg-green-100 text-green-700',
    noise: 'bg-orange-100 text-orange-700',
    licensing: 'bg-cyan-100 text-cyan-700',
    animals: 'bg-amber-100 text-amber-700',
    signs: 'bg-indigo-100 text-indigo-700',
    utilities: 'bg-teal-100 text-teal-700',
    general: 'bg-slate-100 text-slate-600',
  }

  return (
    <span className={`text-xs px-2 py-1 rounded capitalize ${colors[category] || colors.general}`}>
      {category}
    </span>
  )
}

function OrdinanceRow({ ordinance, onClick }) {
  return (
    <div
      className="flex items-center justify-between p-4 hover:bg-slate-50 cursor-pointer border-b border-slate-100 last:border-b-0"
      onClick={() => onClick(ordinance)}
    >
      <div className="flex items-start gap-4 flex-1">
        <div className="p-2 bg-slate-100 rounded-lg">
          <FileText className="text-slate-600" size={20} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-sm text-slate-500">
              #{ordinance.ordinance_number}
            </span>
            <StatusBadge status={ordinance.status} />
            <CategoryBadge category={ordinance.category} />
          </div>
          <p className="font-medium text-slate-800 truncate">
            {ordinance.title}
          </p>
          <div className="flex items-center gap-4 mt-1 text-sm text-slate-500">
            {ordinance.effective_date && (
              <span>Effective: {ordinance.effective_date}</span>
            )}
            {ordinance.has_full_text ? (
              <span className="flex items-center gap-1 text-green-600">
                <CheckCircle size={14} /> Text available
              </span>
            ) : (
              <span className="flex items-center gap-1 text-amber-600">
                <Clock size={14} /> Pending extraction
              </span>
            )}
          </div>
        </div>
      </div>
      <div className="flex items-center gap-2">
        {ordinance.has_analysis && (
          <span className="text-xs bg-purple-100 text-purple-700 px-2 py-1 rounded">
            Analyzed
          </span>
        )}
      </div>
    </div>
  )
}

function OrdinanceDetail({ ordinance, onClose }) {
  if (!ordinance) return null

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl max-w-2xl w-full max-h-[80vh] overflow-hidden">
        <div className="p-6 border-b border-slate-200">
          <div className="flex items-start justify-between">
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span className="font-mono text-sm text-slate-500">
                  #{ordinance.ordinance_number}
                </span>
                <StatusBadge status={ordinance.status} />
                <CategoryBadge category={ordinance.category} />
              </div>
              <h2 className="text-xl font-bold text-slate-800">
                {ordinance.title}
              </h2>
            </div>
            <button
              onClick={onClose}
              className="text-slate-400 hover:text-slate-600 text-2xl"
            >
              x
            </button>
          </div>
        </div>
        <div className="p-6 overflow-y-auto max-h-[60vh]">
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-slate-500">Effective Date:</span>
                <span className="ml-2 text-slate-800">
                  {ordinance.effective_date || 'Not specified'}
                </span>
              </div>
              <div>
                <span className="text-slate-500">Adoption Date:</span>
                <span className="ml-2 text-slate-800">
                  {ordinance.adoption_date || 'Not specified'}
                </span>
              </div>
            </div>

            {ordinance.has_full_text ? (
              <div className="mt-4">
                <a
                  href={`/api/ordinances/${ordinance.id}/constitutional-analysis`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 px-4 py-2 bg-purple-600 text-white rounded-lg hover:bg-purple-700"
                >
                  <AlertTriangle size={16} />
                  View Constitutional Analysis
                </a>
              </div>
            ) : (
              <div className="bg-amber-50 border border-amber-200 rounded-lg p-4">
                <div className="flex items-start gap-3">
                  <AlertTriangle className="text-amber-600" size={20} />
                  <div>
                    <p className="font-medium text-amber-800">
                      Full text not yet extracted
                    </p>
                    <p className="text-sm text-amber-600 mt-1">
                      Upload or process the ordinance PDF to enable constitutional analysis.
                    </p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default function Ordinances() {
  const [selectedCategory, setSelectedCategory] = useState('')
  const [selectedStatus, setSelectedStatus] = useState('active')
  const [selectedOrdinance, setSelectedOrdinance] = useState(null)
  const [searchTerm, setSearchTerm] = useState('')

  const { data: ordinances, loading, error } = useOrdinances(1, selectedCategory || null, selectedStatus)

  const filteredOrdinances = ordinances?.filter(ord =>
    searchTerm === '' ||
    ord.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
    ord.ordinance_number.includes(searchTerm)
  ) || []

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-800">Township Ordinances</h2>
        <p className="text-slate-500 mt-1">
          Local laws and regulations with constitutional analysis
        </p>
      </div>

      {/* Filters */}
      <Card>
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex-1 min-w-[200px]">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={18} />
              <input
                type="text"
                placeholder="Search ordinances..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="w-full pl-10 pr-4 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Filter className="text-slate-400" size={18} />
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              {CATEGORIES.map(cat => (
                <option key={cat.value} value={cat.value}>{cat.label}</option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2">
            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="active">Active</option>
              <option value="amended">Amended</option>
              <option value="repealed">Repealed</option>
              <option value="all">All Status</option>
            </select>
          </div>
        </div>
      </Card>

      {/* Ordinance List */}
      <Card title={`Ordinances (${filteredOrdinances.length})`}>
        {error ? (
          <div className="text-center py-8">
            <p className="text-red-500">{error}</p>
          </div>
        ) : filteredOrdinances.length > 0 ? (
          <div className="-m-6">
            {filteredOrdinances.map(ord => (
              <OrdinanceRow
                key={ord.id}
                ordinance={ord}
                onClick={setSelectedOrdinance}
              />
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <FileText className="mx-auto text-slate-300 mb-4" size={48} />
            <p className="text-slate-500">No ordinances found</p>
            <p className="text-sm text-slate-400 mt-2">
              Upload ordinance PDFs to populate this list
            </p>
          </div>
        )}
      </Card>

      {/* Detail Modal */}
      {selectedOrdinance && (
        <OrdinanceDetail
          ordinance={selectedOrdinance}
          onClose={() => setSelectedOrdinance(null)}
        />
      )}
    </div>
  )
}
