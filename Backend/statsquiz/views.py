"""
Stats Quiz views - 6 sub-types (2.1 to 2.6)
Modes:
  player_season  - single season player stats leaders
  player_alltime - all-time player stats leaders
  team_season    - single season team stats leaders
  team_alltime   - all-time team stats leaders
  manager_season - single season manager stats leaders
  manager_alltime- all-time manager stats leaders
"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Sum, Count, Q

PLAYER_STAT_FIELDS = {
    'goals': 'Goals',
    'assists': 'Assists',
    'yellow_cards': 'Yellow Cards',
    'red_cards': 'Red Cards',
}

TEAM_STAT_FIELDS = {
    'wins': 'Wins',
    'draws': 'Draws',
    'losses': 'Losses',
    'points': 'Points',
}

VALID_MODES = [
    'player_season', 'player_alltime',
    'team_season', 'team_alltime',
    'manager_season', 'manager_alltime',
]


def generate_question_pool(mode, league_ids, seasons=None):
    """Generate all possible questions for the session."""
    from core.models import Appearance, ClubGame, Game

    pool = []

    if mode in ('player_season', 'player_alltime'):
        stat_fields = list(PLAYER_STAT_FIELDS.keys())
        qs = Appearance.objects.filter(competition_id__in=league_ids)

        if mode == 'player_season':
            if seasons:
                qs = qs.filter(date__year__in=seasons)
            year_comps = (
                qs.values('date__year', 'competition_id')
                .distinct()
                .order_by('date__year', 'competition_id')
            )
            for stat in stat_fields:
                for yc in year_comps[:100]:  # cap
                    pool.append({
                        'type': 'player_season',
                        'stat': stat,
                        'stat_label': PLAYER_STAT_FIELDS[stat],
                        'year': yc['date__year'],
                        'competition_id': yc['competition_id'],
                    })
        else:
            comp_ids = qs.values_list('competition_id', flat=True).distinct()
            for stat in stat_fields:
                for comp_id in comp_ids:
                    pool.append({
                        'type': 'player_alltime',
                        'stat': stat,
                        'stat_label': PLAYER_STAT_FIELDS[stat],
                        'competition_id': comp_id,
                    })

    elif mode in ('team_season', 'team_alltime'):
        stat_fields = list(TEAM_STAT_FIELDS.keys())
        qs = ClubGame.objects.filter(game__competition_id__in=league_ids)

        if mode == 'team_season':
            if seasons:
                qs = qs.filter(game__season__in=seasons)
            year_comps = (
                qs.values('game__season', 'game__competition_id')
                .distinct()
                .order_by('game__season')
            )
            for stat in stat_fields:
                for yc in year_comps[:100]:
                    pool.append({
                        'type': 'team_season',
                        'stat': stat,
                        'stat_label': TEAM_STAT_FIELDS[stat],
                        'season': yc['game__season'],
                        'competition_id': yc['game__competition_id'],
                    })
        else:
            comp_ids = qs.values_list('game__competition_id', flat=True).distinct()
            for stat in stat_fields:
                for comp_id in comp_ids:
                    pool.append({
                        'type': 'team_alltime',
                        'stat': stat,
                        'stat_label': TEAM_STAT_FIELDS[stat],
                        'competition_id': comp_id,
                    })

    elif mode in ('manager_season', 'manager_alltime'):
        # Managers from games table
        qs = ClubGame.objects.filter(game__competition_id__in=league_ids).exclude(
            own_manager_name=''
        )
        stat_fields = list(TEAM_STAT_FIELDS.keys())

        if mode == 'manager_season':
            if seasons:
                qs = qs.filter(game__season__in=seasons)
            year_comps = (
                qs.values('game__season', 'game__competition_id')
                .distinct()
                .order_by('game__season')
            )
            for stat in stat_fields:
                for yc in year_comps[:100]:
                    pool.append({
                        'type': 'manager_season',
                        'stat': stat,
                        'stat_label': TEAM_STAT_FIELDS[stat],
                        'season': yc['game__season'],
                        'competition_id': yc['game__competition_id'],
                    })
        else:
            comp_ids = qs.values_list('game__competition_id', flat=True).distinct()
            for stat in stat_fields:
                for comp_id in comp_ids:
                    pool.append({
                        'type': 'manager_alltime',
                        'stat': stat,
                        'stat_label': TEAM_STAT_FIELDS[stat],
                        'competition_id': comp_id,
                    })

    random.shuffle(pool)
    return pool


def get_top3_player(stat, competition_id, year=None):
    from core.models import Appearance
    qs = Appearance.objects.filter(competition_id=competition_id)
    if year:
        qs = qs.filter(date__year=year)
    results = (
        qs.values('player_name').annotate(total=Sum(stat))
        .filter(total__isnull=False, total__gt=0)
        .order_by('-total')[:3]
    )
    return list(results)


def get_top3_team(stat, competition_id, season=None):
    from core.models import ClubGame
    qs = ClubGame.objects.filter(game__competition_id=competition_id)
    if season:
        qs = qs.filter(game__season=season)

    if stat == 'wins':
        results = (
            qs.values('club__name').annotate(total=Sum('is_win'))
            .filter(total__isnull=False)
            .order_by('-total')[:3]
        )
    elif stat == 'draws':
        from django.db.models import F, ExpressionWrapper, IntegerField, Case, When, Value
        results = (
            qs.annotate(
                is_draw=Case(
                    When(own_goals=F('opponent_goals'), then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField()
                )
            ).values('club__name')
            .annotate(total=Sum('is_draw'))
            .order_by('-total')[:3]
        )
    elif stat == 'losses':
        from django.db.models import F, ExpressionWrapper, IntegerField, Case, When, Value
        results = (
            qs.annotate(
                is_loss=Case(
                    When(is_win=False, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField()
                )
            ).values('club__name')
            .annotate(total=Sum('is_loss'))
            .order_by('-total')[:3]
        )
    elif stat == 'points':
        from django.db.models import F, ExpressionWrapper, IntegerField, Case, When, Value
        results = (
            qs.annotate(
                pts=Case(
                    When(is_win=True, then=Value(3)),
                    When(own_goals=F('opponent_goals'), then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField()
                )
            ).values('club__name')
            .annotate(total=Sum('pts'))
            .order_by('-total')[:3]
        )
    else:
        return []

    return [{'player_name': r.get('club__name', ''), 'total': r.get('total', 0)} for r in results]


def get_top3_manager(stat, competition_id, season=None):
    from core.models import ClubGame
    from django.db.models import F, ExpressionWrapper, IntegerField, Case, When, Value, Sum

    qs = ClubGame.objects.filter(
        game__competition_id=competition_id
    ).exclude(own_manager_name='')

    if season:
        qs = qs.filter(game__season=season)

    if stat == 'wins':
        results = (
            qs.values('own_manager_name').annotate(total=Sum('is_win'))
            .filter(total__isnull=False)
            .order_by('-total')[:3]
        )
    elif stat == 'points':
        results = (
            qs.annotate(
                pts=Case(
                    When(is_win=True, then=Value(3)),
                    When(own_goals=F('opponent_goals'), then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField()
                )
            ).values('own_manager_name')
            .annotate(total=Sum('pts'))
            .order_by('-total')[:3]
        )
    elif stat == 'draws':
        results = (
            qs.annotate(
                is_draw=Case(
                    When(own_goals=F('opponent_goals'), then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField()
                )
            ).values('own_manager_name')
            .annotate(total=Sum('is_draw'))
            .order_by('-total')[:3]
        )
    elif stat == 'losses':
        results = (
            qs.annotate(
                is_loss=Case(
                    When(is_win=False, then=Value(1)),
                    default=Value(0),
                    output_field=IntegerField()
                )
            ).values('own_manager_name')
            .annotate(total=Sum('is_loss'))
            .order_by('-total')[:3]
        )
    else:
        return []

    return [{'player_name': r.get('own_manager_name', ''), 'total': r.get('total', 0)} for r in results]


def build_question_response(question_meta):
    """Given question metadata, fetch top3 and build response."""
    qtype = question_meta['type']
    stat = question_meta['stat']
    comp_id = question_meta['competition_id']

    if qtype == 'player_season':
        year = question_meta['year']
        top3 = get_top3_player(stat, comp_id, year)
        header = f"Season {year} - {comp_id} - Top {question_meta['stat_label']}"
    elif qtype == 'player_alltime':
        top3 = get_top3_player(stat, comp_id)
        header = f"All-Time - {comp_id} - Top {question_meta['stat_label']}"
    elif qtype == 'team_season':
        season = question_meta['season']
        top3 = get_top3_team(stat, comp_id, season)
        header = f"Season {season} - {comp_id} - Top Team {question_meta['stat_label']}"
    elif qtype == 'team_alltime':
        top3 = get_top3_team(stat, comp_id)
        header = f"All-Time - {comp_id} - Top Team {question_meta['stat_label']}"
    elif qtype == 'manager_season':
        season = question_meta['season']
        top3 = get_top3_manager(stat, comp_id, season)
        header = f"Season {season} - {comp_id} - Top Manager {question_meta['stat_label']}"
    elif qtype == 'manager_alltime':
        top3 = get_top3_manager(stat, comp_id)
        header = f"All-Time - {comp_id} - Top Manager {question_meta['stat_label']}"
    else:
        return None

    if not top3:
        return None

    # Build ranked entries: [{rank, name_length, stat_value}]
    entries = []
    for i, item in enumerate(top3[:3]):
        name = item.get('player_name', '')
        entries.append({
            'rank': i + 1,
            'name': name,
            'surname_length': len(name.split()[-1]) if name else 0,
            'stat_value': item.get('total', 0),
        })

    if not entries:
        return None

    # The stat value for rank 1 (leader) is revealed
    displayed_stat = entries[0]['stat_value']

    return {
        'question_meta': question_meta,
        'header': header,
        'stat_label': question_meta['stat_label'],
        'stat_value_leader': displayed_stat,
        'entries': [
            {
                'rank': e['rank'],
                'surname_length': e['surname_length'],
                'name': None,  # hidden for frontend
                'stat_value': e['stat_value'],
            }
            for e in entries
        ],
        'answers': [e['name'] for e in entries],  # backend reference, not sent to frontend
    }


class StatsQuizStartView(APIView):
    """
    POST /api/statsquiz/start/
    {
        "mode": "player_season"|"player_alltime"|"team_season"|"team_alltime"|"manager_season"|"manager_alltime",
        "league_ids": ["L1", ...],
        "seasons": [2019, 2020],  // optional
    }
    Returns question + pool_size
    """
    def post(self, request):
        mode = request.data.get('mode', 'player_season')
        league_ids = request.data.get('league_ids', [])
        seasons = request.data.get('seasons', [])

        if not league_ids:
            return Response({'error': 'league_ids required'}, status=400)
        if mode not in VALID_MODES:
            return Response({'error': f'Invalid mode. Valid: {VALID_MODES}'}, status=400)

        pool = generate_question_pool(mode, league_ids, seasons)
        if not pool:
            return Response({'error': 'No questions found for given parameters'}, status=404)

        # Try to build a valid question
        question = None
        used = []
        for q_meta in pool:
            q = build_question_response(q_meta)
            if q and len(q['answers']) >= 1:
                question = q
                used.append(pool.index(q_meta))
                break

        if not question:
            return Response({'error': 'Could not build question from data'}, status=404)

        # Return serializable pool indices & question without answers
        response_question = dict(question)
        answers = response_question.pop('answers')

        return Response({
            'question': response_question,
            'pool': pool,
            'used_indices': used,
            'score': 0,
            'mode': mode,
        })


class StatsQuizNextView(APIView):
    """
    POST /api/statsquiz/next/
    {
        "pool": [...],
        "used_indices": [...],
        "score": 5,
        "mode": "...",
    }
    Returns next question from pool.
    """
    def post(self, request):
        pool = request.data.get('pool', [])
        used_indices = request.data.get('used_indices', [])
        score = request.data.get('score', 0)

        remaining = [i for i in range(len(pool)) if i not in used_indices]
        if not remaining:
            return Response({'game_over': True, 'final_score': score})

        random.shuffle(remaining)
        question = None
        chosen_idx = None
        for idx in remaining:
            q = build_question_response(pool[idx])
            if q and len(q.get('answers', [])) >= 1:
                question = q
                chosen_idx = idx
                break

        if not question:
            return Response({'game_over': True, 'final_score': score})

        response_question = dict(question)
        response_question.pop('answers')

        return Response({
            'question': response_question,
            'used_indices': used_indices + [chosen_idx],
            'score': score,
        })


class StatsQuizAnswerView(APIView):
    """
    POST /api/statsquiz/answer/
    {
        "question_meta": {...},
        "answers": ["Salah", "Firmino", "Mane"],  // player answers by rank
        "score": 5,
    }
    Returns {correct: [true/false, ...], score: new_score}
    """
    def post(self, request):
        question_meta = request.data.get('question_meta')
        user_answers = request.data.get('answers', [])  # list of 3 surnames
        score = request.data.get('score', 0)

        if not question_meta:
            return Response({'error': 'question_meta required'}, status=400)

        q = build_question_response(question_meta)
        if not q:
            return Response({'error': 'Could not rebuild question'}, status=404)

        correct_answers = q['answers']
        results = []
        new_score = score

        for i, correct in enumerate(correct_answers[:3]):
            user_ans = user_answers[i].strip().lower() if i < len(user_answers) else ''
            # Handle potential None or empty correct names
            if not correct:
                results.append({
                    'rank': i + 1,
                    'is_correct': False,
                    'correct_answer': '',
                    'user_answer': user_answers[i] if i < len(user_answers) else '',
                })
                continue

            correct_surname = correct.split()[-1].lower()
            is_correct = user_ans == correct_surname
            results.append({
                'rank': i + 1,
                'is_correct': is_correct,
                'correct_answer': correct,
                'user_answer': user_answers[i] if i < len(user_answers) else '',
            })
            if is_correct:
                new_score += 10
            else:
                # Only penalize if user actually gave an answer
                if user_ans:
                    new_score = max(0, new_score - 5)

        return Response({
            'results': results,
            'score': new_score,
            'correct_answers': correct_answers,
        })
