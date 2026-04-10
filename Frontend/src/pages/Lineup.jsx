import { useState } from 'react';
import LeagueSelector from '../components/LeagueSelector';
import { lineupApi } from '../api';

export default function Lineup() {
  const [leagueIds, setLeagueIds] = useState([]);
  const [year, setYear] = useState('');
  const [teamName, setTeamName] = useState('');
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const [guess, setGuess] = useState('');
  const [guessResult, setGuessResult] = useState(null);

  const startGame = async () => {
    if (leagueIds.length === 0) {
      setError('Please select at least one league.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const payload = { league_ids: leagueIds };
      if (year) payload.seasons = [parseInt(year)];
      if (teamName) payload.team_name = teamName;
      const res = await lineupApi.start(payload);
      setGameState(res.data);
      setGuess('');
      setGuessResult(null);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start game');
    }
    setLoading(false);
  };

  const requestHint = async () => {
    if (!gameState) return;
    setLoading(true);
    try {
      const res = await lineupApi.hint({
        game_id: gameState.game_id,
        target_lineup_id: gameState.target_lineup_id,
        revealed_clues: gameState.revealed_clues,
      });
      if (res.data.hint) {
        setGameState(prev => ({
          ...prev,
          revealed_clues: res.data.revealed_clues
        }));
      }
    } catch (err) {
      setError('Error getting hint');
    }
    setLoading(false);
  };

  const submitGuess = async (e) => {
    e?.preventDefault();
    if (!gameState || !guess.trim()) return;
    setLoading(true);
    try {
      const res = await lineupApi.answer({
        target_lineup_id: gameState.target_lineup_id,
        guess: guess,
        score: gameState.score,
        penalty: -5,
      });
      
      setGuessResult(res.data);
      setGameState(prev => ({ ...prev, score: res.data.score }));
      
      if (!res.data.correct && guessResult === null) {
        setGuess('');
      }
    } catch (err) {
      setError('Error checking answer');
    }
    setLoading(false);
  };

  const renderClues = () => {
    if (!gameState) return null;
    return (
      <div className="grid grid-cols-2 gap-4 mt-6">
        {gameState.clues.map((c, i) => {
          const isRevealed = gameState.revealed_clues.includes(c.key);
          return (
            <div key={i} className="bg-surface-2 p-3 rounded border border-border flex justify-between">
              <span className="text-gray-400 font-semibold text-sm">{c.label}</span>
              <span className={isRevealed ? 'text-white' : 'text-transparent bg-gray-700 rounded px-2 select-none'}>
                {isRevealed ? c.value : 'Hidden'}
              </span>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <div className="page container animate-fade-in">
      {!gameState ? (
        <div className="card-glass max-w-xl mx-auto">
          <h1 className="page-title text-center mb-8">Lineup Quiz</h1>
          <p className="text-gray-400 text-center mb-6">Guess the hidden player in a match's starting lineup.</p>
          
          <div className="form-group mb-4">
            <label className="form-label">Season/Year (Optional)</label>
            <input 
              type="number" 
              className="input" 
              placeholder="e.g. 2021"
              value={year}
              onChange={(e) => setYear(e.target.value)}
            />
          </div>

          <div className="form-group mb-6">
            <label className="form-label">Club Name (Optional)</label>
            <input 
              type="text" 
              className="input" 
              placeholder="e.g. Real Madrid"
              value={teamName}
              onChange={(e) => setTeamName(e.target.value)}
            />
          </div>

          <div className="mb-8">
            <LeagueSelector selectedLeagues={leagueIds} onChange={setLeagueIds} />
          </div>

          {error && <div className="alert alert-error mb-6">{error}</div>}

          <button className="btn btn-primary btn-lg w-full" onClick={startGame} disabled={loading}>
            {loading ? 'Loading...' : 'Start Game'}
          </button>
        </div>
      ) : (
        <div className="animate-slide-up max-w-4xl mx-auto">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h2 className="text-xl font-bold">{gameState.club_name}</h2>
              <p className="text-primary">{gameState.date} ({gameState.season}) • Formation: {gameState.formation}</p>
            </div>
            <div className="score-display">
              <span className="score-label">SCORE</span>
              {gameState.score}
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-8">
            {/* Left: Interactive guessing area */}
            <div className="card-glass h-full flex flex-col">
              <h3 className="section-title">Who is the hidden player?</h3>
              <p className="text-sm text-gray-400 mb-4">Guess by surname ({gameState.surname_length} letters)</p>

              {guessResult?.correct ? (
                <div className="alert alert-success mt-4 mb-6">
                  Correct! The player is <strong>{guessResult.correct_name}</strong>.
                </div>
              ) : (
                <form onSubmit={submitGuess} className="mb-6 mt-auto">
                  <div className="flex gap-2">
                    <input 
                      type="text" 
                      className="input uppercase text-center font-bold tracking-widest text-lg flex-grow"
                      placeholder="SURNAME"
                      value={guess}
                      onChange={e => setGuess(e.target.value)}
                      disabled={loading || guessResult?.correct}
                    />
                    <button type="submit" className="btn btn-primary" disabled={loading || !guess.trim()}>Guess</button>
                  </div>
                  {guessResult && !guessResult.correct && (
                    <div className="text-error text-sm mt-2 font-semibold text-center">{guessResult.message}</div>
                  )}
                </form>
              )}

              <div className="border-t border-border pt-4">
                <div className="flex justify-between items-center mb-2">
                  <h4 className="font-bold">Player Clues</h4>
                  <button 
                    className="btn btn-sm btn-ghost" 
                    onClick={requestHint} 
                    disabled={loading || gameState.revealed_clues.length === gameState.clues.length || guessResult?.correct}
                  >
                    Reveal Hint (-3 pts)
                  </button>
                </div>
                {renderClues()}
              </div>
              
              {guessResult?.correct && (
                <button className="btn btn-primary w-full mt-6" onClick={startGame}>Next Question</button>
              )}
            </div>

            {/* Right: Teammates list */}
            <div className="bg-surface rounded-xl border border-border p-6">
              <h3 className="font-bold mb-4 flex items-center gap-2">
                <span className="text-primary text-xl">👕</span> Known Starting XI
              </h3>
              <div className="space-y-2 max-h-96 overflow-y-auto pr-2">
                {gameState.teammates.map((t, i) => (
                  <div key={i} className="flex items-center gap-3 p-2 hover:bg-surface-2 rounded transition-colors">
                    <div className="w-8 h-8 rounded-full bg-surface-3 border border-border flex items-center justify-center font-bold text-sm text-gray-400">
                      {t.number || '-'}
                    </div>
                    <div className="flex-grow">
                      <div className="font-semibold">{t.name} {t.team_captain ? '©' : ''}</div>
                      <div className="text-xs text-gray-400">{t.position}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
