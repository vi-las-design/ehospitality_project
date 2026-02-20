from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Appointment
from .forms import AppointmentForm
from accounts.decorators import role_required


@login_required
@role_required('PATIENT')
def book_appointment(request):
    form = AppointmentForm(request.POST or None)
    if form.is_valid():
        appointment = form.save(commit=False)
        appointment.patient = request.user
        appointment.save()
        return redirect('patient_dashboard')
    return render(request, 'appointments/book.html', {'form': form})


@login_required
@role_required('PATIENT')
def my_appointments(request):
    appointments = Appointment.objects.filter(patient=request.user).order_by('-date')
    return render(request, 'appointments/my_appointments.html', {'appointments': appointments})
