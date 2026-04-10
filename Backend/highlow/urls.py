from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.HighLowStartView.as_view(), name='highlow-start'),
    path('answer/', views.HighLowAnswerView.as_view(), name='highlow-answer'),
]
