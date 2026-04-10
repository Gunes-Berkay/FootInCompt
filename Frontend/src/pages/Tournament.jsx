import { useState } from 'react';
import { tournamentApi, coreApi } from '../api';
import { useEffect } from 'react';

export default function Tournament() {
  const [competitions, setCompetitions] = useState([]);
  const [selectedComp, setSelectedComp] = useState('CL');
  const [season, setSeason] = useState(2021);
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const [guesses, setGuesses] = useState({});
  const [results, setResults] = useState({}); // { teamId: boolean }

  useEffect(() => {
    coreApi.getCompetitions().then(res => {
      // Filter for tournaments (cups/internationals)
      setCompetitions(res.data.filter(c => c.type !== 'domestic_league'));
    });
  }, []);

  const startGame = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await tournamentApi.start({ competition_id: selectedComp, season, num_hidden: 3 });
      setGameState(res.data);
      setGuesses({});
      setResults({});
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to generate bracket');
    }
    setLoading(false);
  };

  const handleGuessSubmit = async (teamId, correctName, e) => {
    e.preventDefault();
    const guess = guesses[teamId];
    if (!guess) return;

    setLoading(true);
    try {
      const res = await tournamentApi.answer({
        guess,
        correct_team: correctName,
        score: gameState.score
      });

      setResults(prev => ({
        ...prev,
        [teamId]: res.data.correct
      }));
      setGameState(prev => ({ ...prev, score: res.data.score }));
      
      if (!res.data.correct) {
        setGuesses(prev => ({...prev, [teamId]: ''}));
      }
    } catch(err) {
      console.error(err);
    }
    setLoading(false);
  };

  const isAllSolved = gameState && gameState.hidden_teams.every(t => results[t]);

  return (
    <div className="page container animate-fade-in">
      {!gameState ? (
        <div className="card-glass max-w-xl mx-auto border-gold">
          <h1 className="page-title text-center mb-8 bg-gradient-to-r from-gold to-yellow-600 text-transparent bg-clip-text">Tournament Path</h1>
          <p className="text-gray-400 text-center mb-6">Complete the missing teams in the knockout stage bracket.</p>
          
          <div className="form-group mb-4">
            <label className="form-label">Competition</label>
            <select className="input select" value={selectedComp} onChange={e => setSelectedComp(e.target.value)}>
              {competitions.map(c => (
                <option key={c.competition_id} value={c.competition_id}>{c.name}</option>
              ))}
            </select>
          </div>

          <div className="form-group mb-8">
            <label className="form-label">Season</label>
            <input 
              type="number" 
              className="input" 
              value={season} 
              onChange={e => setSeason(parseInt(e.target.value))} 
              min="1950" 
              max="2025" 
            />
          </div>

          {error && <div className="alert alert-error mb-6">{error}</div>}

          <button className="btn btn-primary btn-lg w-full" onClick={startGame} disabled={loading} style={{background: 'linear-gradient(135deg, var(--color-gold) 0%, #d97706 100%)', color: '#111'}}>
            {loading ? 'Generating...' : 'View Bracket'}
          </button>
        </div>
      ) : (
        <div className="animate-fade-in w-full">
          <div className="flex justify-between items-center mb-8 max-w-4xl mx-auto">
            <div>
              <h2 className="text-2xl font-black text-gold">{competitions.find(c => c.competition_id === gameState.competition_id)?.name || gameState.competition_id}</h2>
              <p className="text-xl text-gray-400">Season {gameState.season}</p>
            </div>
            <div className="score-display">
              <span className="score-label">SCORE</span>
              {gameState.score}
            </div>
          </div>

          <div className="bracket-container custom-scrollbar pb-8">
            <div className="bracket-rounds">
              {Object.entries(gameState.rounds).map(([roundName, matches], roundIdx) => (
                <div key={roundName} className="bracket-round">
                  <div className="bracket-round-title bg-surface py-2 px-4 rounded-full border border-border shadow-sm inline-block mx-auto mb-4">{roundName}</div>
                  
                  <div className="flex flex-col gap-6">
                    {matches.map(game => (
                      <div key={game.game_id} className="bracket-match shadow-lg relative group">
                        
                        {/* Home Team */}
                        <div className={`bracket-team ${game.home_hidden && !results[gameState.hidden_teams.find(t => t.toLowerCase() === game.home_club_name?.toLowerCase())] ? 'bg-accent/10 border-l-4 border-l-accent' : ''}`}>
                          <div className="flex-grow">
                            {game.home_hidden ? (
                              results[gameState.hidden_teams.find(t => t.toLowerCase() === game.home_club_name?.toLowerCase())] ? (
                                <span className="text-success font-bold">✓ {game.home_club_name}</span>
                              ) : (
                                <form onSubmit={(e) => handleGuessSubmit(gameState.hidden_teams.find(t => t.toLowerCase() === game.home_club_name?.toLowerCase()), game.home_club_name, e)} className="flex items-center gap-2">
                                  <input 
                                    className="input bg-surface-3 py-1 px-2 text-sm max-w-[120px] uppercase border-accent focus:border-accent" 
                                    placeholder="TEAM"
                                    value={guesses[gameState.hidden_teams.find(t => t.toLowerCase() === game.home_club_name?.toLowerCase())] || ''}
                                    onChange={e => setGuesses(p => ({...p, [gameState.hidden_teams.find(t => t.toLowerCase() === game.home_club_name?.toLowerCase())]: e.target.value}))}
                                  />
                                </form>
                              )
                            ) : (
                              <span>{game.home_club_name}</span>
                            )}
                          </div>
                          <div className="font-bold text-lg w-6 text-center text-primary bg-primary/10 rounded">{game.home_goals}</div>
                        </div>

                        {/* Away Team */}
                        <div className={`bracket-team ${game.away_hidden && !results[gameState.hidden_teams.find(t => t.toLowerCase() === game.away_club_name?.toLowerCase())] ? 'bg-accent/10 border-l-4 border-l-accent' : ''}`}>
                          <div className="flex-grow">
                            {game.away_hidden ? (
                                results[gameState.hidden_teams.find(t => t.toLowerCase() === game.away_club_name?.toLowerCase())] ? (
                                  <span className="text-success font-bold">✓ {game.away_club_name}</span>
                                ) : (
                                  <form onSubmit={(e) => handleGuessSubmit(gameState.hidden_teams.find(t => t.toLowerCase() === game.away_club_name?.toLowerCase()), game.away_club_name, e)} className="flex items-center gap-2">
                                    <input 
                                      className="input bg-surface-3 py-1 px-2 text-sm max-w-[120px] uppercase border-accent focus:border-accent" 
                                      placeholder="TEAM"
                                      value={guesses[gameState.hidden_teams.find(t => t.toLowerCase() === game.away_club_name?.toLowerCase())] || ''}
                                      onChange={e => setGuesses(p => ({...p, [gameState.hidden_teams.find(t => t.toLowerCase() === game.away_club_name?.toLowerCase())]: e.target.value}))}
                                    />
                                  </form>
                                )
                              ) : (
                                <span>{game.away_club_name}</span>
                              )}
                          </div>
                          <div className="font-bold text-lg w-6 text-center text-primary bg-primary/10 rounded">{game.away_goals}</div>
                        </div>

                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
          
          {isAllSolved && (
            <div className="text-center mt-12 animate-slide-up">
              <div className="text-2xl font-bold text-success mb-6 px-6 py-4 bg-success-bg border border-success rounded-xl inline-block shadow-glow-primary">
                Bracket completed successfully! +{(gameState.hidden_teams.length * 10)} pts
              </div>
              <br/>
              <button className="btn btn-primary btn-lg" onClick={startGame}>Next Bracket</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
