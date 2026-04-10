from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/highlow/', include('highlow.urls')),
    path('api/statsquiz/', include('statsquiz.urls')),
    path('api/lineup/', include('lineup.urls')),
    path('api/matchevents/', include('matchevents.urls')),
    path('api/tournament/', include('tournament.urls')),
    path('api/transfers/', include('transfers.urls')),
    path('api/playerfinder/', include('playerfinder.urls')),
    path('api/core/', include('core.urls')),
]
