from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required

from accounts.forms import (
    FreelancerSignUpForm,
    RecruiterSignUpForm,
    FreelancerProfileForm,
)
from accounts.models import FreelancerProfile
from jobs.models import Job, JobApplication, SavedJob, Interview
from jobs.utils import get_recommended_jobs_for_user


# -----------------------------
# Home Page
# -----------------------------
def home(request):
    return render(request, "home.html")


# -----------------------------
# Freelancer Signup
# -----------------------------
def freelancer_signup(request):
    if request.method == "POST":
        form = FreelancerSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            FreelancerProfile.objects.get_or_create(user=user)
            messages.success(request, "Freelancer account created successfully!")
            return redirect("freelancer_dashboard")
    else:
        form = FreelancerSignUpForm()

    return render(request, "accounts/freelancer_signup.html", {"form": form})


# -----------------------------
# Recruiter Signup
# -----------------------------
def recruiter_signup(request):
    if request.method == "POST":
        form = RecruiterSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Recruiter account created successfully!")
            return redirect("recruiter_dashboard")
    else:
        form = RecruiterSignUpForm()

    return render(request, "accounts/recruiter_signup.html", {"form": form})


# -----------------------------
# Login
# -----------------------------
def login_user(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            user = authenticate(username=username, password=password)

            if user is not None:
                login(request, user)
                next_url = request.GET.get("next") or request.POST.get("next")
                if next_url:
                    return redirect(next_url)

                if user.role == "freelancer":
                    return redirect("freelancer_dashboard")
                if user.role == "recruiter":
                    return redirect("recruiter_dashboard")

                return redirect("home")

        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()

    for field in form.fields.values():
        field.widget.attrs.setdefault("class", "form-control")

    return render(request, "accounts/login.html", {"form": form})


# -----------------------------
# Logout
# -----------------------------
def logout_user(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect("home")


# -----------------------------
# Freelancer Dashboard
# -----------------------------
@login_required
def freelancer_dashboard(request):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can access this dashboard.")
        return redirect("home")

    profile, _ = FreelancerProfile.objects.get_or_create(user=request.user)
    applications = (
        JobApplication.objects.filter(applicant=profile)
        .select_related("job")
        .order_by("-applied_at")
    )
    saved_jobs = (
        SavedJob.objects.filter(freelancer=profile)
        .select_related("job")
        .order_by("-saved_at")
    )
    interviews = (
        Interview.objects.filter(freelancer=profile)
        .select_related("job")
        .order_by("date", "time")
    )
    recommended_jobs = get_recommended_jobs_for_user(request.user, limit=6)
    skills = profile.freelancer_skills.select_related("skill").all()

    return render(request, "accounts/freelancer_dashboard.html", {
        "profile": profile,
        "applications": applications,
        "saved_jobs": saved_jobs,
        "interviews": interviews,
        "recommended_jobs": recommended_jobs,
        "skills": skills,
    })


# -----------------------------
# Recruiter Dashboard
# -----------------------------
@login_required
def recruiter_dashboard(request):
    if request.user.role != "recruiter":
        messages.error(request, "Access denied.")
        return redirect("home")

    my_jobs = (
        Job.objects.filter(posted_by=request.user)
        .prefetch_related("skills", "applications")
        .order_by("-created_at")
    )
    total_applications = JobApplication.objects.filter(job__posted_by=request.user).count()
    shortlisted_count = JobApplication.objects.filter(
        job__posted_by=request.user, status="shortlisted"
    ).count()
    interviews = (
        Interview.objects.filter(recruiter=request.user)
        .select_related("job", "freelancer__user")
        .order_by("date", "time")
    )

    return render(request, "accounts/recruiter_dashboard.html", {
        "my_jobs": my_jobs,
        "total_applications": total_applications,
        "shortlisted_count": shortlisted_count,
        "interviews": interviews,
    })


# -----------------------------
# Freelancer Profile (Edit)
# -----------------------------
@login_required
def edit_freelancer_profile(request):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can edit a freelancer profile.")
        return redirect("home")

    profile, _ = FreelancerProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = FreelancerProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect("freelancer_profile")
    else:
        form = FreelancerProfileForm(instance=profile)

    return render(request, "accounts/edit_freelancer_profile.html", {"form": form})
