from .models import Job, JobApplication
from accounts.models import FreelancerProfile


def get_recommended_jobs_for_user(user, limit=6):
    """
    Skill-based job recommender:
    - Reads the freelancer's Skill IDs from FreelancerSkill
    - Scores open jobs by overlapping required skills
    - Excludes jobs already applied to or posted by the user
    - Falls back to recent open jobs if the freelancer has no skills yet
    """
    profile = FreelancerProfile.objects.filter(user=user).first()
    if not profile:
        return list(Job.objects.exclude(posted_by=user).order_by("-created_at")[:limit])

    user_skill_ids = set(
        profile.freelancer_skills.values_list("skill_id", flat=True)
    )

    applied_ids = set(
        JobApplication.objects.filter(applicant=profile).values_list("job_id", flat=True)
    )

    jobs = (
        Job.objects.exclude(posted_by=user)
        .exclude(id__in=applied_ids)
        .prefetch_related("skills")
        .order_by("-created_at")
    )

    if not user_skill_ids:
        return list(jobs[:limit])

    scored = []
    for job in jobs:
        job_skill_ids = {s.id for s in job.skills.all()}
        overlap = len(user_skill_ids & job_skill_ids)
        if overlap > 0:
            match_pct = int(round((overlap / len(job_skill_ids)) * 100)) if job_skill_ids else 0
            job.match_score = match_pct
            job.matched_skills_count = overlap
            scored.append((overlap, match_pct, job.created_at.timestamp(), job))

    scored.sort(key=lambda item: (-item[0], -item[1], -item[2]))
    return [item[3] for item in scored[:limit]]
