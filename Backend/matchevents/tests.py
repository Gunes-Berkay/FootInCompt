from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Game, Competition, Club, GameEvent, Player
from datetime import date

class MatchEventsAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.comp = Competition.objects.create(competition_id='L1', name='Test League')
        self.home = Club.objects.create(club_id=1, name='Home Club', domestic_competition=self.comp)
        self.away = Club.objects.create(club_id=2, name='Away Club', domestic_competition=self.comp)
        self.p1 = Player.objects.create(player_id=1, name='Goal Scorer', last_name='Scorer')
        
        # Consistent with 2-1 final score
        self.game = Game.objects.create(
            game_id=1, competition=self.comp, season=2022, date=date(2022, 1, 1),
            home_club=self.home, away_club=self.away, home_club_name='Home Club', away_club_name='Away Club',
            home_club_goals=2, away_club_goals=1
        )
        
        # Events (Goals/Cards)
        # Event 1: Goal for Home (Hided later in test if player_id exists)
        GameEvent.objects.create(
            game_event_id='E1', game=self.game, minute=10, type='Goals', club=self.home, 
            player=self.p1, description='First goal', club_name='Home Club'
        )
        # Event 2: Goal for Away
        GameEvent.objects.create(
            game_event_id='E2', game=self.game, minute=30, type='Goals', club=self.away, 
            player=self.p1, description='Equalizer', club_name='Away Club'
        )
        # Event 3: Goal for Home
        GameEvent.objects.create(
            game_event_id='E3', game=self.game, minute=60, type='Goals', club=self.home, 
            player=self.p1, description='Winning goal', club_name='Home Club'
        )

    def test_start_game(self):
        res = self.client.post('/api/matchevents/start/', {'league_ids': ['L1']}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('events', res.data)
        self.assertEqual(res.data['home_club_goals'], 2)
        self.assertEqual(res.data['away_club_goals'], 1)

    def test_answer_correct(self):
        # Using E1 as answer target
        res = self.client.post('/api/matchevents/answer/', {
            'game_event_id': 'E1',
            'guess': 'scorer',
            'score': 0
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], True)
        self.assertEqual(res.data['score'], 15)

    def test_answer_incorrect(self):
        res = self.client.post('/api/matchevents/answer/', {
            'game_event_id': 'E1',
            'guess': 'Wrong',
            'score': 10
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], False)
        self.assertEqual(res.data['score'], 5) # 10 - 5
