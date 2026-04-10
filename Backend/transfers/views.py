"""
Transfer High-Low quiz views (Mode 6):
Sub-modes:
  1 - Two clubs: which spent more in a transfer season?
  2 - Two players: who received a higher total transfer fee?
  3 - A team's biggest single transfer
"""
import random
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Sum, Max, Q
from core.models import Transfer, Club


class TransferHighLowStartView(APIView):
    """
    POST /api/transfers/start/
    {
        "mode": 1|2|3,
        "league_ids": ["L1", ...],
        "season": "22/23",   // optional for mode 1
    }
    """
    def post(self, request):
        mode = int(request.data.get('mode', 1))
        league_ids = request.data.get('league_ids', [])
        season = request.data.get('season')

        if mode == 1:
            return self._start_club_season_spend(league_ids, season)
        elif mode == 2:
            return self._start_player_total_fee(league_ids)
        elif mode == 3:
            return self._start_club_biggest_transfer(league_ids)
        else:
            return Response({'error': 'Invalid mode'}, status=400)

    def _start_club_season_spend(self, league_ids, season):
        qs = Transfer.objects.filter(transfer_fee__gt=0)
        if league_ids:
            qs = qs.filter(to_club__domestic_competition_id__in=league_ids)
        if not season:
            seasons = list(qs.values_list('transfer_season', flat=True).distinct())
            if not seasons:
                return Response({'error': 'No transfer data'}, status=404)
            season = random.choice(seasons)

        qs = qs.filter(transfer_season=season)
        club_spends = (
            qs.values('to_club_id', 'to_club_name')
            .annotate(total_spend=Sum('transfer_fee'))
            .filter(total_spend__isnull=False, total_spend__gt=0)
            .order_by('-total_spend')
        )

        club_list = list(club_spends[:100])
        if len(club_list) < 2:
            return Response({'error': 'Not enough clubs'}, status=404)

        left_data, right_data = random.sample(club_list, 2)
        reveal_left = random.choice([True, False])

        return Response({
            'mode': 1,
            'season': season,
            'stat_label': f'Total Transfer Spend ({season}) (€)',
            'left': {
                'club_id': left_data['to_club_id'],
                'name': left_data['to_club_name'],
                'value': left_data['total_spend'] if reveal_left else None,
            },
            'right': {
                'club_id': right_data['to_club_id'],
                'name': right_data['to_club_name'],
                'value': right_data['total_spend'] if not reveal_left else None,
            },
            'left_value': left_data['total_spend'],
            'right_value': right_data['total_spend'],
            'score': 0,
        })

    def _start_player_total_fee(self, league_ids):
        qs = Transfer.objects.filter(transfer_fee__gt=0)
        if league_ids:
            qs = qs.filter(Q(to_club__domestic_competition_id__in=league_ids) | Q(from_club__domestic_competition_id__in=league_ids))

        player_fees = (
            qs.values('player_id', 'player_name')
            .annotate(total_fee=Sum('transfer_fee'))
            .filter(total_fee__isnull=False, total_fee__gt=0)
            .order_by('-total_fee')
        )
        player_list = list(player_fees[:200])
        if len(player_list) < 2:
            return Response({'error': 'Not enough player transfer data'}, status=404)

        left_data, right_data = random.sample(player_list[:50], 2)
        reveal_left = random.choice([True, False])

        return Response({
            'mode': 2,
            'stat_label': 'Total Transfer Fee Received (€)',
            'left': {
                'player_id': left_data['player_id'],
                'name': left_data['player_name'],
                'value': left_data['total_fee'] if reveal_left else None,
            },
            'right': {
                'player_id': right_data['player_id'],
                'name': right_data['player_name'],
                'value': right_data['total_fee'] if not reveal_left else None,
            },
            'left_value': left_data['total_fee'],
            'right_value': right_data['total_fee'],
            'score': 0,
        })

    def _start_club_biggest_transfer(self, league_ids):
        qs = Transfer.objects.filter(transfer_fee__gt=0)
        if league_ids:
            qs = qs.filter(Q(to_club__domestic_competition_id__in=league_ids) | Q(from_club__domestic_competition_id__in=league_ids))

        club_max = (
            qs.values('to_club_id', 'to_club_name')
            .annotate(max_fee=Max('transfer_fee'))
            .filter(max_fee__gt=0)
            .order_by('-max_fee')
        )
        club_list = list(club_max[:100])
        if len(club_list) < 2:
            return Response({'error': 'Not enough club data'}, status=404)

        left_data, right_data = random.sample(club_list[:30], 2)
        reveal_left = random.choice([True, False])

        return Response({
            'mode': 3,
            'stat_label': 'Biggest Single Transfer Fee (€)',
            'left': {
                'club_id': left_data['to_club_id'],
                'name': left_data['to_club_name'],
                'value': left_data['max_fee'] if reveal_left else None,
            },
            'right': {
                'club_id': right_data['to_club_id'],
                'name': right_data['to_club_name'],
                'value': right_data['max_fee'] if not reveal_left else None,
            },
            'left_value': left_data['max_fee'],
            'right_value': right_data['max_fee'],
            'score': 0,
        })


class TransferHighLowAnswerView(APIView):
    """
    POST /api/transfers/answer/
    {
        "chosen_side": "left"|"right",
        "left_value": 100000000,
        "right_value": 80000000,
        "score": 5,
    }
    """
    def post(self, request):
        chosen_side = request.data.get('chosen_side')
        left_value = float(request.data.get('left_value', 0))
        right_value = float(request.data.get('right_value', 0))
        score = request.data.get('score', 0)

        if left_value >= right_value:
            correct_side = 'left'
        else:
            correct_side = 'right'

        is_correct = chosen_side == correct_side
        new_score = (score + 10) if is_correct else max(0, score - 5)

        return Response({
            'correct': is_correct,
            'correct_side': correct_side,
            'left_value_revealed': left_value,
            'right_value_revealed': right_value,
            'score': new_score,
        })
