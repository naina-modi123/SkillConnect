from django.urls import path
from .views import (
    freelancer_profile,
    edit_profile,
    add_project,
    edit_project,
    delete_project,
    add_skill,
    remove_skill,
    search_page,
    view_applicant_profile,
)

urlpatterns = [
    path("freelancer/", freelancer_profile, name="freelancer_profile"),
    path("edit/", edit_profile, name="edit_profile"),

    # Skill management
    path("skill/add/", add_skill, name="add_skill"),
    path("skill/remove/<int:skill_entry_id>/", remove_skill, name="remove_skill"),

    # Project CRUD
    path("project/add/", add_project, name="add_project"),
    path("project/edit/<int:project_id>/", edit_project, name="edit_project"),
    path("project/delete/<int:project_id>/", delete_project, name="delete_project"),

    # Search
    path("search/", search_page, name="search_page"),

    # Public / Recruiter Applicant Profile
    path("view/<int:user_id>/", view_applicant_profile, name="view_applicant_profile"),
]
