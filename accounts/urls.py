from django.urls import path
from .views import (
    home,
    freelancer_signup,
    recruiter_signup,
    login_user,
    logout_user,
    freelancer_dashboard,
    recruiter_dashboard,
    edit_freelancer_profile,
)
from profiles.views import (
    freelancer_profile,
    add_project,
    edit_project,
    delete_project,
)

urlpatterns = [
    # Home
    path("", home, name="accounts_home"),

    # Auth & Signup
    path("signup/freelancer/", freelancer_signup, name="freelancer_signup"),
    path("signup/recruiter/", recruiter_signup, name="recruiter_signup"),
    path("login/", login_user, name="login"),
    path("logout/", logout_user, name="logout"),

    # Dashboards
    path("dashboard/freelancer/", freelancer_dashboard, name="freelancer_dashboard"),
    path("dashboard/recruiter/", recruiter_dashboard, name="recruiter_dashboard"),

    # Freelancer Profile
    path("freelancer/profile/", freelancer_profile, name="accounts_freelancer_profile"),
    path("freelancer/profile/edit/", edit_freelancer_profile, name="edit_freelancer_profile"),

    # Portfolio Management (delegated to profiles views for consistent ownership checks)
    path("freelancer/portfolio/", freelancer_profile, name="portfolio_view"),
    path("freelancer/portfolio/add/", add_project, name="accounts_add_project"),
    path("freelancer/portfolio/edit/<int:project_id>/", edit_project, name="accounts_edit_project"),
    path("freelancer/portfolio/delete/<int:project_id>/", delete_project, name="accounts_delete_project"),
]
