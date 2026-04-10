from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Competition, Game
from .serializers import CompetitionSerializer


class CompetitionListView(APIView):
    def get(self, request):
        competitions = Competition.objects.all().order_by('name')
        serializer = CompetitionSerializer(competitions, many=True)
        return Response(serializer.data)


class LeagueListView(APIView):
    """Returns domestic leagues only."""
    def get(self, request):
        leagues = Competition.objects.filter(
            type='domestic_league'
        ).order_by('country_name', 'name')
        serializer = CompetitionSerializer(leagues, many=True)
        return Response(serializer.data)


class SeasonListView(APIView):
    def get(self, request):
        seasons = Game.objects.values_list('season', flat=True).distinct().order_by('-season')
        seasons = [s for s in seasons if s is not None]
        return Response(seasons)
