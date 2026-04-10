from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.MatchEventsStartView.as_view(), name='matchevents-start'),
    path('answer/', views.MatchEventsAnswerView.as_view(), name='matchevents-answer'),
]
