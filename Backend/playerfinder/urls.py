from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.PlayerFinderStartView.as_view(), name='playerfinder-start'),
    path('hint/', views.PlayerFinderHintView.as_view(), name='playerfinder-hint'),
    path('answer/', views.PlayerFinderAnswerView.as_view(), name='playerfinder-answer'),
]
