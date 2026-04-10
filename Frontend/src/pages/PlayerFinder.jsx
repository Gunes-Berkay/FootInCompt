import { useState } from 'react';
import { playerFinderApi } from '../api';
import LeagueSelector from '../components/LeagueSelector';
import SeasonSelector from '../components/SeasonSelector';

export default function PlayerFinder() {
  const [leagueIds, setLeagueIds] = useState([]);
  const [season, setSeason] = useState(null);
  const [teamName, setTeamName] = useState('');
  const [position, setPosition] = useState('');
  const [nationality, setNationality] = useState('');
  const [status, setStatus] = useState('all');
  const [minApps, setMinApps] = useState(50);
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const [guess, setGuess] = useState('');
  const [guessResult, setGuessResult] = useState(null);

  const startGame = async () => {
    setLoading(true);
    setError('');
    try {
      const payload = { 
        min_appearances: minApps, 
        league_ids: leagueIds,
        position: position,
        nationality: nationality,
        status: status === 'all' ? null : status
      };
      if (season) payload.seasons = [season];
      if (teamName) payload.team_name = teamName;
      const res = await playerFinderApi.start(payload);
      setGameState(res.data);
      setGuess('');
      setGuessResult(null);
    } catch (err) {
      setError('Failed to start game');
    }
    setLoading(false);
  };

  const requestHint = async () => {
    if (!gameState) return;
    setLoading(true);
    try {
      const res = await playerFinderApi.hint({
        player_id: gameState.player_id,
        revealed_clue_keys: gameState.revealed_clue_keys,
        score: gameState.score,
      });
      if (res.data.hint) {
        setGameState(prev => ({
          ...prev,
          revealed_clue_keys: res.data.revealed_clue_keys,
          score: res.data.score
        }));
      }
    } catch (err) {
      setError('Error getting hint');
    }
    setLoading(false);
  };

  const submitGuess = async (e) => {
    e.preventDefault();
    if (!guess.trim()) return;
    setLoading(true);
    try {
      const res = await playerFinderApi.answer({
        player_id: gameState.player_id,
        guess: guess,
        score: gameState.score,
      });
      
      setGuessResult(res.data);
      setGameState(prev => ({ ...prev, score: res.data.score }));
      
      if (!res.data.correct) {
        setGuess('');
      }
    } catch (err) {
      setError('Error checking answer');
    }
    setLoading(false);
  };

  const renderClueRow = (clue) => {
    const isRevealed = gameState.revealed_clue_keys.includes(clue.key) || guessResult?.correct;
    
    let displayValue = 'Locked';
    if (isRevealed) {
        if (Array.isArray(clue.value)) {
            // Arrays: shirt numbers or clubs
            if (clue.key === 'clubs_stats') {
                return (
                    <tr key={clue.key}>
                        <td>{clue.label}</td>
                        <td className="p-0">
                            <div className="grid grid-cols-2 gap-2 text-xs opacity-80 my-2">
                                {clue.value.map((cs, idx) => (
                                    <div key={idx} className="bg-surface-3 p-2 rounded">
                                        <div className="font-bold text-white border-b border-border mb-1">{cs.team_name || 'Unknown Club'}</div>
                                        <div>App: {cs.appearances} | G: {cs.goals} | A: {cs.assists}</div>
                                    </div>
                                ))}
                            </div>
                        </td>
                    </tr>
                )
            } else {
                displayValue = clue.value.join(', ');
            }
        } else {
            // Value formatting
            if (clue.key.includes('market_value') && clue.value) {
                displayValue = `€${(clue.value/1000000).toFixed(1)}M`;
            } else {
                displayValue = clue.value;
            }
        }
    }

    return (
      <tr key={clue.key}>
        <td>{clue.label}</td>
        <td>
          {isRevealed ? (
            <span className="font-semibold text-white animate-fade-in">{displayValue || '-'}</span>
          ) : (
            <span className="clue-hidden">🔒 Hidden Clue</span>
          )}
        </td>
      </tr>
    );
  };

  return (
    <div className="page container animate-fade-in">
      {!gameState ? (
        <div className="card-glass max-w-xl mx-auto border-blue-500/50">
          <h1 className="page-title text-center mb-8 bg-gradient-to-r from-blue-400 to-indigo-600 text-transparent bg-clip-text">Player Finder</h1>
          <p className="text-gray-400 text-center mb-6">Can you identify the mysterious player using progressive clues?</p>
          
          <div className="form-group mb-8 w-1/2 mx-auto">
            <label className="form-label text-center">Minimum Appearances</label>
            <input 
              type="number" 
              className="input text-center font-bold" 
              value={minApps} 
              onChange={e => setMinApps(parseInt(e.target.value))} 
              min="1" 
              max="1000" 
            />
          </div>

          <div className="grid grid-cols-2 gap-4 mb-4">
            <div className="form-group">
                <label className="form-label text-xs uppercase tracking-widest text-gray-500">Position</label>
                <select className="input" value={position} onChange={e=>setPosition(e.target.value)}>
                    <option value="">Any Position</option>
                    <option value="Attack">Attack</option>
                    <option value="Midfield">Midfield</option>
                    <option value="Defender">Defender</option>
                    <option value="Goalkeeper">Goalkeeper</option>
                </select>
            </div>
            <div className="form-group">
                <label className="form-label text-xs uppercase tracking-widest text-gray-500">Player Status</label>
                <select className="input" value={status} onChange={e=>setStatus(e.target.value)}>
                    <option value="all">All</option>
                    <option value="active">Active</option>
                    <option value="retired">Retired</option>
                </select>
            </div>
          </div>

          <div className="form-group mb-6">
            <label className="form-label text-xs uppercase tracking-widest text-gray-500">Nationality (Optional)</label>
            <input 
              type="text" 
              className="input" 
              placeholder="e.g. Brazil, Germany"
              value={nationality}
              onChange={(e) => setNationality(e.target.value)}
            />
          </div>

          <div className="form-group mb-6">
            <label className="form-label text-xs uppercase tracking-widest text-gray-500">Team Name (Optional)</label>
            <input 
              type="text" 
              className="input" 
              placeholder="e.g. Real Madrid"
              value={teamName}
              onChange={(e) => setTeamName(e.target.value)}
            />
          </div>

          <div className="mb-6">
            <SeasonSelector selectedSeason={season} onChange={setSeason} />
          </div>

          <div className="mb-8">
            <LeagueSelector selectedLeagues={leagueIds} onChange={setLeagueIds} />
          </div>

          {error && <div className="alert alert-error mb-6">{error}</div>}

          <button className="btn btn-primary btn-lg w-full shadow-glow-primary" onClick={startGame} disabled={loading}>
            {loading ? 'Finding Player...' : 'Start Search'}
          </button>
        </div>
      ) : (
        <div className="animate-slide-up max-w-4xl mx-auto grid md:grid-cols-12 gap-8">
          
          <div className="md:col-span-5 flex flex-col gap-6">
            <div className="card-glass text-center relative overflow-hidden">
                <div className="absolute top-4 right-4 score-display text-sm bg-surface px-3 py-1 rounded-full border border-border">
                    <span className="text-xs text-gray-400 mr-2">SCORE</span>{gameState.score}
                </div>
                
                <div className={`w-40 h-40 mx-auto mt-8 rounded-full border-4 ${guessResult?.correct ? 'border-success' : 'border-border'} flex items-center justify-center bg-surface-2 overflow-hidden shadow-lg transition-colors`}>
                    {guessResult?.correct ? (
                        <img src={gameState.image_url} alt="Revealed" className="w-full h-full object-cover animate-fade-in" />
                    ) : (
                        <span className="text-6xl">👤❓</span>
                    )}
                </div>
                
                <div className="mt-8 mb-4">
                    {guessResult?.correct ? (
                        <h2 className="text-3xl font-black text-success animate-slide-up">{guessResult.player_name}</h2>
                    ) : (
                        <div className="flex gap-2 justify-center">
                            {Array.from({length: gameState.surname_length}).map((_, i) => (
                                <div key={i} className="w-8 h-10 border-b-4 border-gray-600 bg-surface-3 rounded-t opacity-50"></div>
                            ))}
                        </div>
                    )}
                </div>

                {!guessResult?.correct && (
                    <form onSubmit={submitGuess} className="p-4 bg-surface-2 mt-auto">
                        <input 
                            type="text" 
                            className="input text-center text-xl font-bold uppercase tracking-[0.2em] mb-4" 
                            placeholder="SURNAME" 
                            value={guess}
                            onChange={e=>setGuess(e.target.value)}
                            disabled={loading}
                        />
                        <button type="submit" className="btn btn-primary w-full" disabled={!guess.trim() || loading}>Guess Player</button>
                        {guessResult && !guessResult.correct && (
                            <p className="text-error text-sm mt-3 animate-pulse">{guessResult.message}</p>
                        )}
                    </form>
                )}

                {guessResult?.correct && (
                    <div className="p-4 bg-success/10 mt-auto border-t border-success/20">
                        <p className="text-success font-bold mb-4">Outstanding identification!</p>
                        <button className="btn btn-success w-full shadow-glow-primary" onClick={startGame}>Next Player</button>
                    </div>
                )}
            </div>
            
            {!guessResult?.correct && (
                <button 
                  className="btn btn-ghost w-full py-4 border-accent text-accent hover:bg-accent/10" 
                  onClick={requestHint}
                  disabled={loading || gameState.revealed_clue_keys.length === gameState.clues.length}
                >
                    <span className="text-xl mr-2">🔍</span> Reveal Next Clue (-3 pts)
                </button>
            )}
          </div>

          <div className="md:col-span-7">
            <div className="card bg-surface p-0 overflow-hidden">
                <div className="p-4 border-b border-border bg-surface-2 flex justify-between items-center">
                    <h3 className="font-bold uppercase tracking-wider text-sm text-gray-400">Stats by Team</h3>
                    <span className="badge badge-primary">{gameState.revealed_clue_keys.length} / {gameState.clues.length} Clues</span>
                </div>
                <div className="p-4 h-[600px] overflow-y-auto custom-scrollbar">
                    <table className="clue-table w-full">
                        <tbody>
                            {gameState.clues.map(renderClueRow)}
                        </tbody>
                    </table>
                </div>
            </div>
          </div>

        </div>
      )}
    </div>
  );
}
