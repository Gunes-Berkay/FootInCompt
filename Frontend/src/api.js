import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

export const coreApi = {
  getLeagues: () => api.get('/core/leagues/'),
  getCompetitions: () => api.get('/core/competitions/'),
  getSeasons: () => api.get('/core/seasons/'),
}

export const highLowApi = {
  start: (data) => api.post('/highlow/start/', data),
  answer: (data) => api.post('/highlow/answer/', data),
}

export const statsQuizApi = {
  start: (data) => api.post('/statsquiz/start/', data),
  next: (data) => api.post('/statsquiz/next/', data),
  answer: (data) => api.post('/statsquiz/answer/', data),
}

export const lineupApi = {
  start: (data) => api.post('/lineup/start/', data),
  hint: (data) => api.post('/lineup/hint/', data),
  answer: (data) => api.post('/lineup/answer/', data),
}

export const matchEventsApi = {
  start: (data) => api.post('/matchevents/start/', data),
  answer: (data) => api.post('/matchevents/answer/', data),
}

export const tournamentApi = {
  start: (data) => api.post('/tournament/start/', data),
  answer: (data) => api.post('/tournament/answer/', data),
}

export const transfersApi = {
  start: (data) => api.post('/transfers/start/', data),
  answer: (data) => api.post('/transfers/answer/', data),
}

export const playerFinderApi = {
  start: (data) => api.post('/playerfinder/start/', data),
  hint: (data) => api.post('/playerfinder/hint/', data),
  answer: (data) => api.post('/playerfinder/answer/', data),
}

export default api
