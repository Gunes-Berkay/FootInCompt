from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Player, Game, Competition, Club, GameLineup
from datetime import date

class LineupQuizAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.comp = Competition.objects.create(competition_id='L1', name='Test League')
        self.club = Club.objects.create(club_id=1, name='Test Club', domestic_competition=self.comp)
        self.p1 = Player.objects.create(player_id=1, name='Mohamed Salah', last_name='Salah', current_club=self.club)
        self.p2 = Player.objects.create(player_id=2, name='Virgil van Dijk', last_name='van Dijk', current_club=self.club)
        
        self.game = Game.objects.create(
            game_id=1, competition=self.comp, season=2022, date=date(2022, 1, 1),
            home_club=self.club, home_club_name='Test Club', home_club_formation='4-3-3'
        )
        
        # Create lineups
        self.l1 = GameLineup.objects.create(
            game_lineups_id='L1', game=self.game, player=self.p1, club=self.club, 
            player_name='Mohamed Salah', type='starting_lineup', position='RW', number=11
        )
        self.l2 = GameLineup.objects.create(
            game_lineups_id='L2', game=self.game, player=self.p2, club=self.club, 
            player_name='Virgil van Dijk', type='starting_lineup', position='CB', number=4
        )

    def test_start_game(self):
        res = self.client.post('/api/lineup/start/', {'league_ids': ['L1']}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('target_lineup_id', res.data)
        self.assertIn('clues', res.data)

    def test_hint(self):
        # We need to know which lineup_id was chosen or just use a specific one if supported
        # The view picks a random lineup from valid games
        start_res = self.client.post('/api/lineup/start/', {'league_ids': ['L1']}, format='json')
        target_id = start_res.data['target_lineup_id']
        game_id = start_res.data['game_id']
        
        res = self.client.post('/api/lineup/hint/', {
            'game_id': game_id,
            'target_lineup_id': target_id,
            'revealed_clues': []
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('hint', res.data)
        self.assertEqual(len(res.data['revealed_clues']), 1)

    def test_answer_correct(self):
        # For Salah (player_id=1, lineup_id='L1' in DB)
        res = self.client.post('/api/lineup/answer/', {
            'target_lineup_id': 'L1',
            'guess': 'Salah',
            'score': 0
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], True)
        self.assertEqual(res.data['score'], 20)

    def test_answer_incorrect(self):
        res = self.client.post('/api/lineup/answer/', {
            'target_lineup_id': 'L1',
            'guess': 'Mane',
            'score': 10
        }, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['correct'], False)
        # 10 - 5 = 5
        self.assertEqual(res.data['score'], 5)
