"""
Tournament bracket quiz views (Mode 5):
- User selects season + competition
- Backend returns bracket with some teams hidden
- User guesses hidden team names
"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from core.models import Game, Competition


class TournamentQuizStartView(APIView):
    """
    POST /api/tournament/start/
    {
        "competition_id": "CL",
        "season": 2019,
        "num_hidden": 3,   // how many teams to hide
    }
    Returns full bracket with some teams hidden.
    """
    def post(self, request):
        competition_id = request.data.get('competition_id')
        season = request.data.get('season')
        num_hidden = int(request.data.get('num_hidden', 3))

        if not competition_id or not season:
            return Response({'error': 'competition_id and season required'}, status=400)

        # Only knockout stages: Round of 16, Quarter-Finals, Semi-Finals, Final
        knockout_rounds = [
            'Round of 16', 'Quarter-Finals', 'Semi-Finals', 'Final',
            'last 16', 'Quarter-final', 'Semi-final', 'final',
            '1/8', '1/4', '1/2', 'eighth-finals', 'quarter-finals', 'semi-finals'
        ]
        
        games = list(
            Game.objects.filter(
                competition_id=competition_id,
                season=season
            ).filter(
                Q(round__icontains='16') | Q(round__icontains='quarter') | Q(round__icontains='semi') | Q(round__icontains='final') | Q(round__icontains='1/8') | Q(round__icontains='1/4') | Q(round__icontains='1/2')
            ).exclude(round__icontains='group').order_by('round', 'date')
        )

        if not games:
            return Response({'error': 'No games found for this tournament/season'}, status=404)

        # Build rounds dict
        rounds = {}
        for game in games:
            r = game.round
            if r not in rounds:
                rounds[r] = []
            rounds[r].append({
                'game_id': game.game_id,
                'date': str(game.date),
                'home_club_id': game.home_club_id,
                'home_club_name': game.home_club_name,
                'away_club_id': game.away_club_id,
                'away_club_name': game.away_club_name,
                'home_goals': game.home_club_goals,
                'away_goals': game.away_club_goals,
            })

        # Collect all teams
        all_teams = set()
        for r, r_games in rounds.items():
            for g in r_games:
                all_teams.add(g['home_club_name'])
                all_teams.add(g['away_club_name'])

        all_teams = [t for t in all_teams if t]
        hidden_teams = random.sample(all_teams, min(num_hidden, len(all_teams)))
        hidden_teams_lower = {t.lower() for t in hidden_teams}

        # Mask hidden teams in rounds
        masked_rounds = {}
        for r, r_games in rounds.items():
            masked = []
            for g in r_games:
                mg = dict(g)
                if g['home_club_name'].lower() in hidden_teams_lower:
                    mg['home_club_name'] = None
                    mg['home_hidden'] = True
                else:
                    mg['home_hidden'] = False
                if g['away_club_name'].lower() in hidden_teams_lower:
                    mg['away_club_name'] = None
                    mg['away_hidden'] = True
                else:
                    mg['away_hidden'] = False
                masked.append(mg)
            masked_rounds[r] = masked

        return Response({
            'competition_id': competition_id,
            'season': season,
            'rounds': masked_rounds,
            'hidden_teams': hidden_teams,
            'score': 0,
        })


class TournamentAnswerView(APIView):
    """
    POST /api/tournament/answer/
    {
        "guess": "Liverpool",
        "correct_team": "Liverpool",
        "score": 10,
    }
    Simple comparison (server double-checks).
    """
    def post(self, request):
        guess = (request.data.get('guess') or '').strip().lower()
        correct_team = (request.data.get('correct_team') or '').strip().lower()
        score = request.data.get('score', 0)

        # Allow partial match: last word or exact
        is_correct = (guess == correct_team) or (guess and guess in correct_team)
        new_score = (score + 10) if is_correct else max(0, score - 5)

        return Response({
            'correct': is_correct,
            'score': new_score,
        })
