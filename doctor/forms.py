from django import forms
from django.contrib.auth.models import User
from .models import Prescription
from patient.models import MedicalRecord
from adminpanel.models import Bill
from appointments.models import Appointment


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ['patient', 'appointment', 'medication', 'dosage', 'frequency', 'duration', 'instructions']

    def __init__(self, doctor=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        attrs = {'class': 'form-control'}
        for field in self.fields.values():
            field.widget.attrs.update(attrs)

        if doctor:
            from appointments.models import Appointment
            patient_ids = doctor.doctor_appointments.values_list('patient_id', flat=True).distinct()
            self.fields['patient'].queryset = User.objects.filter(id__in=patient_ids)
            self.fields['appointment'].queryset = Appointment.objects.filter(
                doctor=doctor, status__in=['CONFIRMED', 'COMPLETED']
            )
        self.fields['appointment'].required = False
        self.fields['appointment'].empty_label = '— Not linked to appointment —'
        self.fields['instructions'].required = False
        self.fields['instructions'].widget = forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
        self.fields['medication'].widget.attrs['placeholder'] = 'e.g. Paracetamol 500mg'
        self.fields['dosage'].widget.attrs['placeholder'] = 'e.g. 1 tablet'
        self.fields['frequency'].widget.attrs['placeholder'] = 'e.g. Twice a day after meals'
        self.fields['duration'].widget.attrs['placeholder'] = 'e.g. 5 days'


class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ['patient', 'title', 'description', 'diagnosis']

    def __init__(self, doctor=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        attrs = {'class': 'form-control'}
        for field in self.fields.values():
            field.widget.attrs.update(attrs)
        if doctor:
            patient_ids = doctor.doctor_appointments.values_list('patient_id', flat=True).distinct()
            self.fields['patient'].queryset = User.objects.filter(id__in=patient_ids)
        self.fields['description'].widget = forms.Textarea(attrs={'class': 'form-control', 'rows': 4})
        self.fields['diagnosis'].widget = forms.Textarea(attrs={'class': 'form-control', 'rows': 3})
        self.fields['diagnosis'].required = False


class GenerateBillForm(forms.ModelForm):
    class Meta:
        model = Bill
        fields = ['appointment', 'amount', 'insurance_provider', 'due_date']
        widgets = {
            'due_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

    def __init__(self, doctor=None, patient=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        attrs = {'class': 'form-control'}
        for field in self.fields.values():
            field.widget.attrs.update(attrs)
        self.fields['due_date'].widget = forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
        self.fields['insurance_provider'].required = False
        self.fields['insurance_provider'].widget.attrs['placeholder'] = 'e.g. Star Health, HDFC Ergo'
        self.fields['amount'].widget.attrs['placeholder'] = 'e.g. 1500.00'

        if doctor:
            qs = Appointment.objects.filter(doctor=doctor, status='COMPLETED')
            if patient:
                qs = qs.filter(patient=patient)
            # Exclude appointments that already have a bill
            billed_ids = Bill.objects.values_list('appointment_id', flat=True)
            qs = qs.exclude(id__in=billed_ids)
            self.fields['appointment'].queryset = qs
