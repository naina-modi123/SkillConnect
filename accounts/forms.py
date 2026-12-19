from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, FreelancerProfile, Skill


class FreelancerSignUpForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ["username", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "freelancer"
        if commit:
            user.save()
            FreelancerProfile.objects.get_or_create(user=user)
        return user


class RecruiterSignUpForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ["username", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "recruiter"
        if commit:
            user.save()
        return user


class FreelancerProfileForm(forms.ModelForm):
    class Meta:
        model = FreelancerProfile
        fields = [
            "bio",
            "location",
            "experience_level",
            "years_of_experience",
            "hourly_rate",
            "availability",
            "portfolio",
        ]

        widgets = {
            "bio": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Tell us about yourself",
            }),
            "location": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "City, Country",
            }),
            "experience_level": forms.Select(attrs={
                "class": "form-select",
            }),
            "years_of_experience": forms.NumberInput(attrs={
                "class": "form-control",
                "min": 0,
            }),
            "hourly_rate": forms.NumberInput(attrs={
                "class": "form-control",
                "min": 0,
            }),
            "availability": forms.Select(attrs={
                "class": "form-select",
            }),
            "portfolio": forms.URLInput(attrs={
                "class": "form-control",
                "placeholder": "https://your-portfolio.com",
            }),
        }


class FreelancerSkillForm(forms.Form):
    skill = forms.ModelChoiceField(
        queryset=Skill.objects.all().order_by("name"),
        empty_label="Select Skill",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
