from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Player, Appearance, Competition, Club, Game
from datetime import date

class PlayerFinderAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.comp = Competition.objects.create(competition_id='L1', name='Test League')
        self.club = Club.objects.create(club_id=1, name='Test Club', domestic_competition=self.comp)
        self.p1 = Player.objects.create(
            player_id=1, name='Thomas Muller', last_name='Muller', 
            country_of_citizenship='Germany', position='Attack', 
            market_value_in_eur=30000000, current_club=self.club,
            current_club_domestic_competition=self.comp
        )
        
        # View threshold is 50 appearances
        game = Game.objects.create(game_id=1, competition=self.comp, season=2022, date=date(2022,1,1))
        for i in range(55):
            Appearance.objects.create(
                appearance_id=f'A{i}', player=self.p1, game=game, competition=self.comp, 
                player_club=self.club, player_name='Thomas Muller', date=date(2022, 1, 1)
            )

    def test_start_game(self):
        # Default min_appearances is 50
        res = self.client.post('/api/playerfinder/start/', {'league_ids': ['L1']}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['player_id'], 1)
        self.assertIn('clues', res.data)

    def test_hint(self):
        res = self.client.post('/api/playerfinder/hint/', {
            'player_id': 1,
            'revealed_clue_keys': [],
            'score': 10
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('hint', res.data)
        # Score penalty in view is actually 5 for hint? Let's verify view
        # Actually view penality is 3. 10 - 3 = 7.
        self.assertEqual(res.data['score'], 7)

    def test_answer_correct(self):
        res = self.client.post('/api/playerfinder/answer/', {
            'player_id': 1,
            'guess': 'muller',
            'score': 10
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], True)
        self.assertEqual(res.data['score'], 35) # 10 + 25
        
    def test_answer_incorrect(self):
        res = self.client.post('/api/playerfinder/answer/', {
            'player_id': 1,
            'guess': 'Wrong',
            'score': 10
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], False)
        # View penalty is 5. 10 - 5 = 5.
        self.assertEqual(res.data['score'], 5)
