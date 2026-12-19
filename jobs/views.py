from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.db.utils import OperationalError
from django.urls import reverse

from accounts.models import FreelancerProfile
from notify.utils import create_notification
from .models import Job, JobApplication, SavedJob, CompanyProfile, Interview
from .forms import JobForm, CompanyProfileForm, InterviewForm
from .utils import get_recommended_jobs_for_user


# ---------------------------------------------------------
# POST JOB (Recruiter)
# ---------------------------------------------------------
@login_required
def post_job(request):
    if request.user.role != "recruiter":
        messages.error(request, "Only recruiters can post jobs.")
        return redirect("job_list")

    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.posted_by = request.user
            job.save()
            form.save_m2m()
            messages.success(request, "Job posted successfully!")
            return redirect("job_detail", job_id=job.id)
    else:
        form = JobForm()

    return render(request, "jobs/post_job.html", {"form": form})


# ---------------------------------------------------------
# JOB LIST (With Search & Filters)
# ---------------------------------------------------------
def job_list(request):
    q = request.GET.get("q", "").strip()
    location = request.GET.get("location", "").strip()
    job_type = request.GET.get("job_type", "").strip()
    min_salary = request.GET.get("min_salary", "").strip()

    try:
        jobs = Job.objects.prefetch_related("skills").all().order_by("-created_at")

        if q:
            jobs = jobs.filter(
                Q(title__icontains=q)
                | Q(company__icontains=q)
                | Q(location__icontains=q)
                | Q(description__icontains=q)
                | Q(skills__name__icontains=q)
            ).distinct()

        if location:
            jobs = jobs.filter(location__icontains=location)

        if job_type:
            jobs = jobs.filter(job_type=job_type)

        if min_salary:
            try:
                jobs = jobs.filter(salary__gte=int(min_salary))
            except ValueError:
                pass
    except OperationalError:
        jobs = []

    paginator = Paginator(jobs, 9)
    page_number = request.GET.get("page")
    jobs_page = paginator.get_page(page_number)

    return render(request, "jobs/job_list.html", {
        "jobs": jobs_page,
        "q": q,
        "selected_location": location,
        "selected_job_type": job_type,
        "min_salary": min_salary,
    })


# ---------------------------------------------------------
# JOB DETAIL
# ---------------------------------------------------------
def job_detail(request, job_id):
    job = get_object_or_404(Job.objects.prefetch_related("skills"), id=job_id)
    saved = False
    already_applied = False
    application = None

    if request.user.is_authenticated and request.user.role == "freelancer":
        freelancer = FreelancerProfile.objects.filter(user=request.user).first()
        if freelancer:
            saved = SavedJob.objects.filter(job=job, freelancer=freelancer).exists()
            application = JobApplication.objects.filter(job=job, applicant=freelancer).first()
            already_applied = application is not None

    return render(request, "jobs/job_detail.html", {
        "job": job,
        "saved": saved,
        "already_applied": already_applied,
        "application": application,
    })


# ---------------------------------------------------------
# APPLY FOR JOB (Freelancer)
# ---------------------------------------------------------
@login_required
def apply_job(request, job_id):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can apply.")
        return redirect("job_detail", job_id=job_id)

    job = get_object_or_404(Job, id=job_id)
    freelancer, _ = FreelancerProfile.objects.get_or_create(user=request.user)

    if JobApplication.objects.filter(job=job, applicant=freelancer).exists():
        messages.warning(request, "You already applied for this job.")
        return redirect("job_detail", job_id=job.id)

    JobApplication.objects.create(job=job, applicant=freelancer)
    create_notification(
        job.posted_by,
        f"{request.user.username} applied for '{job.title}'",
        url=reverse("manage_applicants", args=[job.id]),
    )
    messages.success(request, "Application submitted successfully.")
    return redirect("freelancer_applications")


# ---------------------------------------------------------
# MANAGE APPLICANTS (Recruiter)
# ---------------------------------------------------------
@login_required
def manage_applicants(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    if request.user != job.posted_by:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    applications = (
        JobApplication.objects.filter(job=job)
        .select_related("applicant__user")
        .prefetch_related("applicant__freelancer_skills__skill")
        .order_by("-applied_at")
    )

    return render(request, "jobs/manage_applicants.html", {
        "job": job,
        "applications": applications,
        "applicants": applications,
    })


# ---------------------------------------------------------
# SHORTLIST / ACCEPT / REJECT APPLICATION
# ---------------------------------------------------------
@login_required
def shortlist_application(request, application_id):
    application = get_object_or_404(JobApplication, id=application_id)

    if request.user != application.job.posted_by:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    application.status = "shortlisted"
    application.save()
    create_notification(
        application.applicant.user,
        f"You were shortlisted for '{application.job.title}'!",
        url=reverse("freelancer_applications"),
    )
    messages.success(request, "Application shortlisted.")
    return redirect("manage_applicants", job_id=application.job.id)


@login_required
def accept_application(request, application_id):
    application = get_object_or_404(JobApplication, id=application_id)

    if request.user != application.job.posted_by:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    application.status = "accepted"
    application.save()
    create_notification(
        application.applicant.user,
        f"Your application for '{application.job.title}' was accepted!",
        url=reverse("freelancer_applications"),
    )
    messages.success(request, "Application accepted.")
    return redirect("manage_applicants", job_id=application.job.id)


@login_required
def reject_application(request, application_id):
    application = get_object_or_404(JobApplication, id=application_id)

    if request.user != application.job.posted_by:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    application.status = "rejected"
    application.save()
    create_notification(
        application.applicant.user,
        f"Your application for '{application.job.title}' was rejected.",
        url=reverse("freelancer_applications"),
    )
    messages.info(request, "Application rejected.")
    return redirect("manage_applicants", job_id=application.job.id)


# ---------------------------------------------------------
# FREELANCER APPLICATIONS
# ---------------------------------------------------------
@login_required
def freelancer_applications(request):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can view job applications.")
        return redirect("home")

    freelancer, _ = FreelancerProfile.objects.get_or_create(user=request.user)
    applications = (
        JobApplication.objects.filter(applicant=freelancer)
        .select_related("job")
        .order_by("-applied_at")
    )
    return render(request, "jobs/freelancer_applications.html", {
        "applications": applications,
    })


# ---------------------------------------------------------
# SAVE JOBS
# ---------------------------------------------------------
@login_required
def save_job(request, job_id):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can save jobs.")
        return redirect("job_detail", job_id=job_id)

    job = get_object_or_404(Job, id=job_id)
    freelancer, _ = FreelancerProfile.objects.get_or_create(user=request.user)
    SavedJob.objects.get_or_create(job=job, freelancer=freelancer)

    messages.success(request, "Job saved!")
    return redirect("job_detail", job_id=job_id)


@login_required
def saved_jobs(request):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can view saved jobs.")
        return redirect("home")

    freelancer, _ = FreelancerProfile.objects.get_or_create(user=request.user)
    saved = SavedJob.objects.filter(freelancer=freelancer).select_related("job").order_by("-saved_at")
    return render(request, "jobs/saved_jobs.html", {"saved_jobs": saved})


@login_required
def remove_saved_job(request, job_id):
    if request.user.role != "freelancer":
        return redirect("job_list")

    job = get_object_or_404(Job, id=job_id)
    freelancer, _ = FreelancerProfile.objects.get_or_create(user=request.user)
    SavedJob.objects.filter(job=job, freelancer=freelancer).delete()

    messages.info(request, "Job removed from saved jobs.")
    next_page = request.GET.get("next")
    if next_page == "detail":
        return redirect("job_detail", job_id=job_id)
    return redirect("saved_jobs")


# ---------------------------------------------------------
# COMPANY PROFILE (Recruiter)
# ---------------------------------------------------------
@login_required
def company_profile(request):
    if request.user.role != "recruiter":
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    company, _ = CompanyProfile.objects.get_or_create(
        user=request.user,
        defaults={"company_name": f"{request.user.username}'s Company"},
    )
    return render(request, "jobs/company_profile.html", {
        "company": company,
        "profile": company,
    })


@login_required
def edit_company_profile(request):
    if request.user.role != "recruiter":
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    company, _ = CompanyProfile.objects.get_or_create(
        user=request.user,
        defaults={"company_name": f"{request.user.username}'s Company"},
    )

    if request.method == "POST":
        form = CompanyProfileForm(request.POST, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, "Company profile updated!")
            return redirect("company_profile")
    else:
        form = CompanyProfileForm(instance=company)

    return render(request, "jobs/edit_company_profile.html", {"form": form})


# ---------------------------------------------------------
# EDIT JOB (Recruiter)
# ---------------------------------------------------------
@login_required
def edit_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    if request.user != job.posted_by:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            messages.success(request, "Job updated successfully.")
            return redirect("job_detail", job_id=job.id)
    else:
        form = JobForm(instance=job)

    return render(request, "jobs/edit_job.html", {"form": form, "job": job})


# ---------------------------------------------------------
# DELETE JOB (Recruiter)
# ---------------------------------------------------------
@login_required
def delete_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    if request.user != job.posted_by:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    if request.method == "POST":
        job.delete()
        messages.success(request, "Job deleted successfully.")
        return redirect("recruiter_dashboard")

    return render(request, "jobs/delete_job.html", {"job": job})


# ---------------------------------------------------------
# FREELANCER DASHBOARD (Jobs View)
# ---------------------------------------------------------
@login_required
def freelancer_dashboard(request):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can access this page.")
        return redirect("job_list")

    freelancer, _ = FreelancerProfile.objects.get_or_create(user=request.user)
    applications = JobApplication.objects.filter(applicant=freelancer).select_related("job").order_by("-applied_at")
    saved = SavedJob.objects.filter(freelancer=freelancer).select_related("job").order_by("-saved_at")
    recommended_jobs = get_recommended_jobs_for_user(request.user, limit=6)

    return render(request, "jobs/freelancer_dashboard.html", {
        "profile": freelancer,
        "applications": applications,
        "saved_jobs": saved,
        "recommended_jobs": recommended_jobs,
    })


# ---------------------------------------------------------
# RECRUITER DASHBOARD (Jobs View)
# ---------------------------------------------------------
@login_required
def recruiter_dashboard(request):
    if request.user.role != "recruiter":
        messages.error(request, "Only recruiters can access this page.")
        return redirect("job_list")

    jobs = Job.objects.filter(posted_by=request.user).order_by("-created_at")
    applications = (
        JobApplication.objects.filter(job__posted_by=request.user)
        .select_related("job", "applicant__user")
        .order_by("-applied_at")
    )

    return render(request, "jobs/recruiter_dashboard.html", {
        "jobs": jobs,
        "applications": applications,
        "applicants": applications,
    })


# ---------------------------------------------------------
# SCHEDULE INTERVIEW (Recruiter)
# ---------------------------------------------------------
@login_required
def schedule_interview(request, application_id):
    application = get_object_or_404(
        JobApplication.objects.select_related("job", "applicant__user"),
        id=application_id,
    )

    if request.user != application.job.posted_by:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    if request.method == "POST":
        form = InterviewForm(request.POST)
        if form.is_valid():
            interview = form.save(commit=False)
            interview.job = application.job
            interview.recruiter = request.user
            interview.freelancer = application.applicant
            interview.save()

            if application.status == "applied":
                application.status = "shortlisted"
                application.save()

            create_notification(
                application.applicant.user,
                f"Interview scheduled for '{application.job.title}' on {interview.date} at {interview.time}.",
                url=reverse("my_interviews"),
            )
            messages.success(request, "Interview scheduled successfully.")
            return redirect("manage_applicants", job_id=application.job.id)
    else:
        form = InterviewForm()

    return render(request, "jobs/schedule_interview.html", {
        "application": application,
        "form": form,
    })


# ---------------------------------------------------------
# MY INTERVIEWS (Freelancer)
# ---------------------------------------------------------
@login_required
def my_interviews(request):
    if request.user.role == "recruiter":
        interviews = (
            Interview.objects.filter(recruiter=request.user)
            .select_related("job", "freelancer__user")
            .order_by("date", "time")
        )
    else:
        freelancer, _ = FreelancerProfile.objects.get_or_create(user=request.user)
        interviews = (
            Interview.objects.filter(freelancer=freelancer)
            .select_related("job", "recruiter")
            .order_by("date", "time")
        )

    return render(request, "jobs/my_interviews.html", {
        "interviews": interviews,
    })


# ---------------------------------------------------------
# CANCEL INTERVIEW (Recruiter)
# ---------------------------------------------------------
@login_required
def cancel_interview(request, interview_id):
    interview = get_object_or_404(Interview.objects.select_related("job", "freelancer__user"), id=interview_id)

    if request.user != interview.recruiter:
        messages.error(request, "Not allowed.")
        return redirect("job_list")

    interview.status = "cancelled"
    interview.save()
    create_notification(
        interview.freelancer.user,
        f"Your interview for '{interview.job.title}' on {interview.date} was cancelled.",
        url=reverse("my_interviews"),
    )
    messages.info(request, "Interview cancelled.")
    return redirect("recruiter_dashboard")
