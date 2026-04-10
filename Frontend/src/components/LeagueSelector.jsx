import { useState, useEffect } from 'react';
import { coreApi } from '../api';

export default function LeagueSelector({ selectedLeagues, onChange }) {
  const [leagues, setLeagues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    coreApi.getLeagues()
      .then(res => {
        setLeagues(res.data);
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setError('Failed to load leagues');
        setLoading(false);
      });
  }, []);

  const toggleLeague = (id) => {
    if (selectedLeagues.includes(id)) {
      onChange(selectedLeagues.filter(l => l !== id));
    } else {
      onChange([...selectedLeagues, id]);
    }
  };

  if (loading) return <div className="text-sm text-gray-400">Loading leagues...</div>;
  if (error) return <div className="text-sm text-red-500">{error}</div>;

  return (
    <div className="form-group">
      <label className="form-label">Select Leagues</label>
      <div className="league-grid">
        {leagues.map(l => (
          <button
            key={l.competition_id}
            type="button"
            className={`league-chip ${selectedLeagues.includes(l.competition_id) ? 'selected' : ''}`}
            onClick={() => toggleLeague(l.competition_id)}
          >
            {l.name}
          </button>
        ))}
      </div>
    </div>
  );
}
