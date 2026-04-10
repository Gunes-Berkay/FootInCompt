from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Player, PlayerValuation, Appearance, Competition, Game
from datetime import date

class HighLowAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.comp = Competition.objects.create(competition_id='L1', name='Test League')
        
        # Create players with sufficient data to always have above average results
        self.p1 = Player.objects.create(player_id=1, name='Player 1', current_club_domestic_competition=self.comp, market_value_in_eur=100000, highest_market_value_in_eur=150000)
        self.p2 = Player.objects.create(player_id=2, name='Player 2', current_club_domestic_competition=self.comp, market_value_in_eur=500000, highest_market_value_in_eur=500000)
        self.p3 = Player.objects.create(player_id=3, name='Player 3', current_club_domestic_competition=self.comp, market_value_in_eur=900000, highest_market_value_in_eur=1000000)
        self.p4 = Player.objects.create(player_id=4, name='Player 4', current_club_domestic_competition=self.comp, market_value_in_eur=2000000, highest_market_value_in_eur=2000000)
        
        # Create Valuations
        PlayerValuation.objects.create(player=self.p1, player_club_domestic_competition=self.comp, date=date(2020, 5, 5), market_value_in_eur=80000)
        PlayerValuation.objects.create(player=self.p2, player_club_domestic_competition=self.comp, date=date(2020, 6, 6), market_value_in_eur=400000)
        PlayerValuation.objects.create(player=self.p3, player_club_domestic_competition=self.comp, date=date(2020, 7, 7), market_value_in_eur=800000)
        PlayerValuation.objects.create(player=self.p4, player_club_domestic_competition=self.comp, date=date(2020, 8, 8), market_value_in_eur=1800000)
        
        # Create Game
        self.game = Game.objects.create(game_id=1, competition=self.comp, season=2020, date=date(2020, 1, 1))
        
        # Create Appearances
        Appearance.objects.create(appearance_id='A1', player=self.p1, competition=self.comp, game=self.game, date=date(2020, 1, 1), goals=1, assists=1, player_name='Player 1')
        Appearance.objects.create(appearance_id='A2', player=self.p2, competition=self.comp, game=self.game, date=date(2020, 2, 2), goals=2, assists=0, player_name='Player 2')
        Appearance.objects.create(appearance_id='A3', player=self.p3, competition=self.comp, game=self.game, date=date(2020, 3, 3), goals=5, assists=3, player_name='Player 3')
        Appearance.objects.create(appearance_id='A4', player=self.p4, competition=self.comp, game=self.game, date=date(2020, 4, 4), goals=10, assists=5, player_name='Player 4')

    def test_start_mode_1(self):
        res = self.client.post('/api/highlow/start/', {'mode': 1, 'league_ids': ['L1'], 'difficulty': 'medium'}, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertIn('left_player', res.data)
        self.assertIn('right_player', res.data)

    def test_start_mode_2(self):
        res = self.client.post('/api/highlow/start/', {'mode': 2, 'league_ids': ['L1'], 'difficulty': 'medium', 'year': 2020}, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data['year'], 2020)

    def test_start_mode_3(self):
        res = self.client.post('/api/highlow/start/', {'mode': 3, 'league_ids': ['L1'], 'difficulty': 'medium'}, format='json')
        self.assertEqual(res.status_code, 200, res.data)

    def test_start_mode_4_and_5(self):
        # Historical Stat
        res = self.client.post('/api/highlow/start/', {'mode': 4, 'league_ids': ['L1'], 'difficulty': 'medium', 'year': 2020, 'stat_field': 'goals'}, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data['stat_field'], 'goals')
        
        # All Time Stat
        res2 = self.client.post('/api/highlow/start/', {'mode': 5, 'league_ids': ['L1'], 'difficulty': 'medium', 'stat_field': 'assists'}, format='json')
        self.assertEqual(res2.status_code, 200, res2.data)

    def test_answer_correct(self):
        payload = {
            'mode': 1,
            'league_ids': ['L1'],
            'difficulty': 'medium',
            'chosen_player_id': 2,
            'anchor_player_id': 1,
            'anchor_value': 100000,
            'opponent_player_id': 2,
            'opponent_value': 500000,
            'score': 0,
            'seen_players': [1, 2]
        }
        res = self.client.post('/api/highlow/answer/', payload, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data['correct'], True)
        self.assertEqual(res.data['game_over'], False)
        self.assertEqual(res.data['score'], 1)

    def test_answer_incorrect(self):
        payload = {
            'mode': 1,
            'league_ids': ['L1'],
            'difficulty': 'medium',
            'chosen_player_id': 1,
            'anchor_player_id': 3,
            'anchor_value': 900000,
            'opponent_player_id': 1,
            'opponent_value': 100000,
            'score': 5,
            'seen_players': [3, 1]
        }
        res = self.client.post('/api/highlow/answer/', payload, format='json')
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data['correct'], False)
        self.assertEqual(res.data['game_over'], True)
        self.assertEqual(res.data['final_score'], 5)
