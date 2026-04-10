from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Competition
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
