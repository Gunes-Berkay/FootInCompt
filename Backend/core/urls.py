from django.urls import path
from . import views

urlpatterns = [
    path('competitions/', views.CompetitionListView.as_view(), name='competition-list'),
    path('leagues/', views.LeagueListView.as_view(), name='league-list'),
    path('seasons/', views.SeasonListView.as_view(), name='season-list'),
]
