from django import forms
from .models import Job, JobApplication, CompanyProfile, Interview


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        exclude = ["posted_by", "created_at"]

        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Full Stack Developer"}),
            "company": forms.TextInput(attrs={"class": "form-control", "placeholder": "Company name"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. Remote or Bangalore"}),
            "salary": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "job_type": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Describe responsibilities, requirements, and perks...",
            }),
            "skills": forms.CheckboxSelectMultiple(),
            "last_date": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["skills"].required = False


class JobApplicationForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = []


class CompanyProfileForm(forms.ModelForm):
    class Meta:
        model = CompanyProfile
        fields = [
            "company_name",
            "website",
            "location",
            "description",
            "team_size",
        ]
        widgets = {
            "company_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Your company name"}),
            "website": forms.URLInput(attrs={"class": "form-control", "placeholder": "https://example.com"}),
            "location": forms.TextInput(attrs={"class": "form-control", "placeholder": "City, Country"}),
            "team_size": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g. 11-50"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Tell freelancers about your company..."}),
        }


class InterviewForm(forms.ModelForm):
    class Meta:
        model = Interview
        fields = [
            "date",
            "time",
            "mode",
            "meeting_link",
            "message",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "mode": forms.Select(attrs={"class": "form-select"}),
            "meeting_link": forms.URLInput(attrs={"class": "form-control", "placeholder": "https://meet.google.com/..."}),
            "message": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Optional instructions for the candidate"}),
        }
