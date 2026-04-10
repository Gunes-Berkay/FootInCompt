import { Link } from 'react-router-dom';

const MODES = [
  { id: 1, title: 'High-Low', path: '/highlow', icon: '⚖️', desc: 'Compare players based on market values and stats.' },
  { id: 2, title: 'Stats Quiz', path: '/statsquiz', icon: '📊', desc: 'Find the top players, teams, or managers in specific stats.' },
  { id: 3, title: 'Lineup', path: '/lineup', icon: '👕', desc: 'Guess the hidden player in a starting lineup.' },
  { id: 4, title: 'Match Events', path: '/matchevents', icon: '⏱️', desc: 'Guess the players involved in hidden match events.' },
  { id: 5, title: 'Tournament', path: '/tournament', icon: '🏆', desc: 'Guess the hidden teams in a tournament bracket.' },
  { id: 6, title: 'Transfers', path: '/transfers', icon: '💷', desc: 'Compare top transfer fees of clubs and players.' },
  { id: 7, title: 'Player Finder', path: '/playerfinder', icon: '🕵️', desc: 'Guess the player using progressive clues.' },
];

export default function Home() {
  return (
    <div className="page container animate-fade-in">
      <h1 className="page-title">Welcome to FootInComp</h1>
      <p className="page-subtitle">Select a mode to test your football knowledge!</p>
      
      <div className="mode-grid">
        {MODES.map(mode => (
          <Link key={mode.id} to={mode.path} className="mode-card">
            <span className="mode-card-icon">{mode.icon}</span>
            <h2 className="mode-card-title">{mode.title}</h2>
            <p className="mode-card-desc">{mode.desc}</p>
            <span className="mode-card-badge">Mode {mode.id}</span>
          </Link>
        ))}
      </div>
    </div>
  );
}
