from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.LineupQuizStartView.as_view(), name='lineup-start'),
    path('hint/', views.LineupHintView.as_view(), name='lineup-hint'),
    path('answer/', views.LineupAnswerView.as_view(), name='lineup-answer'),
]
