"""
High-Low game views.
Supports 5 sub-types:
  1 - Current market value
  2 - Historical market value (random or specified year)
  3 - All-time peak market value
  4 - Historical stats (goals/assists/cards/matches) for random/specified year
  5 - All-time stats
"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db.models import Q, Max, Sum, Avg
from core.models import Player, PlayerValuation, Appearance, Competition

# Difficulty settings: difficulty -> (coefficient, min_value_diff_ratio)
DIFFICULTY_SETTINGS = {
    'easy': {'coefficient': 3.0, 'top_n': 20},
    'medium': {'coefficient': 2.0, 'top_n': 20},
    'hard': {'coefficient': 1.0, 'top_n': 20},
}

STAT_FIELDS = ['goals', 'assists', 'yellow_cards', 'red_cards', 'minutes_played']
STAT_LABELS = {
    'goals': 'Goals',
    'assists': 'Assists',
    'yellow_cards': 'Yellow Cards',
    'red_cards': 'Red Cards',
    'minutes_played': 'Minutes Played',
}


def get_diff_ratio(coefficient):
    """Return the min value difference ratio based on coefficient."""
    # Higher coefficient = more lenient (easier) = bigger min diff
    return 0.15 / coefficient  # e.g. easy: 0.05, hard: 0.15


def get_players_in_leagues(league_ids):
    """Get player IDs that play in the selected leagues currently with an active club."""
    return Player.objects.filter(
        current_club__isnull=False,
        current_club_domestic_competition_id__in=league_ids
    ).values_list('player_id', flat=True)


def get_above_avg_players_current_value(league_ids):
    # Strictly filter by active club and current_club_domestic_competition_id
    qs = Player.objects.filter(
        current_club__isnull=False,
        current_club_domestic_competition_id__in=league_ids, 
        market_value_in_eur__gt=0
    )
    avg = qs.aggregate(a=Avg('market_value_in_eur'))['a'] or 0
    return list(qs.filter(market_value_in_eur__gt=avg).order_by('?')[:50])

def get_above_avg_players_peak_value(league_ids):
    # Only count valuations that occurred while the player was in one of the selected leagues
    qs = PlayerValuation.objects.filter(player_club_domestic_competition_id__in=league_ids, market_value_in_eur__gt=0)
    avg = qs.aggregate(a=Avg('market_value_in_eur'))['a'] or 0
    player_ids = qs.values_list('player_id', flat=True).distinct()
    return list(Player.objects.filter(player_id__in=player_ids, highest_market_value_in_eur__gt=avg).order_by('?')[:50])

def get_above_avg_players_historical_value(league_ids, year):
    from core.models import PlayerValuation
    qs = PlayerValuation.objects.filter(player_club_domestic_competition_id__in=league_ids, date__range=(f'{year}-01-01', f'{year}-12-31'), market_value_in_eur__gt=0)
    avg = qs.aggregate(a=Avg('market_value_in_eur'))['a'] or 0
    player_vals = qs.filter(market_value_in_eur__gt=avg).select_related('player').order_by('?')[:100]
    seen = {}
    for val in player_vals:
        if val.player_id not in seen or val.market_value_in_eur > seen[val.player_id]['value']:
            seen[val.player_id] = {'player': val.player, 'value': val.market_value_in_eur}
    return list(seen.values())[:50]

def get_above_avg_players_stat(league_ids, stat_field, year=None):
    # Select only appearances in the specific leagues
    qs = Appearance.objects.filter(competition_id__in=league_ids)
    if year:
        qs = qs.filter(date__year=year)
    p_stats = qs.values('player_id', 'player_name').annotate(total_stat=Sum(stat_field)).filter(total_stat__isnull=False, total_stat__gt=0)
    l_stats = list(p_stats)
    if not l_stats: return []
    avg = sum(x['total_stat'] for x in l_stats) / len(l_stats)
    above_avg = [x for x in l_stats if x['total_stat'] > avg]
    random.shuffle(above_avg)
    seen = {}
    for x in above_avg:
        if x['player_id'] not in seen:
            seen[x['player_id']] = x
    return list(seen.values())[:50]


def get_random_opponent(exclude_player_ids, league_ids, anchor_value, coefficient, value_getter):
    diff_ratio = 0.05 * coefficient
    min_val = max(0, anchor_value - anchor_value * (diff_ratio * 5))
    max_val = anchor_value + anchor_value * (diff_ratio * 5)

    players = Player.objects.filter(
        current_club__isnull=False,
        current_club_domestic_competition_id__in=league_ids,
        market_value_in_eur__isnull=False,
        market_value_in_eur__gte=min_val,
        market_value_in_eur__lte=max_val,
    ).exclude(player_id__in=exclude_player_ids)

    if not players.exists():
        players = Player.objects.filter(
            current_club__isnull=False,
            current_club_domestic_competition_id__in=league_ids,
            market_value_in_eur__isnull=False,
        ).exclude(player_id__in=exclude_player_ids)

    count = players.count()
    if count == 0: return None
    import random
    return players[random.randint(0, min(count - 1, 49))]


def player_to_dict(player, reveal_value=True, value=None):
    """Serialize a player for the highlow response."""
    val = value if value is not None else player.market_value_in_eur
    return {
        'player_id': player.player_id,
        'name': player.name,
        'image_url': player.image_url,
        'current_club_name': player.current_club_name,
        'position': player.position,
        'market_value_in_eur': val if reveal_value else None,
    }


class HighLowStartView(APIView):
    """
    POST /api/highlow/start/
    Body:
    {
        "mode": 1|2|3|4|5,
        "league_ids": ["L1", "GB1", ...],
        "difficulty": "easy"|"medium"|"hard",
        "year": 2019,  // optional, for modes 2 and 4
        "stat_field": "goals",  // optional, for modes 4 and 5
    }
    Returns the initial pair of players.
    """
    def post(self, request):
        mode = request.data.get('mode', 1)
        league_ids = request.data.get('league_ids', [])
        difficulty = request.data.get('difficulty', 'medium')
        year = request.data.get('year')
        stat_field = request.data.get('stat_field', 'goals')
        seen_players = request.data.get('seen_players', [])

        if not league_ids:
            return Response({'error': 'league_ids required'}, status=400)

        difficulty_cfg = DIFFICULTY_SETTINGS.get(difficulty, DIFFICULTY_SETTINGS['medium'])
        coefficient = difficulty_cfg['coefficient']
        top_n = difficulty_cfg['top_n']

        try:
            if mode == 1:
                return self._start_current_value(league_ids, coefficient, top_n, seen_players=seen_players)
            elif mode == 2:
                return self._start_historical_value(league_ids, coefficient, top_n, year, seen_players=seen_players)
            elif mode == 3:
                return self._start_peak_value(league_ids, coefficient, top_n, seen_players=seen_players)
            elif mode == 4:
                return self._start_historical_stat(league_ids, coefficient, top_n, year, stat_field, seen_players=seen_players)
            elif mode == 5:
                return self._start_alltime_stat(league_ids, coefficient, top_n, stat_field, seen_players=seen_players)
            else:
                return Response({'error': 'Invalid mode'}, status=400)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

    def _start_current_value(self, league_ids, coefficient, top_n, anchor_player_id=None, seen_players=[]):
        anchor = None
        if anchor_player_id:
            anchor = Player.objects.filter(player_id=anchor_player_id).first()
        if not anchor:
            top_players = get_above_avg_players_current_value(league_ids)
            if not top_players:
                return Response({'error': 'No players found for selected leagues'}, status=404)
            anchor = random.choice(top_players)
            
        opponent = get_random_opponent(seen_players + [anchor.player_id], league_ids, anchor.market_value_in_eur, coefficient, None)
        if not opponent:
            return Response({'error': 'Not enough players'}, status=404)

        left, right = anchor, opponent

        return Response({
            'mode': 1,
            'left_player': player_to_dict(left, reveal_value=True),
            'right_player': player_to_dict(right, reveal_value=False),
            'score': 0,
            'coefficient': coefficient,
            'stat_label': 'Market Value (€)',
        })

    def _start_historical_value(self, league_ids, coefficient, top_n, year, anchor_player_id=None, seen_players=[]):
        if not year:
            # Get available years from valuations
            from core.models import PlayerValuation
            years = PlayerValuation.objects.filter(
                player_club_domestic_competition_id__in=league_ids
            ).values_list('date__year', flat=True).distinct()
            year_list = sorted(set(int(y) for y in years if y))
            if not year_list:
                return Response({'error': 'No valuation data'}, status=404)
            year = random.choice(year_list)

        anchor = None
        if anchor_player_id:
            anchor = Player.objects.filter(player_id=anchor_player_id).first()
            if anchor:
                from core.models import PlayerValuation
                val = PlayerValuation.objects.filter(
                    player_id=anchor_player_id, date__range=(f'{year}-01-01', f'{year}-12-31')
                ).order_by('-market_value_in_eur').first()
                anchor_val = val.market_value_in_eur if val else 0
        if not anchor:
            top = get_above_avg_players_historical_value(league_ids, year)
            if not top:
                return Response({'error': f'No valuation data for year {year}'}, status=404)
            anchor_data = random.choice(top)
            anchor = anchor_data['player']
            anchor_val = anchor_data['value']

        # Get opponent near the anchor value
        from core.models import PlayerValuation
        diff_ratio = 0.05 * coefficient
        year_start = f'{year}-01-01'
        year_end = f'{year}-12-31'
        opp_qs = PlayerValuation.objects.filter(
            player_club_domestic_competition_id__in=league_ids,
            date__range=(year_start, year_end),
            market_value_in_eur__gt=0,
        ).exclude(player_id__in=seen_players + [anchor.player_id if hasattr(anchor, 'player_id') else getattr(anchor, 'id', anchor)]).select_related('player')

        opp_list = list(opp_qs[:200])
        random.shuffle(opp_list)
        opponent_val = opp_list[0] if opp_list else None
        if not opponent_val:
            return Response({'error': 'Not enough players for year'}, status=404)

        left_player, left_val = anchor, anchor_val
        right_player, right_val = opponent_val.player, opponent_val.market_value_in_eur

        return Response({
            'mode': 2,
            'year': year,
            'left_player': {**player_to_dict(left_player, reveal_value=True), 'market_value_in_eur': left_val},
            'right_player': {**player_to_dict(right_player, reveal_value=False), 'market_value_in_eur': None},
            'score': 0,
            'coefficient': coefficient,
            'stat_label': f'Market Value (€) in {year}',
        })

    def _start_peak_value(self, league_ids, coefficient, top_n, anchor_player_id=None, seen_players=[]):
        anchor = None
        if anchor_player_id:
            anchor = Player.objects.filter(player_id=anchor_player_id).first()
        if not anchor:
            top_players = get_above_avg_players_peak_value(league_ids)
            if not top_players:
                return Response({'error': 'No players found'}, status=404)
            anchor = random.choice(top_players)
            
        anchor_val = anchor.highest_market_value_in_eur

        opponents = Player.objects.filter(
            valuations__player_club_domestic_competition_id__in=league_ids,
            highest_market_value_in_eur__isnull=False,
            highest_market_value_in_eur__gt=0,
        ).exclude(player_id__in=seen_players + [anchor.player_id if hasattr(anchor, 'player_id') else getattr(anchor, 'id', anchor)]).distinct()
        count = opponents.count()
        if count == 0:
            return Response({'error': 'Not enough players'}, status=404)
        opponent = opponents[random.randint(0, min(count - 1, 299))]

        left, right = anchor, opponent

        return Response({
            'mode': 3,
            'left_player': {**player_to_dict(left, reveal_value=True), 'market_value_in_eur': left.highest_market_value_in_eur},
            'right_player': {**player_to_dict(right, reveal_value=False), 'market_value_in_eur': None},
            'score': 0,
            'coefficient': coefficient,
            'stat_label': 'All-Time Peak Value (€)',
        })

    def _start_historical_stat(self, league_ids, coefficient, top_n, year, stat_field, anchor_player_id=None, seen_players=[]):
        if stat_field not in STAT_FIELDS:
            stat_field = 'goals'
        if not year:
            years = Appearance.objects.filter(
                competition_id__in=league_ids
            ).values_list('date__year', flat=True).distinct()
            year_list = sorted(set(int(y) for y in years if y))
            if not year_list:
                return Response({'error': 'No appearance data'}, status=404)
            year = random.choice(year_list)

        anchor_id, anchor_name, anchor_val = None, None, None
        if anchor_player_id:
            anchor_agg = Appearance.objects.filter(
                player_id=anchor_player_id, competition_id__in=league_ids, date__year=year
            ).values('player_id', 'player_name').annotate(total_stat=Sum(stat_field)).first()
            if anchor_agg and anchor_agg['total_stat']:
                anchor_id, anchor_name, anchor_val = anchor_agg['player_id'], anchor_agg['player_name'], anchor_agg['total_stat']

        if not anchor_id:
            top = get_above_avg_players_stat(league_ids, stat_field, year=year)
            if not top:
                return Response({'error': f'No stat data for year {year}'}, status=404)
            anchor_data = random.choice(top)
            anchor_id, anchor_name, anchor_val = anchor_data['player_id'], anchor_data['player_name'], anchor_data['total_stat']

        opp_data = (
            Appearance.objects.filter(
                competition_id__in=league_ids, date__year=year
            ).exclude(player_id__in=seen_players + [anchor_id])
            .values('player_id', 'player_name')
            .annotate(total_stat=Sum(stat_field))
            .filter(total_stat__isnull=False, total_stat__gt=0)
            .order_by('?')[:1]
        )
        if not opp_data:
            return Response({'error': 'Not enough players for stat'}, status=404)
        opp = opp_data[0]

        left_id, left_name, left_val = anchor_id, anchor_name, anchor_val
        right_id, right_name, right_val = opp['player_id'], opp['player_name'], opp['total_stat']

        anchor_player = Player.objects.filter(player_id=left_id).first()
        opp_player = Player.objects.filter(player_id=right_id).first()

        return Response({
            'mode': 4,
            'year': year,
            'stat_field': stat_field,
            'stat_label': STAT_LABELS.get(stat_field, stat_field),
            'left_player': {
                'player_id': left_id,
                'name': left_name,
                'image_url': anchor_player.image_url if anchor_player else '',
                'position': anchor_player.position if anchor_player else '',
                'stat_value': left_val,
            },
            'right_player': {
                'player_id': right_id,
                'name': right_name,
                'image_url': opp_player.image_url if opp_player else '',
                'position': opp_player.position if opp_player else '',
                'stat_value': None,
            },
            'score': 0,
            'coefficient': coefficient,
        })

    def _start_alltime_stat(self, league_ids, coefficient, top_n, stat_field, anchor_player_id=None, seen_players=[]):
        if stat_field not in STAT_FIELDS:
            stat_field = 'goals'

        anchor_id, anchor_name, anchor_val = None, None, None
        if anchor_player_id:
            anchor_agg = Appearance.objects.filter(
                player_id=anchor_player_id, competition_id__in=league_ids
            ).values('player_id', 'player_name').annotate(total_stat=Sum(stat_field)).first()
            if anchor_agg and anchor_agg['total_stat']:
                anchor_id, anchor_name, anchor_val = anchor_agg['player_id'], anchor_agg['player_name'], anchor_agg['total_stat']

        if not anchor_id:
            top = get_above_avg_players_stat(league_ids, stat_field)
            if not top:
                return Response({'error': 'No stat data'}, status=404)
            anchor_data = random.choice(top)
            anchor_id, anchor_name, anchor_val = anchor_data['player_id'], anchor_data['player_name'], anchor_data['total_stat']
        opp_data = (
            Appearance.objects.filter(competition_id__in=league_ids)
            .exclude(player_id__in=seen_players + [anchor_id])
            .values('player_id', 'player_name')
            .annotate(total_stat=Sum(stat_field))
            .filter(total_stat__isnull=False, total_stat__gt=0)
            .order_by('?')[:1]
        )
        if not opp_data:
            return Response({'error': 'Not enough players for stat'}, status=404)

        opp = opp_data[0]
        left_id, left_name, left_val = anchor_id, anchor_name, anchor_val
        right_id, right_name, right_val = opp['player_id'], opp['player_name'], opp['total_stat']

        left_player = Player.objects.filter(player_id=left_id).first()
        right_player = Player.objects.filter(player_id=right_id).first()

        return Response({
            'mode': 5,
            'stat_field': stat_field,
            'stat_label': STAT_LABELS.get(stat_field, stat_field),
            'left_player': {
                'player_id': left_id,
                'name': left_name,
                'image_url': left_player.image_url if left_player else '',
                'stat_value': left_val,
            },
            'right_player': {
                'player_id': right_id,
                'name': right_name,
                'image_url': right_player.image_url if right_player else '',
                'stat_value': None,
            },
            'score': 0,
            'coefficient': coefficient,
        })


class HighLowAnswerView(APIView):
    """
    POST /api/highlow/answer/
    Body:
    {
        "mode": 1|2|3|4|5,
        "league_ids": ["L1", ...],
        "difficulty": "easy"|"medium"|"hard",
        "chosen_player_id": 1234,
        "anchor_player_id": 5678,
        "anchor_value": 50000000,
        "opponent_value": 30000000,
        "score": 3,
        "year": 2019,        // optional for mode 2,4
        "stat_field": "goals",  // optional for mode 4,5
    }
    Returns:
    - If correct: next player pair, updated score
    - If wrong: game_over: true, final_score, both values revealed
    """
    def post(self, request):
        mode = request.data.get('mode', 1)
        league_ids = request.data.get('league_ids', [])
        difficulty = request.data.get('difficulty', 'medium')
        chosen_player_id = request.data.get('chosen_player_id')
        anchor_player_id = request.data.get('anchor_player_id')
        anchor_value = request.data.get('anchor_value')
        opponent_player_id = request.data.get('opponent_player_id')
        opponent_value = request.data.get('opponent_value')  # Could be None since it's hidden
        score = request.data.get('score', 0)
        year = request.data.get('year')
        stat_field = request.data.get('stat_field', 'goals')
        seen_players = request.data.get('seen_players', [])

        if not all([chosen_player_id, anchor_player_id, opponent_player_id]):
            return Response({'error': 'Missing player IDs'}, status=400)

        # DEBUG PRINTS
        print("====== HIGHLOW ANSWER ======")
        print(f"mode: {mode}, chosen: {chosen_player_id}, anchor: {anchor_player_id}, opp: {opponent_player_id}")
        print(f"anchor_value from front: {anchor_value}, type: {type(anchor_value)}")
        print(f"opponent_value from front: {opponent_value}, type: {type(opponent_value)}")

        difficulty_cfg = DIFFICULTY_SETTINGS.get(difficulty, DIFFICULTY_SETTINGS['medium'])
        coefficient = difficulty_cfg['coefficient']
        top_n = difficulty_cfg['top_n']

        # Get opponent value from DB since frontend doesn't have it
        if opponent_value is None:
            try:
                if mode == 1:
                    opp_player = Player.objects.get(player_id=opponent_player_id)
                    opponent_value = opp_player.market_value_in_eur
                elif mode == 2:
                    from core.models import PlayerValuation
                    year_start = f'{year}-01-01'
                    year_end = f'{year}-12-31'
                    val = PlayerValuation.objects.filter(
                        player_id=opponent_player_id,
                        date__range=(year_start, year_end)
                    ).order_by('-market_value_in_eur').first()
                    opponent_value = val.market_value_in_eur if val else 0
                elif mode == 3:
                    opp_player = Player.objects.get(player_id=opponent_player_id)
                    opponent_value = opp_player.highest_market_value_in_eur
                elif mode in (4, 5):
                    from core.models import Appearance
                    qs = Appearance.objects.filter(player_id=opponent_player_id, competition_id__in=league_ids)
                    if mode == 4 and year:
                        qs = qs.filter(date__year=year)
                    stat_agg = qs.aggregate(t=Sum(stat_field))
                    opponent_value = stat_agg['t'] or 0
            except Exception as e:
                import traceback
                traceback.print_exc()
                return Response({'error': f'Failed to fetch opponent value: {e}'}, status=500)

        print(f"Computed opponent_value: {opponent_value}, anchor_value: {anchor_value}")

        if anchor_value is None or opponent_value is None:
            return Response({'error': 'Missing values for answer check'}, status=400)

        if anchor_value >= opponent_value:
            correct_player_id = int(anchor_player_id)
        else:
            correct_player_id = int(opponent_player_id)

        is_correct = int(chosen_player_id) == correct_player_id

        if not is_correct:
            # Game over
            return Response({
                'correct': False,
                'game_over': True,
                'final_score': score,
                'anchor_value_revealed': anchor_value,
                'opponent_value_revealed': opponent_value,
                'correct_player_id': correct_player_id,
            })

        # Correct! Score update and next pair
        new_score = score + 1
        # The anchor for next round = the chosen (correct) player
        # Get next opponent using start logic
        try:
            next_anchor_player_id = int(chosen_player_id)
            # The chosen player is correct, so they become the revealed anchor on the left
            next_anchor_player = Player.objects.filter(player_id=next_anchor_player_id).first()
            if not next_anchor_player:
                 return Response({'error': 'Correct player not found in DB'}, status=404)

            # Determine value for anchor based on mode
            next_val = None
            if mode == 1:
                next_val = next_anchor_player.market_value_in_eur
            elif mode == 2:
                from core.models import PlayerValuation
                val = PlayerValuation.objects.filter(player_id=next_anchor_player_id, date__year=year).order_by('-market_value_in_eur').first()
                next_val = val.market_value_in_eur if val else 0
            elif mode == 3:
                next_val = next_anchor_player.highest_market_value_in_eur
            elif mode in (4, 5):
                from core.models import Appearance
                qs = Appearance.objects.filter(player_id=next_anchor_player_id, competition_id__in=league_ids)
                if mode == 4 and year:
                    qs = qs.filter(date__year=year)
                next_val = qs.aggregate(t=Sum(stat_field))['t'] or 0

            # Get new opponent
            opponent = None
            if mode == 1:
                opponent = get_random_opponent(seen_players + [next_anchor_player_id], league_ids, next_val, coefficient, None)
            else:
                # Use a slightly more generic way for other modes to get a random opponent
                opp_qs = Player.objects.filter(current_club__isnull=False, current_club_domestic_competition_id__in=league_ids).exclude(player_id__in=seen_players + [next_anchor_player_id])
                if mode == 2:
                    from core.models import PlayerValuation
                    opp_qs = Player.objects.filter(current_club__isnull=False, valuations__player_club_domestic_competition_id__in=league_ids, valuations__date__year=year).distinct().exclude(player_id__in=seen_players + [next_anchor_player_id])
                elif mode == 3:
                    opp_qs = opp_qs.filter(highest_market_value_in_eur__gt=0)
                elif mode in (4, 5):
                    opp_qs = Player.objects.filter(current_club__isnull=False, appearances__competition_id__in=league_ids).distinct().exclude(player_id__in=seen_players + [next_anchor_player_id])
                
                count = opp_qs.count()
                if count > 0:
                    opponent = opp_qs[random.randint(0, min(count - 1, 99))]

            if not opponent:
                return Response({'correct': True, 'game_over': True, 'final_score': new_score, 
                                 'message': 'No more opponents found!'})

            # Reveal the anchor (left), hide the opponent (right)
            # Re-fetch or re-serialize for the specific mode
            left_dict = player_to_dict(next_anchor_player, reveal_value=True, value=next_val)
            right_dict = player_to_dict(opponent, reveal_value=False, value=None)

            # Ensure stat_value/market_value fields match mode in response
            if mode in (4, 5):
                left_dict['stat_value'] = next_val
                left_dict['market_value_in_eur'] = None
                right_dict['stat_value'] = None
            else:
                left_dict['market_value_in_eur'] = next_val
                right_dict['market_value_in_eur'] = None

            return Response({
                'correct': True,
                'game_over': False,
                'score': new_score,
                'anchor_value_revealed': anchor_value,
                'opponent_value_revealed': opponent_value,
                'coefficient': max(1.0, coefficient - 0.1),
                'left_player': left_dict,
                'right_player': right_dict,
                'stat_label': request.data.get('stat_label', 'Value'),
            })
        except Exception as e:
            return Response({'error': str(e)}, status=500)
