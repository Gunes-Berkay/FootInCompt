from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.TransferHighLowStartView.as_view(), name='transfers-start'),
    path('answer/', views.TransferHighLowAnswerView.as_view(), name='transfers-answer'),
]
