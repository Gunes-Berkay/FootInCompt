"""
Player Finder quiz views (Mode 7):
- Pick a random player
- Return all clues (stats per club, totals, personal info) hidden
- Progressively reveal clues on request
- User guesses by surname
"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Sum, Count
from core.models import Player, Appearance, Transfer


def build_player_clues(player_id):
    """Build all clues for a player."""
    try:
        player = Player.objects.get(player_id=player_id)
    except Player.DoesNotExist:
        return None, None

    # Stats per club (from appearances)
    club_stats = (
        Appearance.objects.filter(player_id=player_id)
        .values('player_club__name')
        .annotate(
            appearances=Count('appearance_id'),
            goals=Sum('goals'),
            assists=Sum('assists'),
            yellow_cards=Sum('yellow_cards'),
            red_cards=Sum('red_cards'),
        )
        .order_by('-appearances')
    )

    club_stats_list = []
    for cs in club_stats:
        club_stats_list.append({
            'team_name': cs['player_club__name'] or 'Unknown Club',
            'appearances': cs['appearances'],
            'goals': cs['goals'] or 0,
            'assists': cs['assists'] or 0,
            'yellow_cards': cs['yellow_cards'] or 0,
            'red_cards': cs['red_cards'] or 0,
        })

    # Totals
    totals = (
        Appearance.objects.filter(player_id=player_id)
        .aggregate(
            total_appearances=Count('appearance_id'),
            total_goals=Sum('goals'),
            total_assists=Sum('assists'),
            total_yellow_cards=Sum('yellow_cards'),
            total_red_cards=Sum('red_cards'),
        )
    )

    # Positions played (from appearances)
    from django.db.models import Count as DCount
    # Use player sub_position from players table
    # Competitions played (from appearances)
    competitions = (
        Appearance.objects.filter(player_id=player_id)
        .values('competition_id')
        .annotate(cnt=DCount('competition_id'))
    )

    # Shirt numbers (from transfers/lineups context)
    from core.models import GameLineup
    shirt_numbers = list(
        GameLineup.objects.filter(player_id=player_id)
        .values_list('number', flat=True)
        .distinct()
    )

    # Clubs played for
    clubs_played = []
    for cs in club_stats_list:
        clubs_played.append({
            'team_name': cs['team_name'],
            'appearances': cs['appearances'],
            'goals': cs['goals'],
            'assists': cs['assists'],
            'yellow_cards': cs['yellow_cards'],
            'red_cards': cs['red_cards'],
        })

    # Check if retired (last_season)
    from datetime import date
    is_retired = player.last_season is not None and player.last_season < date.today().year - 1

    # Build full clue set
    clues = [
        {'key': 'nationality', 'label': 'Nationality', 'value': player.country_of_citizenship, 'category': 'personal'},
        {'key': 'position', 'label': 'Position', 'value': player.position, 'category': 'personal'},
        {'key': 'sub_position', 'label': 'Sub Position', 'value': player.sub_position, 'category': 'personal'},
        {'key': 'foot', 'label': 'Preferred Foot', 'value': player.foot, 'category': 'personal'},
        {'key': 'height', 'label': 'Height (cm)', 'value': player.height_in_cm, 'category': 'personal'},
        {'key': 'date_of_birth', 'label': 'Date of Birth', 'value': str(player.date_of_birth) if player.date_of_birth else None, 'category': 'personal'},
        {'key': 'is_retired', 'label': 'Status', 'value': 'Retired' if is_retired else 'Active', 'category': 'personal'},
        {'key': 'shirt_numbers', 'label': 'Shirt Numbers', 'value': shirt_numbers, 'category': 'career'},
        {'key': 'total_appearances', 'label': 'Total Appearances', 'value': totals['total_appearances'], 'category': 'totals'},
        {'key': 'total_goals', 'label': 'Total Goals', 'value': totals['total_goals'] or 0, 'category': 'totals'},
        {'key': 'total_assists', 'label': 'Total Assists', 'value': totals['total_assists'] or 0, 'category': 'totals'},
        {'key': 'total_yellow_cards', 'label': 'Total Yellow Cards', 'value': totals['total_yellow_cards'] or 0, 'category': 'totals'},
        {'key': 'total_red_cards', 'label': 'Total Red Cards', 'value': totals['total_red_cards'] or 0, 'category': 'totals'},
        {'key': 'market_value', 'label': 'Market Value (€)', 'value': player.market_value_in_eur, 'category': 'value'},
        {'key': 'highest_market_value', 'label': 'Peak Market Value (€)', 'value': player.highest_market_value_in_eur, 'category': 'value'},
        {'key': 'clubs_stats', 'label': 'Stats by Team', 'value': clubs_played, 'category': 'career'},
    ]

    return player, clues


class PlayerFinderStartView(APIView):
    """
    POST /api/playerfinder/start/
    {
        "min_appearances": 50,   // optional, default 50
    }
    Returns hidden player with all clues unrevealed.
    """
    def post(self, request):
        min_appearances = int(request.data.get('min_appearances', 50))
        league_ids = request.data.get('league_ids', [])
        team_name = request.data.get('team_name')
        seasons = request.data.get('seasons', [])
        position = request.data.get('position')
        nationality = request.data.get('nationality')
        status_filter = request.data.get('status') # 'active' or 'retired'

        # Optimize: Filter players first if personal filters are present
        p_qs = Player.objects.all()
        if position:
            p_qs = p_qs.filter(position__icontains=position)
        if nationality:
            p_qs = p_qs.filter(country_of_citizenship__icontains=nationality)
        if status_filter:
            from datetime import date
            current_year = 2024 # Dataset boundary
            if status_filter == 'active':
                p_qs = p_qs.filter(Q(last_season__gte=current_year - 1) | Q(last_season__isnull=True))
            elif status_filter == 'retired':
                p_qs = p_qs.filter(last_season__lt=current_year - 1)

        available_player_ids = p_qs.values_list('player_id', flat=True)

        qs = Appearance.objects.filter(player_id__in=available_player_ids)
        if league_ids:
            qs = qs.filter(competition_id__in=league_ids)
        if team_name:
            qs = qs.filter(player_club__name__icontains=team_name)
        if seasons:
            qs = qs.filter(date__year__in=seasons)
            
        qualified_ids = list(
            qs.values('player_id')
            .annotate(cnt=Count('player_id'))
            .filter(cnt__gte=min_appearances)
            .values_list('player_id', flat=True)[:1000] # Limit pool size for speed
        )

        count = len(qualified_ids)
        if count == 0:
            return Response({'error': 'No suitable players found'}, status=404)

        player_id = random.choice(qualified_ids)
        player, clues = build_player_clues(player_id)

        if not player or not clues:
            return Response({'error': 'Player not found'}, status=404)

        surname = player.name.split()[-1] if player.name else player.last_name

        return Response({
            'player_id': player_id,
            'surname_length': len(surname),
            'clues': clues,
            'revealed_clue_keys': [],
            'score': 0,
            'image_url': player.image_url,
        })


class PlayerFinderHintView(APIView):
    """
    POST /api/playerfinder/hint/
    {
        "player_id": 1234,
        "revealed_clue_keys": ["nationality", "position"],
    }
    Returns one more random unrevealed clue.
    """
    def post(self, request):
        player_id = request.data.get('player_id')
        revealed_keys = request.data.get('revealed_clue_keys', [])
        score = request.data.get('score', 0)

        player, clues = build_player_clues(player_id)
        if not player:
            return Response({'error': 'Player not found'}, status=404)

        unrevealed = [c for c in clues if c['key'] not in revealed_keys]
        if not unrevealed:
            return Response({'hint': None, 'message': 'All clues revealed', 'revealed_clue_keys': revealed_keys})

        hint = random.choice(unrevealed)
        new_score = max(0, score - 3)  # Progressive penalty for hints

        return Response({
            'hint': hint,
            'revealed_clue_keys': revealed_keys + [hint['key']],
            'score': new_score,
        })


class PlayerFinderAnswerView(APIView):
    """
    POST /api/playerfinder/answer/
    {
        "player_id": 1234,
        "guess": "Salah",
        "score": 10,
    }
    """
    def post(self, request):
        player_id = request.data.get('player_id')
        guess = (request.data.get('guess') or '').strip().lower()
        score = request.data.get('score', 0)

        try:
            player = Player.objects.get(player_id=player_id)
        except Player.DoesNotExist:
            return Response({'error': 'Player not found'}, status=404)

        surname = player.name.split()[-1].lower() if player.name else (player.last_name or '').lower()
        is_correct = guess == surname

        if is_correct:
            new_score = score + 25
            return Response({
                'correct': True,
                'player_name': player.name,
                'score': new_score,
            })
        else:
            new_score = max(0, score - 5)
            return Response({
                'correct': False,
                'score': new_score,
                'message': 'Wrong guess, try again or reveal a clue',
            })
