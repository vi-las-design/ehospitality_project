from django.urls import path
from . import views

urlpatterns = [
    path('', views.doctor_dashboard, name='doctor_dashboard'),
    path('prescription/new/', views.give_prescription, name='give_prescription'),
    path('prescriptions/', views.doctor_prescriptions, name='doctor_prescriptions'),
    path('records/', views.view_patient_records, name='view_patient_records'),
    path('records/add/', views.add_medical_record, name='add_medical_record'),
    path('patient/<int:patient_id>/', views.patient_detail, name='patient_detail'),
    path('appointment/<int:appointment_id>/complete/', views.complete_appointment, name='complete_appointment'),
    path('bills/', views.doctor_bills, name='doctor_bills'),
    path('bills/generate/', views.generate_bill, name='generate_bill'),
    path('bills/generate/<int:patient_id>/', views.generate_bill, name='generate_bill_for_patient'),
]
