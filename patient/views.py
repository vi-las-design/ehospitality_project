import json
import stripe

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from adminpanel.models import Bill
from .models import MedicalRecord, Payment
from doctor.models import Prescription


# ─── Patient Dashboard ───────────────────────────────────────────────────────

@login_required
@role_required('PATIENT')
def patient_dashboard(request):
    bills = Bill.objects.filter(appointment__patient=request.user)
    records = MedicalRecord.objects.filter(patient=request.user)
    appointments = request.user.patient_appointments.all().order_by('-date')[:5]
    prescriptions = Prescription.objects.filter(patient=request.user).order_by('-prescribed_at')[:5]
    context = {
        'bills': bills,
        'records': records,
        'appointments': appointments,
        'prescriptions': prescriptions,
        'pending_bills': bills.filter(payment_status='PENDING').count(),
        'total_records': records.count(),
    }
    return render(request, 'patient/dashboard.html', context)


@login_required
@role_required('PATIENT')
def my_medical_records(request):
    records = MedicalRecord.objects.filter(patient=request.user)
    return render(request, 'patient/medical_records.html', {'records': records})


@login_required
@role_required('PATIENT')
def my_prescriptions(request):
    prescriptions = Prescription.objects.filter(patient=request.user).order_by('-prescribed_at')
    return render(request, 'patient/prescriptions.html', {'prescriptions': prescriptions})


@login_required
@role_required('PATIENT')
def my_bills(request):
    bills = Bill.objects.filter(appointment__patient=request.user)
    return render(request, 'patient/bills.html', {'bills': bills})


# ─── Stripe Payment Flow ─────────────────────────────────────────────────────

@login_required
@role_required('PATIENT')
def pay_bill(request, bill_id):
    """
    Step 1: Create a Stripe PaymentIntent and render the payment page
            with Stripe Elements (card form).
    """
    bill = get_object_or_404(Bill, id=bill_id, appointment__patient=request.user)

    if bill.payment_status == 'PAID':
        messages.info(request, 'This bill has already been paid.')
        return redirect('my_bills')

    stripe.api_key = settings.STRIPE_SECRET_KEY
    amount_cents = int(bill.amount * 100)   # Stripe uses smallest currency unit

    try:
        intent = stripe.PaymentIntent.create(
            amount=amount_cents,
            currency='inr',
            description=f'eHospital Bill #{bill.id} — {bill.appointment}',
            metadata={
                'bill_id': str(bill.id),
                'patient_id': str(request.user.id),
                'patient': request.user.username,
            },
            receipt_email=request.user.email or None,
        )
    except stripe.error.StripeError as e:
        messages.error(request, f'Unable to initiate payment. Please try again. ({e.user_message})')
        return redirect('my_bills')

    context = {
        'bill': bill,
        'stripe_publishable_key': settings.STRIPE_PUBLISHABLE_KEY,
        'client_secret': intent.client_secret,
        'amount_cents': amount_cents,
        'patient_name': request.user.get_full_name() or request.user.username,
        'patient_email': request.user.email,
    }
    return render(request, 'patient/payment_gateway.html', context)


@login_required
@role_required('PATIENT')
def payment_complete(request, bill_id):
    """
    Step 2: Stripe redirects here after 3DS / card confirmation.
    We retrieve the PaymentIntent by its ID (passed as query param by Stripe)
    and verify that it succeeded before recording the payment.
    """
    bill = get_object_or_404(Bill, id=bill_id, appointment__patient=request.user)

    payment_intent_id = request.GET.get('payment_intent', '')
    if not payment_intent_id:
        messages.error(request, 'No payment information received.')
        return redirect('my_bills')

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
    except stripe.error.StripeError as e:
        messages.error(request, f'Could not verify payment: {e.user_message}')
        return redirect('my_bills')

    if intent.status == 'succeeded':
        if bill.payment_status != 'PAID':
            Payment.objects.create(
                patient=request.user,
                bill=bill,
                amount=bill.amount,
                payment_method='STRIPE',
                transaction_id=intent.id,
                status='SUCCESS',
            )
            bill.payment_status = 'PAID'
            bill.save()
        return redirect('payment_success', bill_id=bill.id)

    # Payment not yet successful (requires_action, etc.)
    messages.warning(request, f'Payment status: {intent.status}. Please complete the payment.')
    return redirect('pay_bill', bill_id=bill.id)


@login_required
@role_required('PATIENT')
def payment_success(request, bill_id):
    bill = get_object_or_404(Bill, id=bill_id, appointment__patient=request.user)
    payment = bill.payments.filter(status='SUCCESS').last()
    return render(request, 'patient/payment_success.html', {'bill': bill, 'payment': payment})


# ─── Stripe Webhook ──────────────────────────────────────────────────────────

@csrf_exempt
@require_POST
def stripe_webhook(request):
    """
    Handles Stripe server-to-server webhook events.
    Register this URL in your Stripe Dashboard → Developers → Webhooks:
        https://yourdomain.com/patient/stripe-webhook/
    Listen for the  payment_intent.succeeded  event.
    """
    payload    = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE', '')
    webhook_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', '')

    if webhook_secret:
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        except (ValueError, stripe.error.SignatureVerificationError):
            return HttpResponse(status=400)
    else:
        try:
            event = json.loads(payload)
        except json.JSONDecodeError:
            return HttpResponseBadRequest('Invalid JSON.')

    if event['type'] == 'payment_intent.succeeded':
        intent  = event['data']['object']
        pay_id  = intent['id']
        bill_id = intent.get('metadata', {}).get('bill_id')

        if bill_id:
            try:
                bill = Bill.objects.get(id=bill_id)
                if bill.payment_status != 'PAID':
                    Payment.objects.get_or_create(
                        transaction_id=pay_id,
                        defaults={
                            'patient': bill.appointment.patient,
                            'bill': bill,
                            'amount': bill.amount,
                            'payment_method': 'STRIPE',
                            'status': 'SUCCESS',
                        }
                    )
                    bill.payment_status = 'PAID'
                    bill.save()
            except Bill.DoesNotExist:
                pass

    return JsonResponse({'status': 'ok'})
