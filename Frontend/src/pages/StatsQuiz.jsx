import { useState } from 'react';
import LeagueSelector from '../components/LeagueSelector';
import { statsQuizApi } from '../api';

const MODES = [
  { id: 'player_season', label: 'Single Season - Player Stats' },
  { id: 'player_alltime', label: 'All-Time - Player Stats' },
  { id: 'team_season', label: 'Single Season - Team Stats' },
  { id: 'team_alltime', label: 'All-Time - Team Stats' },
  { id: 'manager_season', label: 'Single Season - Manager Stats' },
  { id: 'manager_alltime', label: 'All-Time - Manager Stats' },
];

export default function StatsQuiz() {
  const [leagueIds, setLeagueIds] = useState([]);
  const [mode, setMode] = useState('player_season');
  const [year, setYear] = useState('');
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  // Current user inputs for the 3 letter-box rows
  const [guesses, setGuesses] = useState(['', '', '']);
  const [results, setResults] = useState(null); // { results: [], score: number }

  const startGame = async () => {
    if (leagueIds.length === 0) {
      setError('Please select at least one league.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const payload = { mode, league_ids: leagueIds };
      if (mode.includes('season') && year) {
        payload.year = parseInt(year);
      }
      const res = await statsQuizApi.start(payload);
      setGameState(res.data);
      setGuesses(['', '', '']);
      setResults(null);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start game');
    }
    setLoading(false);
  };

  const submitAnswers = async () => {
    if (!gameState) return;
    setLoading(true);
    try {
      const res = await statsQuizApi.answer({
        question_meta: gameState.question.question_meta,
        answers: guesses,
        score: gameState.score,
      });
      setResults(res.data);
      setGameState(prev => ({ ...prev, score: res.data.score }));
    } catch (err) {
      setError('Error submitting answers');
    }
    setLoading(false);
  };

  const nextQuestion = async () => {
    if (!gameState) return;
    setLoading(true);
    try {
      const res = await statsQuizApi.next({
        pool: gameState.pool,
        used_indices: gameState.used_indices,
        score: gameState.score,
        mode: gameState.mode,
      });
      
      if (res.data.game_over) {
        setGameState(prev => ({ ...prev, game_over: true, final_score: res.data.final_score }));
      } else {
        setGameState({ ...gameState, ...res.data });
        setGuesses(['', '', '']);
        setResults(null);
      }
    } catch (err) {
      setError('Error getting next question');
    }
    setLoading(false);
  };

  const handleGuessChange = (index, value) => {
    const newGuesses = [...guesses];
    newGuesses[index] = value;
    setGuesses(newGuesses);
  };

  if (gameState?.game_over) {
    return (
      <div className="page container animate-fade-in text-center">
        <div className="card-glass max-w-xl mx-auto">
          <h1 className="page-title mb-4">Quiz Complete!</h1>
          <p className="text-xl mb-8">Final Score: <span className="font-bold text-gold">{gameState.final_score}</span></p>
          <button className="btn btn-primary" onClick={() => setGameState(null)}>Play Again</button>
        </div>
      </div>
    );
  }

  return (
    <div className="page container animate-fade-in">
      {!gameState ? (
        <div className="card-glass max-w-xl mx-auto">
          <h1 className="page-title text-center mb-8">Stats Quiz</h1>
          
          <div className="form-group mb-6">
            <label className="form-label">Game Mode</label>
            <select className="input select" value={mode} onChange={(e) => setMode(e.target.value)}>
              {MODES.map(m => (
                <option key={m.id} value={m.id}>{m.label}</option>
              ))}
            </select>
          </div>

          {mode.includes('season') && (
            <div className="form-group mb-6">
              <label className="form-label">Season/Year (Optional)</label>
              <input 
                type="number" 
                className="input" 
                placeholder="e.g. 2022 (Leave blank for random)"
                value={year}
                onChange={(e) => setYear(e.target.value)}
              />
            </div>
          )}

          <div className="mb-8">
            <LeagueSelector selectedLeagues={leagueIds} onChange={setLeagueIds} />
          </div>

          {error && <div className="alert alert-error mb-6">{error}</div>}

          <button className="btn btn-primary btn-lg w-full" onClick={startGame} disabled={loading}>
            {loading ? 'Starting...' : 'Start Quiz'}
          </button>
        </div>
      ) : (
        <div className="animate-slide-up max-w-2xl mx-auto">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-bold text-primary">{gameState.question.header}</h2>
            <div className="score-display">
              <span className="score-label">SCORE</span>
              {gameState.score}
            </div>
          </div>

          <div className="card-glass mb-8">
            <div className="text-center mb-6">
              <p className="text-sm text-gray-400 mb-1">Guess the surnames (or club names) of the top 3</p>
              <p className="text-xs text-gray-500">Each correct answer is +10 points. Incorrect is -5.</p>
            </div>

            <div className="flex flex-col gap-6">
              {gameState.question.entries.map((entry, idx) => {
                const result = results?.results.find(r => r.rank === entry.rank);
                
                return (
                  <div key={idx} className="flex flex-col md:flex-row md:items-center gap-4 bg-surface-2 p-4 rounded-lg border border-border">
                    <div className="flex items-center gap-4 w-full md:w-32 flex-shrink-0">
                      <div className="w-8 h-8 rounded-full bg-surface-3 flex items-center justify-center font-bold text-gray-400">
                        {entry.rank}
                      </div>
                      <div className="text-lg font-bold text-gold w-16">
                        {/* Only show stat value for rank 1 or if we want to show all */}
                        {idx === 0 ? gameState.question.stat_value_leader : '?'}
                      </div>
                    </div>
                    
                    <div className="flex-grow">
                      {results ? (
                        <div className={`p-3 rounded-md border ${result?.is_correct ? 'border-success bg-success-bg text-success' : 'border-error bg-error-bg text-error'}`}>
                          <div className="font-bold">{result?.correct_answer}</div>
                          {!result?.is_correct && <div className="text-sm opacity-80 line-through">{result?.user_answer}</div>}
                        </div>
                      ) : (
                        <input
                          type="text"
                          className="input w-full text-center tracking-widest uppercase font-bold text-lg"
                          placeholder={`${entry.surname_length} letters...`}
                          value={guesses[idx]}
                          onChange={(e) => handleGuessChange(idx, e.target.value)}
                          disabled={loading}
                        />
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
            
            {error && <div className="alert alert-error mt-6">{error}</div>}

            <div className="mt-8 flex justify-end">
              {!results ? (
                <button className="btn btn-primary" onClick={submitAnswers} disabled={loading}>
                  {loading ? 'Submitting...' : 'Submit Answers'}
                </button>
              ) : (
                <button className="btn btn-success" onClick={nextQuestion} disabled={loading}>
                  Next Question →
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
