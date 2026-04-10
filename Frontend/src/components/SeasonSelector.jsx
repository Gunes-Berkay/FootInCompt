import { useState, useEffect } from 'react';

export default function SeasonSelector({ selectedSeason, onChange }) {
  // Football seasons often range from late 90s to current.
  // We can fetch this from an API if needed, but for now a range is decent.
  const currentYear = new Date().getFullYear();
  const years = [];
  for (let y = currentYear; y >= 2000; y--) {
    years.push(y);
  }

  return (
    <div className="form-group">
      <label className="form-label text-xs uppercase tracking-widest text-gray-500 mb-2 block">Season / Year</label>
      <div className="relative">
        <select 
          className="input w-full appearance-none pr-10" 
          value={selectedSeason || ""} 
          onChange={e => onChange(e.target.value ? parseInt(e.target.value) : null)}
        >
          <option value="">All Seasons</option>
          {years.map(y => (
            <option key={y} value={y}>{y}</option>
          ))}
        </select>
        <div className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-gray-400">
            ▼
        </div>
      </div>
    </div>
  );
}
