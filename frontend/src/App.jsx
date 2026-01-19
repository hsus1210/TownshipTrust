import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import { LayoutDashboard, DollarSign, Users, MessageSquare, GitCompare, ScrollText, Scale } from 'lucide-react'
import Overview from './pages/Overview'
import Financial from './pages/Financial'
import Meetings from './pages/Meetings'
import Engagement from './pages/Engagement'
import Comparison from './pages/Comparison'
import Ordinances from './pages/Ordinances'
import Constitutional from './pages/Constitutional'

const navItems = [
  { path: '/', label: 'Overview', icon: LayoutDashboard },
  { path: '/financial', label: 'Financial', icon: DollarSign },
  { path: '/meetings', label: 'Meetings', icon: Users },
  { path: '/ordinances', label: 'Ordinances', icon: ScrollText },
  { path: '/constitutional', label: 'Constitutional', icon: Scale },
  { path: '/engagement', label: 'Engagement', icon: MessageSquare },
  { path: '/comparison', label: 'Comparison', icon: GitCompare },
]

function Sidebar() {
  return (
    <aside className="w-64 bg-slate-800 text-white min-h-screen p-4 relative flex flex-col">
      <div className="mb-8">
        <h1 className="text-xl font-bold">Township Trust</h1>
        <p className="text-slate-400 text-sm">Transparency Dashboard</p>
      </div>
      <nav className="space-y-2 flex-1">
        {navItems.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-2 rounded-lg transition-colors ${
                isActive
                  ? 'bg-primary-600 text-white'
                  : 'text-slate-300 hover:bg-slate-700'
              }`
            }
          >
            <Icon size={20} />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="mt-auto">
        <div className="bg-slate-700 rounded-lg p-3 text-sm">
          <p className="text-slate-300">Flushing Township</p>
          <p className="text-slate-500">Genesee County, MI</p>
        </div>
      </div>
    </aside>
  )
}

function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen bg-slate-100">
        <Sidebar />
        <main className="flex-1 p-8 overflow-auto">
          <Routes>
            <Route path="/" element={<Overview />} />
            <Route path="/financial" element={<Financial />} />
            <Route path="/meetings" element={<Meetings />} />
            <Route path="/ordinances" element={<Ordinances />} />
            <Route path="/constitutional" element={<Constitutional />} />
            <Route path="/engagement" element={<Engagement />} />
            <Route path="/comparison" element={<Comparison />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}

export default App
