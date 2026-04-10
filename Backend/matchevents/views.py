"""
Match Events Quiz views (Mode 4):
- Pick a random game matching filters
- Return all events with 1+ events hidden (minute shown, player hidden)
- User guesses hidden event player surnames
"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Q
from core.models import Game, GameEvent


class MatchEventsStartView(APIView):
    """
    POST /api/matchevents/start/
    {
        "league_ids": ["L1", ...],
        "team_ids": [123],       // optional
        "seasons": [2019],       // optional
        "num_hidden": 2,         // how many events to hide (default: 2)
    }
    """
    def post(self, request):
        league_ids = request.data.get('league_ids', [])
        team_ids = request.data.get('team_ids', [])
        seasons = request.data.get('seasons', [])
        num_hidden = int(request.data.get('num_hidden', 2))

        qs = Game.objects.filter(competition_id__in=league_ids) if league_ids else Game.objects.all()
        if seasons:
            qs = qs.filter(season__in=seasons)
        if team_ids:
            qs = qs.filter(Q(home_club_id__in=team_ids) | Q(away_club_id__in=team_ids))

        # Only games with events
        qs = qs.filter(events__isnull=False).distinct()
        count = qs.count()
        if count == 0:
            return Response({'error': 'No games found'}, status=404)

        game = qs[random.randint(0, min(count - 1, 999))]
        events = list(
            GameEvent.objects.filter(game=game)
            .exclude(type='substitutions')  # focus on goals/cards
            .order_by('minute')
            .select_related('player')
        )

        if not events:
            return Response({'error': 'No events for this game'}, status=404)

        # Choose events to hide (only those with a player)
        hideable = [e for e in events if e.player_id]
        if not hideable:
            return Response({'error': 'No hideable events'}, status=404)

        hidden_count = min(num_hidden, len(hideable))
        hidden_events = random.sample(hideable, hidden_count)
        hidden_ids = {e.game_event_id for e in hidden_events}

        serialized_events = []
        hidden_answers = {}

        for event in events:
            is_hidden = event.game_event_id in hidden_ids

            entry = {
                'game_event_id': event.game_event_id,
                'minute': event.minute,
                'type': event.type,
                'club_name': event.club_name,
                'description': event.description,
                'is_hidden': is_hidden,
                'player_name': None if is_hidden else (event.player.name if event.player else None),
            }

            if event.type == 'Goals' and event.player_assist:
                entry['assist_player_name'] = None if is_hidden else (
                    event.player_assist.name if event.player_assist else None
                )

            serialized_events.append(entry)

            if is_hidden:
                hidden_answers[event.game_event_id] = {
                    'player_name': event.player.name if event.player else '',
                    'surname': event.player.name.split()[-1] if event.player and event.player.name else '',
                }

        return Response({
            'game_id': game.game_id,
            'date': str(game.date),
            'competition_id': game.competition_id,
            'season': game.season,
            'home_club_name': game.home_club_name,
            'away_club_name': game.away_club_name,
            'home_club_goals': game.home_club_goals,
            'away_club_goals': game.away_club_goals,
            'events': serialized_events,
            'hidden_event_ids': list(hidden_ids),
            'score': 0,
            # Note: hidden_answers NOT sent to frontend - only used server-side
        })


class MatchEventsAnswerView(APIView):
    """
    POST /api/matchevents/answer/
    {
        "game_event_id": "abc123",
        "guess": "Salah",
        "score": 10,
    }
    Checks the surname guess for a hidden event.
    """
    def post(self, request):
        event_id = request.data.get('game_event_id')
        guess = (request.data.get('guess') or '').strip().lower()
        score = request.data.get('score', 0)

        try:
            event = GameEvent.objects.select_related('player').get(game_event_id=event_id)
        except GameEvent.DoesNotExist:
            return Response({'error': 'Event not found'}, status=404)

        if not event.player:
            return Response({'error': 'No player associated with this event'}, status=400)

        correct_surname = event.player.name.split()[-1].lower() if event.player.name else ''
        is_correct = guess == correct_surname

        new_score = (score + 15) if is_correct else max(0, score - 5)

        return Response({
            'correct': is_correct,
            'correct_name': event.player.name,
            'score': new_score,
        })
