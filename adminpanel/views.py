from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django import forms
from accounts.decorators import role_required
from accounts.models import Profile


# =========================
# USER FORM
# =========================
class AdminUserForm(forms.ModelForm):
    role = forms.ChoiceField(
        choices=Profile.ROLE_CHOICES
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
            Profile.objects.update_or_create(
                user=user,
                defaults={'role': self.cleaned_data['role']}
            )
        return user


# =========================
# ADMIN DASHBOARD
# =========================
@login_required
@role_required('ADMIN')
def admin_dashboard(request):

    users = User.objects.select_related('profile').all().order_by('-date_joined')

    paginator = Paginator(users, 10)
    page_number = request.GET.get('page')
    users_page = paginator.get_page(page_number)

    context = {
        'users': users_page,
        'total_users': User.objects.count(),
        'total_doctors': Profile.objects.filter(role='DOCTOR').count(),
        'total_patients': Profile.objects.filter(role='PATIENT').count(),
    }

    return render(request, 'adminpanel/dashboard.html', context)


# =========================
# CREATE USER
# =========================
@login_required
@role_required('ADMIN')
def create_user(request):
    form = AdminUserForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect('admin_dashboard')

    return render(request, 'adminpanel/user_form.html', {'form': form})


# =========================
# UPDATE USER
# =========================
@login_required
@role_required('ADMIN')
def update_user(request, pk):
    user = get_object_or_404(User, id=pk)
    profile, _ = Profile.objects.get_or_create(user=user)

    if request.method == "POST":
        user.username = request.POST.get('username')
        user.email = request.POST.get('email')
        profile.role = request.POST.get('role')
        user.save()
        profile.save()
        return redirect('admin_dashboard')

    return render(request, 'adminpanel/user_edit.html', {
        'user_obj': user,
        'profile': profile
    })


# =========================
# DELETE USER
# =========================
@login_required
@role_required('ADMIN')
def delete_user(request, pk):
    user = get_object_or_404(User, id=pk)

    if request.method == "POST":
        user.delete()
        return redirect('admin_dashboard')

    return render(request, 'adminpanel/user_delete.html', {'user_obj': user})
