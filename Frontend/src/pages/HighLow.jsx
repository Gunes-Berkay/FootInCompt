import { useState } from 'react';
import LeagueSelector from '../components/LeagueSelector';
import SeasonSelector from '../components/SeasonSelector';
import { highLowApi } from '../api';

const MODES = [
  { id: 1, label: 'Current Market Value' },
  { id: 2, label: 'Historical Market Value' },
  { id: 3, label: 'All-Time Peak Value' },
  { id: 4, label: 'Historical Stats' },
  { id: 5, label: 'All-Time Stats' },
];

const DIFFICULTIES = [
  { id: 'easy', label: 'Easy', icon: '🟢', desc: 'Large value differences' },
  { id: 'medium', label: 'Medium', icon: '🟡', desc: 'Moderate differences' },
  { id: 'hard', label: 'Hard', icon: '🔴', desc: 'Close value differences' },
];

export default function HighLow() {
  const [leagueIds, setLeagueIds] = useState([]);
  const [mode, setMode] = useState(1);
  const [year, setYear] = useState('');
  const [difficulty, setDifficulty] = useState('medium');
  const [gameState, setGameState] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [statField, setStatField] = useState('goals');
  const [seenPlayers, setSeenPlayers] = useState([]);
  
  // After a guess
  const [guessResult, setGuessResult] = useState(null);

  const startGame = async () => {
    if (leagueIds.length === 0) {
      setError('Please select at least one league.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const payload = { mode, league_ids: leagueIds, difficulty, seen_players: [] };
      if ((mode === 2 || mode === 4) && year) {
        payload.year = parseInt(year);
      }
      if (mode === 4 || mode === 5) {
        payload.stat_field = statField;
      }
      const res = await highLowApi.start(payload);
      setGameState(res.data);
      setSeenPlayers([res.data.left_player.player_id, res.data.right_player.player_id]);
      setGuessResult(null);
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start game');
    }
    setLoading(false);
  };

  const handleGuess = async (chosenPlayerId) => {
    if (!gameState) return;
    setLoading(true);
    try {
      const { left_player, right_player, score, coefficient, year, stat_field } = gameState;
      const isLeftRevealed = (left_player.market_value_in_eur !== undefined && left_player.market_value_in_eur !== null) || 
                             (left_player.stat_value !== undefined && left_player.stat_value !== null);
      const anchor = isLeftRevealed ? left_player : right_player;
      const opponent = isLeftRevealed ? right_player : left_player;

      // Extract the actual numerical value for the anchor
      let anchorVal = null;
      if (anchor.market_value_in_eur !== undefined && anchor.market_value_in_eur !== null) anchorVal = anchor.market_value_in_eur;
      if (anchor.stat_value !== undefined && anchor.stat_value !== null) anchorVal = anchor.stat_value;

      // Create an updated list of seen players (add any newly encountered ones)
      const newSeenPlayers = [...seenPlayers];
      if (!newSeenPlayers.includes(opponent.player_id)) newSeenPlayers.push(opponent.player_id);

      const payload = {
        mode,
        league_ids: leagueIds,
        difficulty,
        chosen_player_id: chosenPlayerId,
        anchor_player_id: anchor.player_id,
        anchor_value: anchorVal,
        opponent_player_id: opponent.player_id,
        // Send opponent as null because it's stateless hidden, backend will fetch it
        opponent_value: null,
        score,
        year,
        stat_field,
        seen_players: newSeenPlayers,
      };

      const res = await highLowApi.answer(payload);
      
      if (res.data.game_over) {
        setGuessResult({
          correct: false,
          score: res.data.final_score,
          left_val: anchor === left_player ? res.data.anchor_value_revealed : res.data.opponent_value_revealed,
          right_val: anchor === left_player ? res.data.opponent_value_revealed : res.data.anchor_value_revealed,
          correct_player_id: res.data.correct_player_id
        });
      } else {
        // Correct, next round
        setGameState({
          ...gameState,
          left_player: res.data.left_player,
          right_player: res.data.right_player,
          score: res.data.score,
          coefficient: res.data.coefficient || gameState.coefficient,
        });
        
        // Update seen players with the new opponent
        if (res.data.right_player) {
          setSeenPlayers(prev => {
            if (!prev.includes(res.data.right_player.player_id)) {
              return [...prev, res.data.right_player.player_id];
            }
            return prev;
          });
        }
      }
    } catch (err) {
      setError('Error checking answer');
      console.error(err);
    }
    setLoading(false);
  };

  if (gameState && guessResult?.game_over !== false) {
    // Game Over screen handling logic inside the game UI
  }

  return (
    <div className="page container animate-fade-in">
      {!gameState || guessResult ? (
        <div className="card-glass max-w-2xl mx-auto">
          <h1 className="page-title text-center mb-8">High-Low Quiz</h1>
          
          {guessResult && (
            <div className={`alert ${guessResult.correct ? 'alert-success' : 'alert-error'} mb-8`}>
              <div>
                <h3 className="font-bold text-lg mb-1">{guessResult.correct ? 'Correct!' : 'Game Over!'}</h3>
                <p>Your final score is: <span className="font-bold">{guessResult.score}</span></p>
              </div>
            </div>
          )}

          <div className="form-group mb-6">
            <label className="form-label">Game Mode</label>
            <select className="input select" value={mode} onChange={(e) => setMode(Number(e.target.value))}>
              {MODES.map(m => (
                <option key={m.id} value={m.id}>{m.label}</option>
              ))}
            </select>
          </div>

          {(mode === 2 || mode === 4) && (
            <div className="mb-6">
              <SeasonSelector selectedSeason={year} onChange={setYear} />
            </div>
          )}

          {(mode === 4 || mode === 5) && (
            <div className="form-group mb-6">
              <label className="form-label">Statistic Category</label>
              <select className="input select" value={statField} onChange={(e) => setStatField(e.target.value)}>
                <option value="goals">Goals</option>
                <option value="assists">Assists</option>
                <option value="yellow_cards">Yellow Cards</option>
                <option value="red_cards">Red Cards</option>
                <option value="minutes_played">Minutes Played</option>
              </select>
            </div>
          )}

          <div className="mb-6">
            <LeagueSelector selectedLeagues={leagueIds} onChange={setLeagueIds} />
          </div>

          <div className="form-group mb-8">
            <label className="form-label">Difficulty</label>
            <div className="difficulty-grid">
              {DIFFICULTIES.map(d => (
                <div 
                  key={d.id} 
                  className={`difficulty-card ${difficulty === d.id ? 'selected' : ''}`}
                  onClick={() => setDifficulty(d.id)}
                >
                  <div className="difficulty-icon">{d.icon}</div>
                  <div className="difficulty-name">{d.label}</div>
                  <div className="difficulty-desc">{d.desc}</div>
                </div>
              ))}
            </div>
          </div>

          {error && <div className="alert alert-error mb-6">{error}</div>}

          <button 
            className="btn btn-primary btn-lg w-full"
            onClick={startGame}
            disabled={loading}
          >
            {loading ? 'Loading...' : (guessResult ? 'Play Again' : 'Start Game')}
          </button>
        </div>
      ) : (
        <div className="animate-slide-up max-w-4xl mx-auto">
          <div className="flex justify-between items-center mb-8">
            <div>
              <h2 className="text-xl font-bold">{gameState.stat_label}</h2>
              <p className="text-gray-400 text-sm">Choose the player with the higher value.</p>
            </div>
            <div className="score-display">
              <span className="score-label">SCORE</span>
              {gameState.score}
            </div>
          </div>

          <div className="grid-vs">
            <PlayerCard 
              player={gameState.left_player} 
              onSelect={() => handleGuess(gameState.left_player.player_id)}
              disabled={loading}
            />
            
            <div className="vs-divider">VS</div>
            
            <PlayerCard 
              player={gameState.right_player} 
              onSelect={() => handleGuess(gameState.right_player.player_id)}
              disabled={loading}
            />
          </div>
        </div>
      )}
    </div>
  );
}

function PlayerCard({ player, onSelect, disabled }) {
  const isHidden = player.market_value_in_eur == null && player.stat_value == null;
  const value = player.market_value_in_eur !== undefined && player.market_value_in_eur !== null ? player.market_value_in_eur : player.stat_value;

  const displayValue = () => {
    if (isHidden) return <div className="player-value-hidden">? ? ?</div>;
    // Format number nicely
    if (player.market_value_in_eur !== undefined) {
      if (value >= 1000000) return `€${(value / 1000000).toFixed(1)}M`;
      return `€${(value / 1000).toFixed(0)}K`;
    }
    return value;
  };

  return (
    <div className={`player-card ${disabled ? 'opacity-50 pointer-events-none' : ''}`} onClick={onSelect}>
      <img src={player.image_url || 'https://via.placeholder.com/120?text=No+Image'} alt={player.name} className="player-avatar" />
      <h3 className="player-name">{player.name}</h3>
      <p className="player-club">{player.current_club_name || player.position || 'Player'}</p>
      <div className="mt-4">
        {displayValue()}
      </div>
    </div>
  );
}
