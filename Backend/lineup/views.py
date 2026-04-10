"""
Lineup Quiz views (Mode 3):
- GET match lineup for a random game matching league/team/season filters
- Return hidden player + formation + teammates
- POST hint to reveal one clue
- POST answer to check surname guess
"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q
from core.models import Game, GameLineup, Player


HINT_FIELDS = [
    'position', 'number', 'nationality', 'height', 'foot', 'age', 'current_club'
]


class LineupQuizStartView(APIView):
    """
    POST /api/lineup/start/
    {
        "league_ids": ["L1", ...],
        "team_ids": [123, 456],    // optional
        "seasons": [2019, 2020],   // optional
    }
    """
    def post(self, request):
        league_ids = request.data.get('league_ids', [])
        team_name = request.data.get('team_name')
        team_ids = request.data.get('team_ids', [])
        seasons = request.data.get('seasons', [])

        qs = Game.objects.all()
        if league_ids:
            qs = qs.filter(competition_id__in=league_ids)
            
        if seasons:
            try:
                seasons = [int(s) for s in seasons]
                qs = qs.filter(season__in=seasons)
            except (ValueError, TypeError):
                pass

        if team_ids:
            qs = qs.filter(Q(home_club_id__in=team_ids) | Q(away_club_id__in=team_ids))
        elif team_name:
            qs = qs.filter(Q(home_club_name__icontains=team_name) | Q(away_club_name__icontains=team_name))

        # Only games that have lineup data
        qs_with_lineups = qs.filter(lineups__isnull=False).distinct()
        
        count = qs_with_lineups.count()
        if count == 0:
            # Fallback: check if we have ANY games at all for these filters
            total_matching_games = qs.count()
            if total_matching_games > 0:
                return Response({'error': f'Found {total_matching_games} matching games, but none have lineup data imported.'}, status=404)
            return Response({'error': 'No games found for given filters'}, status=404)

        game = qs_with_lineups[random.randint(0, min(count - 1, 999))]

        # Pick a club from the game (home or away - if team_name filter, prefer that team)
        club_id = None
        if team_name:
            if team_name.lower() in game.home_club_name.lower():
                club_id = game.home_club_id
                club_name = game.home_club_name
                formation = game.home_club_formation
            elif team_name.lower() in game.away_club_name.lower():
                club_id = game.away_club_id
                club_name = game.away_club_name
                formation = game.away_club_formation
        
        if not club_id:
            if random.choice([True, False]):
                club_id = game.home_club_id
                club_name = game.home_club_name
                formation = game.home_club_formation
            else:
                club_id = game.away_club_id
                club_name = game.away_club_name
                formation = game.away_club_formation

        starters = list(
            GameLineup.objects.filter(
                game=game, club_id=club_id, type='starting_lineup'
            ).select_related('player')
        )

        if not starters:
            return Response({'error': 'No lineup data for this game'}, status=404)

        # Pick one player to hide
        target = random.choice(starters)
        others = [p for p in starters if p.game_lineups_id != target.game_lineups_id]

        # Build target player clues
        target_player = target.player
        clues = self._build_clues(target, target_player, game)

        return Response({
            'game_id': game.game_id,
            'date': str(game.date),
            'competition_id': game.competition_id,
            'season': game.season,
            'club_name': club_name,
            'formation': formation,
            'target_lineup_id': target.game_lineups_id,
            'surname_length': len(target.player_name.split()[-1]) if target.player_name else 0,
            'teammates': [
                {
                    'name': p.player_name,
                    'position': p.position,
                    'number': p.number,
                    'team_captain': p.team_captain,
                }
                for p in others
            ],
            'clues': clues,
            'revealed_clues': [],
            'score': 0,
        })

    def _build_clues(self, lineup_entry, player, game):
        clues = [
            {'key': 'position', 'label': 'Position', 'value': lineup_entry.position},
            {'key': 'number', 'label': 'Shirt Number', 'value': lineup_entry.number},
        ]
        if player:
            clues += [
                {'key': 'nationality', 'label': 'Nationality', 'value': player.country_of_citizenship},
                {'key': 'height', 'label': 'Height (cm)', 'value': player.height_in_cm},
                {'key': 'foot', 'label': 'Preferred Foot', 'value': player.foot},
                {'key': 'sub_position', 'label': 'Sub Position', 'value': player.sub_position},
                {'key': 'date_of_birth', 'label': 'Date of Birth', 'value': str(player.date_of_birth) if player.date_of_birth else None},
            ]
        return clues


class LineupHintView(APIView):
    """
    POST /api/lineup/hint/
    {
        "game_id": 12345,
        "target_lineup_id": "abc",
        "revealed_clues": ["position", "number"],
    }
    Returns next unrevealed clue.
    """
    def post(self, request):
        game_id = request.data.get('game_id')
        target_lineup_id = request.data.get('target_lineup_id')
        revealed_clues = request.data.get('revealed_clues', [])

        try:
            lineup = GameLineup.objects.select_related('player').get(
                game_lineups_id=target_lineup_id
            )
        except GameLineup.DoesNotExist:
            return Response({'error': 'Lineup not found'}, status=404)

        game = lineup.game
        all_clues = LineupQuizStartView()._build_clues(lineup, lineup.player, game)
        unrevealed = [c for c in all_clues if c['key'] not in revealed_clues]

        if not unrevealed:
            return Response({'hint': None, 'message': 'All clues revealed', 'revealed_clues': revealed_clues})

        hint = random.choice(unrevealed)
        return Response({
            'hint': hint,
            'revealed_clues': revealed_clues + [hint['key']],
        })


class LineupAnswerView(APIView):
    """
    POST /api/lineup/answer/
    {
        "target_lineup_id": "abc",
        "guess": "Salah",
        "score": 10,
        "penalty": -5,  // penalty per wrong guess
    }
    """
    def post(self, request):
        target_lineup_id = request.data.get('target_lineup_id')
        guess = (request.data.get('guess') or '').strip().lower()
        score = request.data.get('score', 0)
        penalty = request.data.get('penalty', -5)

        try:
            lineup = GameLineup.objects.get(game_lineups_id=target_lineup_id)
        except GameLineup.DoesNotExist:
            return Response({'error': 'Lineup not found'}, status=404)

        correct_surname = lineup.player_name.split()[-1].lower() if lineup.player_name else ''
        is_correct = guess == correct_surname

        if is_correct:
            new_score = score + 20
            return Response({
                'correct': True,
                'correct_name': lineup.player_name,
                'score': new_score,
            })
        else:
            new_score = max(0, score + penalty)
            return Response({
                'correct': False,
                'score': new_score,
                'message': 'Wrong guess, try again or use a hint',
            })
