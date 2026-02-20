from django.db import models
from django.contrib.auth.models import User


class Prescription(models.Model):
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='given_prescriptions')
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_prescriptions')
    appointment = models.ForeignKey(
        'appointments.Appointment', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='prescription'
    )
    medication = models.CharField(max_length=200)
    dosage = models.CharField(max_length=100)
    frequency = models.CharField(max_length=100, help_text="e.g. Twice a day after meals")
    duration = models.CharField(max_length=100, help_text="e.g. 7 days")
    instructions = models.TextField(blank=True)
    prescribed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Rx: {self.medication} for {self.patient.username} by Dr. {self.doctor.username}"

    class Meta:
        ordering = ['-prescribed_at']
