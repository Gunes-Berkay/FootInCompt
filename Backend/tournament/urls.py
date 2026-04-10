from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.TournamentQuizStartView.as_view(), name='tournament-start'),
    path('answer/', views.TournamentAnswerView.as_view(), name='tournament-answer'),
]
