from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.StatsQuizStartView.as_view(), name='statsquiz-start'),
    path('answer/', views.StatsQuizAnswerView.as_view(), name='statsquiz-answer'),
    path('next/', views.StatsQuizNextView.as_view(), name='statsquiz-next'),
]
