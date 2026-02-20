from django.urls import path
from . import views

urlpatterns = [
    path('', views.patient_dashboard, name='patient_dashboard'),
    path('records/', views.my_medical_records, name='my_medical_records'),
    path('prescriptions/', views.my_prescriptions, name='my_prescriptions'),
    path('bills/', views.my_bills, name='my_bills'),
    path('bills/pay/<int:bill_id>/', views.pay_bill, name='pay_bill'),
    path('bills/complete/<int:bill_id>/', views.payment_complete, name='payment_complete'),
    path('bills/success/<int:bill_id>/', views.payment_success, name='payment_success'),
    path('stripe-webhook/', views.stripe_webhook, name='stripe_webhook'),
]
