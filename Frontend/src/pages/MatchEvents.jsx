import LeagueSelector from '../components/LeagueSelector';
import SeasonSelector from '../components/SeasonSelector';
import { matchEventsApi } from '../api';

export default function MatchEvents() {
  const [leagueIds, setLeagueIds] = useState([]);
  const [season, setSeason] = useState(2023);
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const [guesses, setGuesses] = useState({});
  const [results, setResults] = useState({});

  const startGame = async () => {
    if (leagueIds.length === 0) {
      setError('Please select at least one league.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await matchEventsApi.start({ 
        league_ids: leagueIds, 
        seasons: [season],
        num_hidden: 2 
      });
      setGameState(res.data);
      setGuesses({});
      setResults({});
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start game');
    }
    setLoading(false);
  };

  const handleGuessSubmit = async (eventId, e) => {
    e.preventDefault();
    const guess = guesses[eventId];
    if (!guess || !guess.trim()) return;
    
    setLoading(true);
    try {
      const res = await matchEventsApi.answer({
        game_event_id: eventId,
        guess: guess,
        score: gameState.score,
      });
      
      setResults(prev => ({
        ...prev,
        [eventId]: {
          correct: res.data.correct,
          correctName: res.data.correct_name,
        }
      }));
      
      setGameState(prev => ({ ...prev, score: res.data.score }));
      
      if (!res.data.correct) {
        // Clear wrong guess to try again
        setGuesses(prev => ({...prev, [eventId]: ''}));
      }
    } catch (err) {
      setError('Error checking answer');
    }
    setLoading(false);
  };

  const allSolved = gameState && gameState.hidden_event_ids.every(id => results[id]?.correct);

  return (
    <div className="page container animate-fade-in">
      {!gameState ? (
        <div className="card-glass max-w-xl mx-auto border-accent">
          <h1 className="page-title text-center mb-8 bg-gradient-to-r from-accent to-purple-500 text-transparent bg-clip-text">Match Events</h1>
          <p className="text-gray-400 text-center mb-6">Guess the missing players involved in the key events of a match.</p>
          
          <div className="mb-6">
            <LeagueSelector selectedLeagues={leagueIds} onChange={setLeagueIds} />
          </div>

          <div className="mb-8">
            <SeasonSelector selectedSeason={season} onChange={setSeason} />
          </div>

          {error && <div className="alert alert-error mb-6">{error}</div>}

          <button className="btn btn-accent btn-lg w-full" onClick={startGame} disabled={loading}>
            {loading ? 'Finding Match...' : 'Start Quiz'}
          </button>
        </div>
      ) : (
        <div className="animate-slide-up max-w-3xl mx-auto">
          <div className="flex justify-between items-center mb-8">
            <div>
              <h2 className="text-xl font-bold flex items-center gap-4">
                <span>{gameState.home_club_name}</span>
                <span className="text-2xl font-black text-primary bg-surface py-1 px-4 rounded border border-border shadow-md">
                  {gameState.home_club_goals} - {gameState.away_club_goals}
                </span>
                <span>{gameState.away_club_name}</span>
              </h2>
              <p className="text-gray-400 mt-2">{gameState.date} ({gameState.season})</p>
            </div>
            <div className="score-display">
              <span className="score-label">SCORE</span>
              {gameState.score}
            </div>
          </div>

          <div className="card-glass relative">
            <div className="absolute left-10 top-8 bottom-8 w-1 bg-border rounded-full z-0 opacity-50"></div>
            
            <div className="relative z-10 space-y-6">
              {gameState.events.map(event => {
                const isHidden = event.is_hidden;
                const result = results[event.game_event_id];
                const isSolved = result?.correct;

                return (
                  <div key={event.game_event_id} className={`flex gap-6 items-start p-4 rounded-xl transition-colors ${isHidden && !isSolved ? 'bg-accent/10 border border-accent/30' : 'hover:bg-surface-2'}`}>
                    <div className="flex-shrink-0 w-16 h-16 rounded-full bg-surface border-2 border-primary flex items-center justify-center font-bold text-lg shadow-glow-primary">
                      {event.minute}'
                    </div>
                    <div className="flex-grow pt-2">
                      <div className="flex items-center gap-3 mb-2">
                        <span className={`px-2 py-1 text-xs font-bold rounded uppercase ${event.type === 'Goals' ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
                          {event.type}
                        </span>
                        <span className="text-sm text-gray-400 font-medium">{event.club_name}</span>
                      </div>
                      
                      {isHidden ? (
                        isSolved ? (
                          <div className="text-lg font-bold text-success flex items-center gap-2">
                            <span>✅ {result.correctName}</span>
                            <span className="text-sm font-normal text-gray-400">{event.description}</span>
                          </div>
                        ) : (
                          <form onSubmit={(e) => handleGuessSubmit(event.game_event_id, e)} className="flex items-center gap-3">
                            <input 
                              type="text" 
                              className="input flex-grow max-w-[250px] uppercase font-bold tracking-wider"
                              placeholder="GUESS SURNAME..."
                              value={guesses[event.game_event_id] || ''}
                              onChange={(e) => setGuesses(prev => ({...prev, [event.game_event_id]: e.target.value}))}
                              disabled={loading}
                            />
                            <button type="submit" className="btn btn-accent btn-sm" disabled={loading || !(guesses[event.game_event_id]?.trim())}>
                              Submit
                            </button>
                            {result?.correct === false && (
                              <span className="text-error text-sm font-bold">❌</span>
                            )}
                          </form>
                        )
                      ) : (
                        <div className="text-lg font-bold">
                          {event.player_name || 'Unknown'} <span className="text-sm font-normal text-gray-400 ml-2">{event.description}</span>
                        </div>
                      )}
                      
                      {event.assist_player_name && (
                        <div className="text-sm text-gray-400 mt-1">
                          Assist: {event.assist_player_name}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
          
          {allSolved && (
            <div className="mt-8 text-center animate-fade-in">
              <button className="btn btn-primary btn-lg" onClick={startGame}>Next Match</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
