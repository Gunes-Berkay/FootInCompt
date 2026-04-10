from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Player, Transfer, Club, Competition
from datetime import date

class TransfersQuizAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.comp = Competition.objects.create(competition_id='L1', name='Test League')
        self.c1 = Club.objects.create(club_id=1, name='Source Club', domestic_competition=self.comp)
        self.c2 = Club.objects.create(club_id=2, name='Dest Club', domestic_competition=self.comp)
        self.c3 = Club.objects.create(club_id=3, name='High Spender Club', domestic_competition=self.comp)
        self.p1 = Player.objects.create(player_id=1, name='Neymar Jr', last_name='Jr')
        
        # Transfer fee in EUR
        self.t1 = Transfer.objects.create(
            player=self.p1, transfer_date=date(2022, 8, 1), transfer_season='22/23',
            from_club=self.c1, to_club=self.c2, from_club_name='Source Club', to_club_name='Dest Club',
            transfer_fee=100000000, player_name='Neymar Jr', market_value_in_eur=100000000
        )
        self.t2 = Transfer.objects.create(
            player=self.p1, transfer_date=date(2022, 9, 1), transfer_season='22/23',
            from_club=self.c1, to_club=self.c3, from_club_name='Source Club', to_club_name='High Spender Club',
            transfer_fee=200000000, player_name='Neymar Jr', market_value_in_eur=100000000
        )

    def test_start_game_mode_1(self):
        # Mode 1: Club season spend
        res = self.client.post('/api/transfers/start/', {'mode': 1, 'league_ids': ['L1'], 'season': '22/23'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('left', res.data)
        self.assertIn('right', res.data)
        # Verify left_value and right_value are present for answer verification
        self.assertIn('left_value', res.data)
        self.assertIn('right_value', res.data)

    def test_answer_correct(self):
        # Left value 100M, Right value 200M (randomized order, but let's assume specific comparison)
        res = self.client.post('/api/transfers/answer/', {
            'chosen_side': 'right',
            'left_value': 100000000,
            'right_value': 200000000,
            'score': 0
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], True)
        self.assertEqual(res.data['score'], 10)

    def test_answer_incorrect(self):
        res = self.client.post('/api/transfers/answer/', {
            'chosen_side': 'left',
            'left_value': 100000000,
            'right_value': 200000000,
            'score': 10
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], False)
        self.assertEqual(res.data['score'], 5) # 10 - 5
