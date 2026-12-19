from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from accounts.models import CustomUser, FreelancerProfile, FreelancerSkill, Skill
from accounts.forms import FreelancerSkillForm
from jobs.models import Job
from .models import PortfolioProject
from .forms import PortfolioProjectForm


# ---------------------------------------------------------
# VIEW FREELANCER PROFILE
# ---------------------------------------------------------
@login_required
def freelancer_profile(request):
    profile, _ = FreelancerProfile.objects.get_or_create(user=request.user)
    projects = profile.projects.all().order_by("-created_at")
    skills = profile.freelancer_skills.select_related("skill").all()
    skill_form = FreelancerSkillForm()

    return render(request, "profiles/profile.html", {
        "profile": profile,
        "projects": projects,
        "skills": skills,
        "skill_form": skill_form,
    })


# ---------------------------------------------------------
# ADD / REMOVE SKILL
# ---------------------------------------------------------
@login_required
def add_skill(request):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can add skills.")
        return redirect("home")

    profile, _ = FreelancerProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        custom_name = request.POST.get("custom_skill", "").strip()
        skill_id = request.POST.get("skill", "").strip()

        skill = None
        if custom_name:
            skill, _ = Skill.objects.get_or_create(name=custom_name)
        elif skill_id:
            skill = Skill.objects.filter(id=skill_id).first()

        if skill:
            _, created = FreelancerSkill.objects.get_or_create(
                freelancer=profile,
                skill=skill,
            )
            if created:
                messages.success(request, f"Added skill: {skill.name}")
            else:
                messages.info(request, f"{skill.name} is already on your profile.")
        else:
            messages.warning(request, "Please select a skill or enter a new skill name.")

    return redirect("freelancer_profile")


@login_required
def remove_skill(request, skill_entry_id):
    skill_entry = get_object_or_404(
        FreelancerSkill,
        id=skill_entry_id,
        freelancer__user=request.user,
    )
    name = skill_entry.skill.name
    skill_entry.delete()
    messages.info(request, f"Removed skill: {name}")
    return redirect("freelancer_profile")


# ---------------------------------------------------------
# EDIT FREELANCER PROFILE
# ---------------------------------------------------------
@login_required
def edit_profile(request):
    if request.user.role == "freelancer":
        return redirect("edit_freelancer_profile")

    messages.error(request, "Access denied.")
    return redirect("home")


# ---------------------------------------------------------
# ADD A PORTFOLIO PROJECT
# ---------------------------------------------------------
@login_required
def add_project(request):
    if request.user.role != "freelancer":
        messages.error(request, "Only freelancers can add portfolio projects.")
        return redirect("home")

    profile, _ = FreelancerProfile.objects.get_or_create(user=request.user)

    if request.method == "POST":
        form = PortfolioProjectForm(request.POST, request.FILES)
        if form.is_valid():
            project = form.save(commit=False)
            project.profile = profile
            project.save()
            messages.success(request, "Project added successfully!")
            return redirect("freelancer_profile")
    else:
        form = PortfolioProjectForm()

    return render(request, "profiles/add_project.html", {"form": form})


# ---------------------------------------------------------
# EDIT A PORTFOLIO PROJECT
# ---------------------------------------------------------
@login_required
def edit_project(request, project_id):
    project = get_object_or_404(
        PortfolioProject, id=project_id, profile__user=request.user
    )

    if request.method == "POST":
        form = PortfolioProjectForm(request.POST, request.FILES, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, "Project updated successfully!")
            return redirect("freelancer_profile")
    else:
        form = PortfolioProjectForm(instance=project)

    return render(request, "profiles/edit_project.html", {"form": form, "project": project})


# ---------------------------------------------------------
# DELETE A PORTFOLIO PROJECT
# ---------------------------------------------------------
@login_required
def delete_project(request, project_id):
    project = get_object_or_404(
        PortfolioProject, id=project_id, profile__user=request.user
    )
    project.delete()
    messages.success(request, "Project deleted successfully!")
    return redirect("freelancer_profile")


# ---------------------------------------------------------
# UNIVERSAL SEARCH PAGE (Jobs & Freelancers)
# ---------------------------------------------------------
def search_page(request):
    query = request.GET.get("q", "").strip()
    jobs = []
    freelancers = []

    if query:
        jobs = (
            Job.objects.prefetch_related("skills")
            .filter(
                Q(title__icontains=query)
                | Q(company__icontains=query)
                | Q(location__icontains=query)
                | Q(description__icontains=query)
                | Q(skills__name__icontains=query)
            )
            .distinct()
            .order_by("-created_at")
        )

        freelancers = (
            FreelancerProfile.objects.select_related("user")
            .prefetch_related("freelancer_skills__skill")
            .filter(
                Q(user__username__icontains=query)
                | Q(user__first_name__icontains=query)
                | Q(user__last_name__icontains=query)
                | Q(bio__icontains=query)
                | Q(location__icontains=query)
                | Q(freelancer_skills__skill__name__icontains=query)
            )
            .distinct()
        )

    return render(request, "profiles/search_results.html", {
        "query": query,
        "jobs": jobs,
        "freelancers": freelancers,
    })


# ---------------------------------------------------------
# VIEW APPLICANT PROFILE
# ---------------------------------------------------------
@login_required
def view_applicant_profile(request, user_id):
    if request.user.role != "recruiter" and request.user.id != user_id:
        messages.error(request, "Access denied.")
        return redirect("home")

    target_user = get_object_or_404(CustomUser, id=user_id, role="freelancer")
    profile = get_object_or_404(FreelancerProfile, user=target_user)
    projects = profile.projects.all().order_by("-created_at")
    skills = profile.freelancer_skills.select_related("skill").all()

    return render(request, "profiles/view_applicant_profile.html", {
        "profile": profile,
        "projects": projects,
        "skills": skills,
    })
