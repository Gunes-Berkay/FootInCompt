from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Game, Competition, Club
from datetime import date

class TournamentAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.comp = Competition.objects.create(competition_id='WC', name='World Cup', type='International Cup')
        self.c1 = Club.objects.create(club_id=1, name='Team A')
        self.c2 = Club.objects.create(club_id=2, name='Team B')
        
        # Game with 'Final' in round to trigger filtering logic
        self.g1 = Game.objects.create(
            game_id=1, competition=self.comp, season=2022, round='Final',
            home_club=self.c1, away_club=self.c2, home_club_name='Team A', away_club_name='Team B',
            home_club_goals=2, away_club_goals=1, date=date(2022, 12, 1)
        )

    def test_start_game(self):
        res = self.client.post('/api/tournament/start/', {
            'competition_id': 'WC', 
            'season': 2022,
            'num_hidden': 1
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('rounds', res.data)
        self.assertIn('hidden_teams', res.data)

    def test_answer_correct(self):
        # View uses 'guess' vs 'correct_team' provided in request.data (simple comparison)
        res = self.client.post('/api/tournament/answer/', {
            'guess': 'Team A',
            'correct_team': 'Team A',
            'score': 0
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], True)
        self.assertEqual(res.data['score'], 10)

    def test_answer_incorrect(self):
        res = self.client.post('/api/tournament/answer/', {
            'guess': 'Wrong',
            'correct_team': 'Team A',
            'score': 10
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], False)
        self.assertEqual(res.data['score'], 5) # 10 - 5
