import { useState } from 'react';
import LeagueSelector from '../components/LeagueSelector';
import SeasonSelector from '../components/SeasonSelector';
import { transfersApi } from '../api';

const MODES = [
  { id: 1, label: 'Highest Club Season Spend' },
  { id: 2, label: 'Player Highest Total Career Fees' },
  { id: 3, label: 'Club Biggest Single Transfer' },
];

export default function Transfers() {
  const [leagueIds, setLeagueIds] = useState([]);
  const [mode, setMode] = useState(1);
  const [season, setSeason] = useState('23/24');
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const [guessResult, setGuessResult] = useState(null);

  const startGame = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await transfersApi.start({ mode, league_ids: leagueIds, season });
      setGameState(res.data);
      setGuessResult(null);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start game');
    }
    setLoading(false);
  };

  const handleGuess = async (chosenSide) => {
    if (!gameState) return;
    setLoading(true);
    try {
      const res = await transfersApi.answer({
        chosen_side: chosenSide,
        left_value: gameState.left_value,
        right_value: gameState.right_value,
        score: gameState.score,
      });
      
      setGuessResult(res.data);
    } catch (err) {
      setError('Error checking answer');
    }
    setLoading(false);
  };

  const nextQuestion = () => {
    // Preserve score between rounds by passing it to start... or updating local state
    // Given the simple endpoint, we just restart.
    // Ideally we pass score to start api if we wanted stateful progression, but we can do it locally easily.
    const currentScore = guessResult.score;
    startGame().then(() => {
        setGameState(prev => ({...prev, score: currentScore}));
    });
  }

  const formatEuro = (val) => {
    if (val === null || val === undefined) return '? ? ?';
    if (val >= 1000000) return `€ ${(val / 1000000).toFixed(1)}M`;
    return `€ ${(val / 1000).toFixed(0)}K`;
  }

  return (
    <div className="page container animate-fade-in">
      {!gameState ? (
        <div className="card-glass max-w-xl mx-auto border-green-500/50">
          <h1 className="page-title text-center mb-8 bg-gradient-to-r from-green-400 to-emerald-600 text-transparent bg-clip-text">Transfer Market</h1>
          
          <div className="form-group mb-6">
            <label className="form-label">Game Mode</label>
            <select className="input select" value={mode} onChange={(e) => setMode(Number(e.target.value))}>
              {MODES.map(m => (
                <option key={m.id} value={m.id}>{m.label}</option>
              ))}
            </select>
          </div>
          {mode === 1 && (
            <div className="mb-6">
               <label className="form-label">Transfer Season</label>
               <select className="input select" value={season} onChange={e => setSeason(e.target.value)}>
                  <option value="23/24">23/24</option>
                  <option value="22/23">22/23</option>
                  <option value="21/22">21/22</option>
                  <option value="20/21">20/21</option>
               </select>
            </div>
          )}

          <div className="mb-8">
            <LeagueSelector selectedLeagues={leagueIds} onChange={setLeagueIds} />
          </div>

          {error && <div className="alert alert-error mb-6">{error}</div>}

          <button className="btn btn-success btn-lg w-full" onClick={startGame} disabled={loading}>
            {loading ? 'Deploying Scouts...' : 'Start Game'}
          </button>
        </div>
      ) : (
        <div className="animate-slide-up max-w-4xl mx-auto">
          <div className="flex justify-between items-center mb-8">
            <div>
              <h2 className="text-xl font-bold text-success">{gameState.stat_label}</h2>
              <p className="text-gray-400 text-sm">Which one is higher?</p>
            </div>
            <div className="score-display">
              <span className="score-label">SCORE</span>
              {guessResult?.score !== undefined ? guessResult.score : gameState.score}
            </div>
          </div>

          {guessResult && (
            <div className={`alert ${guessResult.correct ? 'alert-success' : 'alert-error'} mb-8 flex justify-between`}>
              <div className="font-bold">{guessResult.correct ? 'Correct! Brilliant scouting.' : 'Wrong! Back to the drawing board.'}</div>
              <button className="btn btn-sm btn-ghost px-6 bg-white/10" onClick={nextQuestion}>Next Round →</button>
            </div>
          )}

          <div className="grid-vs">
            {/* Left Card */}
            <div 
              className={`player-card flex flex-col items-center justify-center p-12 min-h-[300px] border-4 ${guessResult ? (guessResult.correct_side === 'left' ? 'border-success bg-success/5 shadow-glow-primary' : 'border-border opacity-50') : 'hover:border-success'}`}
              onClick={() => !guessResult && handleGuess('left')}
            >
              <div className="text-5xl mb-6">{mode === 2 ? '👤' : '🛡️'}</div>
              <h3 className="text-2xl font-bold mb-8 text-center">{gameState.left.name}</h3>
              <div className={`text-4xl font-black ${guessResult ? 'text-success' : 'text-gray-500 tracking-widest'}`}>
                {guessResult ? formatEuro(guessResult.left_value_revealed) : formatEuro(gameState.left.value)}
              </div>
            </div>
            
            <div className="vs-divider text-success opacity-50">VS</div>
            
            {/* Right Card */}
            <div 
              className={`player-card flex flex-col items-center justify-center p-12 min-h-[300px] border-4 ${guessResult ? (guessResult.correct_side === 'right' ? 'border-success bg-success/5 shadow-glow-primary' : 'border-border opacity-50') : 'hover:border-success'}`}
              onClick={() => !guessResult && handleGuess('right')}
            >
              <div className="text-5xl mb-6">{mode === 2 ? '👤' : '🛡️'}</div>
              <h3 className="text-2xl font-bold mb-8 text-center">{gameState.right.name}</h3>
              <div className={`text-4xl font-black ${guessResult ? 'text-success' : 'text-gray-500 tracking-widest'}`}>
                {guessResult ? formatEuro(guessResult.right_value_revealed) : formatEuro(gameState.right.value)}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
