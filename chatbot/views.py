import json
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse

from accounts.models import FreelancerProfile
from jobs.models import Job


def _build_platform_context(user):
    jobs = (
        Job.objects.prefetch_related("skills")
        .order_by("-created_at")[:10]
    )
    job_lines = []
    for j in jobs:
        skill_names = ", ".join(s.name for s in j.skills.all()) or "Not specified"
        job_lines.append(
            f"- {j.title} at {j.company} ({j.location}, {j.get_job_type_display()}, "
            f"Salary: Rs.{j.salary}, Skills: {skill_names})"
        )
    jobs_summary = "\n".join(job_lines) if job_lines else "No jobs currently listed."

    user_context = f"User: {user.username}, Role: {user.role}."
    if user.role == "freelancer":
        profile = FreelancerProfile.objects.filter(user=user).first()
        if profile:
            user_skills = ", ".join(
                fs.skill.name for fs in profile.freelancer_skills.select_related("skill").all()
            )
            user_context += f" Skills: {user_skills or 'none added yet'}."
            if profile.experience_level:
                user_context += f" Experience: {profile.experience_level}."

    return (
        "You are SkillConnect AI, a concise, friendly assistant for the SkillConnect "
        "freelance hiring and skill-matching web platform. Answer concisely (under 150 words).\n"
        f"{user_context}\n"
        f"Recent open jobs on SkillConnect:\n{jobs_summary}\n"
    )


def _fallback_reply(user, user_message):
    msg = user_message.lower()
    if any(word in msg for word in ("job", "opening", "role", "hiring", "work")):
        jobs = Job.objects.order_by("-created_at")[:5]
        if jobs:
            listing = "\n".join(
                f"• {j.title} at {j.company} ({j.location}, ₹{j.salary})"
                for j in jobs
            )
            return f"Here are the latest open jobs on SkillConnect:\n{listing}\n\nVisit Browse Jobs to filter and apply!"
        return "There are no open jobs listed right now. Check back soon!"

    if "skill" in msg or "match" in msg:
        return (
            "To get better job matches on SkillConnect, open My Profile and add your "
            "key skills. Your Freelancer Dashboard will automatically rank jobs by matching skills."
        )

    if "interview" in msg:
        return (
            "Recruiters can schedule online or offline interviews directly from Manage Applicants. "
            "You can track all scheduled interviews in the Interviews tab."
        )

    if "profile" in msg or "portfolio" in msg:
        return (
            "You can update your bio, hourly rate, availability, skills, and portfolio projects "
            "from My Profile in the navigation bar."
        )

    if "hi" in msg or "hello" in msg or "hey" in msg:
        return (
            f"Hello {user.username}! I'm SkillConnect AI. Ask me about open jobs, "
            "adding skills, improving proposals, or interview preparation."
        )

    return (
        "I'm SkillConnect AI. I can help you explore open jobs, match your skills, "
        "polish your profile/portfolio, or prepare for interviews. What would you like to know?"
    )


@login_required
def chat_api(request):
    if request.method != "POST":
        return JsonResponse({"reply": "Invalid request method."}, status=400)

    try:
        data = json.loads(request.body)
        user_message = str(data.get("message", "")).strip()
    except Exception:
        return JsonResponse({"reply": "Invalid JSON data."}, status=400)

    if not user_message:
        return JsonResponse({"reply": "Please type a message."})

    api_key = getattr(settings, "GEMINI_API_KEY", None)
    if api_key:
        try:
            from google import genai

            client = genai.Client(api_key=api_key)
            prompt = f"{_build_platform_context(request.user)}\nUser question: {user_message}"
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            reply_text = (getattr(response, "text", "") or "").strip()
            if reply_text:
                return JsonResponse({"reply": reply_text})
        except Exception:
            pass

    return JsonResponse({"reply": _fallback_reply(request.user, user_message)})
