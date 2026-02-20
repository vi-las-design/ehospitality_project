from django.db import models
from django.contrib.auth.models import User


class MedicalRecord(models.Model):
    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='medical_records')
    doctor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='doctor_records')
    title = models.CharField(max_length=200)
    description = models.TextField()
    diagnosis = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.patient.username} - {self.title}"

    class Meta:
        ordering = ['-created_at']


class Payment(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    ]

    patient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    bill = models.ForeignKey('adminpanel.Bill', on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(
        max_length=20,
        choices=[
            ('CARD', 'Credit/Debit Card'),
            ('UPI', 'UPI'),
            ('NETBANKING', 'Net Banking'),
            ('CASH', 'Cash'),
            ('STRIPE', 'Stripe'),
        ],
        default='STRIPE'
    )
    transaction_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    paid_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment #{self.id} by {self.patient.username} - {self.status}"

    class Meta:
        ordering = ['-paid_at']
