import os
import re

path = r"c:\Users\kapov\Desktop\Projeler\Futbol Oyun projeleri\FootInComp\FootInComp\Backend\highlow\views.py"

with open(path, "r", encoding="utf-8") as f:
    text = f.read()

# Remove local Sum imports
text = text.replace("            from django.db.models import Sum\n", "")
text = text.replace("        from django.db.models import Sum\n", "")
text = text.replace("                    from django.db.models import Sum\n", "")

# Replace top players functions
top_funcs = """def get_above_avg_players_current_value(league_ids):
    avg = Player.objects.filter(current_club_domestic_competition_id__in=league_ids, market_value_in_eur__gt=0).aggregate(a=Avg('market_value_in_eur'))['a'] or 0
    return list(Player.objects.filter(current_club_domestic_competition_id__in=league_ids, market_value_in_eur__gt=avg).order_by('?')[:50])

def get_above_avg_players_peak_value(league_ids):
    avg = Player.objects.filter(valuations__player_club_domestic_competition_id__in=league_ids, highest_market_value_in_eur__gt=0).aggregate(a=Avg('highest_market_value_in_eur'))['a'] or 0
    return list(Player.objects.filter(valuations__player_club_domestic_competition_id__in=league_ids, highest_market_value_in_eur__gt=avg).distinct().order_by('?')[:50])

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

def get_above_avg_players_stat(league_ids, stat_field, competition_ids=None, year=None):
    qs = Appearance.objects.filter(competition_id__in=league_ids)
    if year: qs = qs.filter(date__year=year)
    p_stats = qs.values('player_id', 'player_name').annotate(total_stat=Sum(stat_field)).filter(total_stat__isnull=False, total_stat__gt=0)
    l_stats = list(p_stats)
    if not l_stats: return []
    avg = sum(x['total_stat'] for x in l_stats) / len(l_stats)
    above_avg = [x for x in l_stats if x['total_stat'] > avg]
    import random
    random.shuffle(above_avg)
    seen = {}
    for x in above_avg:
        if x['player_id'] not in seen: seen[x['player_id']] = x
    return list(seen.values())[:50]"""

# Substitute the old ones
pattern_funcs = re.compile(r"def get_top_players_current_value.*?(?=def get_random_opponent)", re.DOTALL)
text = pattern_funcs.sub(top_funcs + "\n\n\n", text)

# Update get_random_opponent
old_opponent = """def get_random_opponent(exclude_player_id, league_ids, anchor_value, coefficient, value_getter):
    \"\"\"
    Picks a random player whose value differs from anchor_value
    by at least (anchor_value * diff_ratio).
    diff_ratio = 0.1 / coefficient  (smaller diff_ratio = harder, closer values)
    \"\"\"
    diff_ratio = 0.05 * coefficient  # Larger coefficient = easy = bigger diff
    min_diff = anchor_value * diff_ratio
    max_val = anchor_value + anchor_value * (diff_ratio * 5)
    min_val = max(0, anchor_value - anchor_value * (diff_ratio * 5))

    players = Player.objects.filter(
        current_club_domestic_competition_id__in=league_ids,
        market_value_in_eur__isnull=False,
        market_value_in_eur__gte=min_val,
        market_value_in_eur__lte=max_val,
    ).exclude(player_id=exclude_player_id)

    if not players.exists():
        players = Player.objects.filter(
            current_club_domestic_competition_id__in=league_ids,
            market_value_in_eur__isnull=False,
        ).exclude(player_id=exclude_player_id)

    count = players.count()
    if count == 0:
        return None
    return players[random.randint(0, min(count - 1, 49))]"""

new_opponent = """def get_random_opponent(exclude_player_ids, league_ids, anchor_value, coefficient, value_getter):
    diff_ratio = 0.05 * coefficient
    min_val = max(0, anchor_value - anchor_value * (diff_ratio * 5))
    max_val = anchor_value + anchor_value * (diff_ratio * 5)

    players = Player.objects.filter(
        current_club_domestic_competition_id__in=league_ids,
        market_value_in_eur__isnull=False,
        market_value_in_eur__gte=min_val,
        market_value_in_eur__lte=max_val,
    ).exclude(player_id__in=exclude_player_ids)

    if not players.exists():
        players = Player.objects.filter(
            current_club_domestic_competition_id__in=league_ids,
            market_value_in_eur__isnull=False,
        ).exclude(player_id__in=exclude_player_ids)

    count = players.count()
    if count == 0: return None
    import random
    return players[random.randint(0, min(count - 1, 49))]"""

text = text.replace(old_opponent, new_opponent)

# Update start references:
text = text.replace("get_top_players_current_value(league_ids, top_n)", "get_above_avg_players_current_value(league_ids)")
text = text.replace("get_top_players_historical_value(league_ids, year, top_n)", "get_above_avg_players_historical_value(league_ids, year)")
text = text.replace("get_top_players_peak_value(league_ids, top_n)", "get_above_avg_players_peak_value(league_ids)")
text = text.replace("get_top_players_stat(league_ids, stat_field, year=year, top_n=top_n)", "get_above_avg_players_stat(league_ids, stat_field, year=year)")
text = text.replace("get_top_players_stat(league_ids, stat_field, top_n=top_n)", "get_above_avg_players_stat(league_ids, stat_field)")

# Add seen_players to Start View
text = text.replace("stat_field = request.data.get('stat_field', 'goals')", "stat_field = request.data.get('stat_field', 'goals')\n        seen_players = request.data.get('seen_players', [])")
text = text.replace("def _start_current_value(self, league_ids, coefficient, top_n, anchor_player_id=None):", "def _start_current_value(self, league_ids, coefficient, top_n, anchor_player_id=None, seen_players=[]):")
text = text.replace("def _start_historical_value(self, league_ids, coefficient, top_n, year, anchor_player_id=None):", "def _start_historical_value(self, league_ids, coefficient, top_n, year, anchor_player_id=None, seen_players=[]):")
text = text.replace("def _start_peak_value(self, league_ids, coefficient, top_n, anchor_player_id=None):", "def _start_peak_value(self, league_ids, coefficient, top_n, anchor_player_id=None, seen_players=[]):")
text = text.replace("def _start_historical_stat(self, league_ids, coefficient, top_n, year, stat_field, anchor_player_id=None):", "def _start_historical_stat(self, league_ids, coefficient, top_n, year, stat_field, anchor_player_id=None, seen_players=[]):")
text = text.replace("def _start_alltime_stat(self, league_ids, coefficient, top_n, stat_field, anchor_player_id=None):", "def _start_alltime_stat(self, league_ids, coefficient, top_n, stat_field, anchor_player_id=None, seen_players=[]):")

# Call with seen_players
text = text.replace("return self._start_current_value(league_ids, coefficient, top_n)", "return self._start_current_value(league_ids, coefficient, top_n, seen_players=seen_players)")
text = text.replace("return self._start_historical_value(league_ids, coefficient, top_n, year)", "return self._start_historical_value(league_ids, coefficient, top_n, year, seen_players=seen_players)")
text = text.replace("return self._start_peak_value(league_ids, coefficient, top_n)", "return self._start_peak_value(league_ids, coefficient, top_n, seen_players=seen_players)")
text = text.replace("return self._start_historical_stat(league_ids, coefficient, top_n, year, stat_field)", "return self._start_historical_stat(league_ids, coefficient, top_n, year, stat_field, seen_players=seen_players)")
text = text.replace("return self._start_alltime_stat(league_ids, coefficient, top_n, stat_field)", "return self._start_alltime_stat(league_ids, coefficient, top_n, stat_field, seen_players=seen_players)")

# Exclude seen_players in get_random_opponent calls
text = text.replace("opponent = get_random_opponent(\n            anchor.player_id, league_ids, anchor.market_value_in_eur, coefficient, None\n        )", "opponent = get_random_opponent(seen_players + [anchor.player_id], league_ids, anchor.market_value_in_eur, coefficient, None)")
text = text.replace("opponent = get_random_opponent(next_anchor_player_id, league_ids, next_val, coefficient, None)", "seen_players = request.data.get('seen_players', [])\n                opponent = get_random_opponent(seen_players + [next_anchor_player_id], league_ids, next_val, coefficient, None)")
text = text.replace(".exclude(player_id=anchor.player_id)", ".exclude(player_id__in=seen_players + [anchor.player_id if hasattr(anchor, 'player_id') else getattr(anchor, 'id', anchor)])")
text = text.replace(".exclude(player_id=anchor_id)", ".exclude(player_id__in=seen_players + [anchor_id])")


with open(path, "w", encoding="utf-8") as f:
    f.write(text)

print("Updated views.py successfully")
