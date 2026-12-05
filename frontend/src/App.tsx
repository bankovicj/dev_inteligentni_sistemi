import { Route, Routes } from 'react-router'
import Layout from './components/Layout'
import DamagePage from './pages/DamagePage'
import DetectPage from './pages/DetectPage'
import MapPage from './pages/MapPage'
import NotFoundPage from './pages/NotFoundPage'
import RecordPage from './pages/RecordPage'
import TripPage from './pages/TripPage'
import TripsPage from './pages/TripsPage'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<MapPage />} />
        <Route path="/damages/:id" element={<DamagePage />} />
        <Route path="/trips" element={<TripsPage />} />
        <Route path="/trips/:id" element={<TripPage />} />
        <Route path="/detect" element={<DetectPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
      {/* Full-screen page for a phone in a car holder, without the top bar. */}
      <Route path="/record" element={<RecordPage />} />
    </Routes>
  )
}
