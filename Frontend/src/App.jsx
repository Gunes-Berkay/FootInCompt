import { Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import Home from './pages/Home'
import HighLow from './pages/HighLow'
import StatsQuiz from './pages/StatsQuiz'
import Lineup from './pages/Lineup'
import MatchEvents from './pages/MatchEvents'
import Tournament from './pages/Tournament'
import Transfers from './pages/Transfers'
import PlayerFinder from './pages/PlayerFinder'

export default function App() {
  return (
    <>
      <Navbar />
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/highlow" element={<HighLow />} />
          <Route path="/statsquiz" element={<StatsQuiz />} />
          <Route path="/lineup" element={<Lineup />} />
          <Route path="/matchevents" element={<MatchEvents />} />
          <Route path="/tournament" element={<Tournament />} />
          <Route path="/transfers" element={<Transfers />} />
          <Route path="/playerfinder" element={<PlayerFinder />} />
        </Routes>
      </main>
    </>
  )
}
