from django import forms
from .models import PortfolioProject
from accounts.models import FreelancerProfile


class PortfolioProjectForm(forms.ModelForm):
    class Meta:
        model = PortfolioProject
        fields = ["title", "description", "project_link", "image"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Project title"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "What did you build and what technologies did you use?"}),
            "project_link": forms.URLInput(attrs={"class": "form-control", "placeholder": "https://github.com/username/project"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class FreelancerProfileForm(forms.ModelForm):
    class Meta:
        model = FreelancerProfile
        fields = ["bio", "portfolio"]
        widgets = {
            "bio": forms.Textarea(attrs={"class": "form-control", "rows": 4}),
            "portfolio": forms.URLInput(attrs={"class": "form-control"}),
        }
