from django.db import models


class Department(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()

    def __str__(self):
        return self.name


class Facility(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    resources = models.TextField()

    def __str__(self):
        return self.name
    


# Remove the direct import: from appointments.models import Appointment

class Bill(models.Model):
    # FIX: Use string reference 'appointments.Appointment'
    appointment = models.OneToOneField('appointments.Appointment', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(
        max_length=10, 
        choices=[('PAID', 'Paid'), ('PENDING', 'Pending')], 
        default='PENDING'
    )
    insurance_provider = models.CharField(max_length=100, blank=True, null=True)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Bill for {self.appointment} - {self.payment_status}"
