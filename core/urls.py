from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', lambda request: redirect('login'), name='home'),
    path('accounts/', include('accounts.urls')),
    path('adminpanel/', include('adminpanel.urls')),
    path('appointments/', include('appointments.urls')),
    path('patient/', include('patient.urls')),
    path('doctor/', include('doctor.urls')),
]
