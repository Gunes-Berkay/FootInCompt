from django.test import TestCase
from rest_framework.test import APIClient
from core.models import Player, Appearance, Competition, Game, Club
from datetime import date

class StatsQuizAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.comp = Competition.objects.create(competition_id='L1', name='Test League')
        self.club = Club.objects.create(club_id=1, name='Test Club', domestic_competition=self.comp)
        
        self.p1 = Player.objects.create(player_id=1, name='Lionel Messi', last_name='Messi', current_club=self.club, current_club_domestic_competition=self.comp)
        self.p2 = Player.objects.create(player_id=2, name='Cristiano Ronaldo', last_name='Ronaldo', current_club=self.club, current_club_domestic_competition=self.comp)
        self.p3 = Player.objects.create(player_id=3, name='Kylian Mbappe', last_name='Mbappe', current_club=self.club, current_club_domestic_competition=self.comp)
        
        self.game = Game.objects.create(game_id=1, competition=self.comp, season=2022, date=date(2022, 1, 1))
        
        Appearance.objects.create(appearance_id='A1', player=self.p1, game=self.game, competition=self.comp, player_club=self.club, goals=10, assists=5, player_name='Lionel Messi', date=date(2022, 1, 1))
        Appearance.objects.create(appearance_id='A2', player=self.p2, game=self.game, competition=self.comp, player_club=self.club, goals=8, assists=2, player_name='Cristiano Ronaldo', date=date(2022, 1, 1))
        Appearance.objects.create(appearance_id='A3', player=self.p3, game=self.game, competition=self.comp, player_club=self.club, goals=5, assists=8, player_name='Kylian Mbappe', date=date(2022, 1, 1))

    def test_start_game_player_season(self):
        res = self.client.post('/api/statsquiz/start/', {'mode': 'player_season', 'league_ids': ['L1'], 'year': 2022, 'stat_field': 'goals'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('question', res.data)
        self.assertEqual(len(res.data['question']['entries']), 3)
        # The view sets name: None for entries sent to frontend
        self.assertIsNone(res.data['question']['entries'][0]['name']) 
        self.assertEqual(res.data['question']['entries'][0]['stat_value'], 10) # Messi's 10 goals

    def test_submit_answer(self):
        # Start game to get question meta
        start_res = self.client.post('/api/statsquiz/start/', {'mode': 'player_season', 'league_ids': ['L1'], 'year': 2022, 'stat_field': 'goals'}, format='json')
        question_meta = start_res.data['question']['question_meta']
        
        # Messi, Ronaldo, Mbappe
        res = self.client.post('/api/statsquiz/answer/', {
            'question_meta': question_meta,
            'answers': ['Messi', 'Ronaldo', 'Mbappe'],
            'score': 0
        }, format='json')
        
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['results'][0]['is_correct'], True)
        self.assertEqual(res.data['results'][1]['is_correct'], True)
        self.assertEqual(res.data['results'][2]['is_correct'], True)
        self.assertEqual(res.data['score'], 30) # 3 correct * 10

    def test_submit_incorrect_answer(self):
        start_res = self.client.post('/api/statsquiz/start/', {'mode': 'player_season', 'league_ids': ['L1'], 'year': 2022, 'stat_field': 'goals'}, format='json')
        question_meta = start_res.data['question']['question_meta']
        
        # Rank 1: Messi (10), Rank 2: Ronaldo (8), Rank 3: Mbappe (5)
        # Answers: ['Ronaldo', 'Messi', 'Mbappe']
        # i=0: 'ronaldo' != 'messi' -> is_correct=False, score = max(0, 0-5) = 0
        # i=1: 'messi' != 'ronaldo' -> is_correct=False, score = max(0, 0-5) = 0
        # i=2: 'mbappe' == 'mbappe' -> is_correct=True, score = 0 + 10 = 10
        res = self.client.post('/api/statsquiz/answer/', {
            'question_meta': question_meta,
            'answers': ['Ronaldo', 'Messi', 'Mbappe'],
            'score': 0
        }, format='json')
        
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data['results'][0]['is_correct'], False)
        self.assertEqual(res.data['score'], 10) 

