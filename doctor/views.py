from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from accounts.decorators import role_required
from patient.models import MedicalRecord
from adminpanel.models import Bill
from .models import Prescription
from .forms import PrescriptionForm, MedicalRecordForm, GenerateBillForm


@login_required
@role_required('DOCTOR')
def doctor_dashboard(request):
    appointments = request.user.doctor_appointments.all().order_by('-date')[:10]
    prescriptions = Prescription.objects.filter(doctor=request.user).order_by('-prescribed_at')[:5]
    patient_ids = request.user.doctor_appointments.values_list('patient_id', flat=True).distinct()
    doctor_apt_ids = request.user.doctor_appointments.values_list('id', flat=True)
    total_bills = Bill.objects.filter(appointment_id__in=doctor_apt_ids).count()
    context = {
        'appointments': appointments,
        'prescriptions': prescriptions,
        'total_patients': patient_ids.count(),
        'total_prescriptions': Prescription.objects.filter(doctor=request.user).count(),
        'total_appointments': request.user.doctor_appointments.count(),
        'total_bills': total_bills,
    }
    return render(request, 'doctor/dashboard.html', context)


@login_required
@role_required('DOCTOR')
def give_prescription(request):
    form = PrescriptionForm(doctor=request.user, data=request.POST or None)
    if form.is_valid():
        prescription = form.save(commit=False)
        prescription.doctor = request.user
        prescription.save()
        messages.success(request, f'Prescription for {prescription.patient.get_full_name() or prescription.patient.username} created.')
        return redirect('doctor_prescriptions')
    return render(request, 'doctor/give_prescription.html', {'form': form})


@login_required
@role_required('DOCTOR')
def doctor_prescriptions(request):
    prescriptions = Prescription.objects.filter(doctor=request.user).order_by('-prescribed_at')
    return render(request, 'doctor/prescriptions.html', {'prescriptions': prescriptions})


@login_required
@role_required('DOCTOR')
def view_patient_records(request):
    patient_ids = request.user.doctor_appointments.values_list('patient_id', flat=True).distinct()
    records = MedicalRecord.objects.filter(patient_id__in=patient_ids).order_by('-created_at')
    return render(request, 'doctor/patient_records.html', {'records': records})


@login_required
@role_required('DOCTOR')
def add_medical_record(request):
    form = MedicalRecordForm(doctor=request.user, data=request.POST or None)
    if form.is_valid():
        record = form.save(commit=False)
        record.doctor = request.user
        record.save()
        messages.success(request, 'Medical record added successfully.')
        return redirect('view_patient_records')
    return render(request, 'doctor/add_medical_record.html', {'form': form})


@login_required
@role_required('DOCTOR')
def patient_detail(request, patient_id):
    patient = get_object_or_404(User, id=patient_id)
    has_access = request.user.doctor_appointments.filter(patient=patient).exists()
    if not has_access:
        messages.error(request, 'You do not have access to this patient.')
        return redirect('doctor_dashboard')
    records = MedicalRecord.objects.filter(patient=patient)
    prescriptions = Prescription.objects.filter(patient=patient, doctor=request.user)
    appointments = request.user.doctor_appointments.filter(patient=patient).order_by('-date')
    doctor_apt_ids = appointments.values_list('id', flat=True)
    bills = Bill.objects.filter(appointment_id__in=doctor_apt_ids).order_by('-created_at')
    return render(request, 'doctor/patient_detail.html', {
        'patient': patient, 'records': records,
        'prescriptions': prescriptions, 'appointments': appointments,
        'bills': bills,
    })


@login_required
@role_required('DOCTOR')
def generate_bill(request, patient_id=None):
    patient = None
    if patient_id:
        patient = get_object_or_404(User, id=patient_id)
        has_access = request.user.doctor_appointments.filter(patient=patient).exists()
        if not has_access:
            messages.error(request, 'You do not have access to this patient.')
            return redirect('doctor_dashboard')

    form = GenerateBillForm(doctor=request.user, patient=patient, data=request.POST or None)
    if form.is_valid():
        bill = form.save()
        patient_name = bill.appointment.patient.get_full_name() or bill.appointment.patient.username
        messages.success(request, f'Bill of ₹{bill.amount} generated for {patient_name}. They can now view and pay it.')
        if patient_id:
            return redirect('patient_detail', patient_id=patient_id)
        return redirect('doctor_bills')
    return render(request, 'doctor/generate_bill.html', {
        'form': form,
        'patient': patient,
    })


@login_required
@role_required('DOCTOR')
def complete_appointment(request, appointment_id):
    from appointments.models import Appointment
    appointment = get_object_or_404(Appointment, id=appointment_id, doctor=request.user)
    if request.method == 'POST':
        if appointment.status not in ('COMPLETED', 'CANCELLED'):
            appointment.status = 'COMPLETED'
            appointment.save()
            messages.success(request, f'Appointment with {appointment.patient.get_full_name() or appointment.patient.username} marked as completed.')
        else:
            messages.warning(request, 'Appointment is already completed or cancelled.')
    return redirect('doctor_dashboard')


@login_required
@role_required('DOCTOR')
def doctor_bills(request):
    doctor_apt_ids = request.user.doctor_appointments.values_list('id', flat=True)
    bills = Bill.objects.filter(appointment_id__in=doctor_apt_ids).select_related(
        'appointment__patient', 'appointment__doctor'
    ).order_by('-created_at')
    total_amount = sum(b.amount for b in bills)
    paid_amount = sum(b.amount for b in bills if b.payment_status == 'PAID')
    pending_amount = sum(b.amount for b in bills if b.payment_status == 'PENDING')
    return render(request, 'doctor/bills.html', {
        'bills': bills,
        'total_amount': total_amount,
        'paid_amount': paid_amount,
        'pending_amount': pending_amount,
    })
