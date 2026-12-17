from django import forms
from .models import Placement, Company, Report


ALLOWED_EXTENSIONS = ['pdf', 'jpg', 'jpeg', 'png']
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


class PlacementForm(forms.ModelForm):
    company_name = forms.CharField(
        max_length=200,
        label="Company Name",
        help_text="Enter the full name of the company",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Andela Nigeria'})
    )
    company_location = forms.CharField(
        max_length=200,
        required=False,
        label="Company Location",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Lagos, Nigeria'})
    )
    acceptance_letter = forms.FileField(
        required=False,
        label="Acceptance Letter",
        help_text="Upload PDF, JPG or PNG (Max 5MB)",
        widget=forms.ClearableFileInput(attrs={
            'class': 'form-control',
            'accept': '.pdf,.jpg,.jpeg,.png'
        })
    )

    class Meta:
        model = Placement
        fields = [
            'role', 'year', 'course', 'level', 'department',
            'allowance', 'how_secured', 'rating', 'experience_note',
            'acceptance_letter'
        ]
        widgets = {
            'role': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Software Developer Intern'}),
            'year': forms.NumberInput(attrs={'class': 'form-control', 'min': 2015, 'max': 2030}),
            'course': forms.TextInput(attrs={'class': 'form-control'}),
            'level': forms.Select(choices=[
                ('100', '100 Level'), ('200', '200 Level'),
                ('300', '300 Level'), ('400', '400 Level'), ('500', '500 Level')
            ], attrs={'class': 'form-select'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'allowance': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. ₦30,000 or Unpaid'}),
            'how_secured': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Personal contact, School referral, Online application'}),
            'rating': forms.Select(choices=[(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(1, 6)], attrs={'class': 'form-select'}),
            'experience_note': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Briefly describe your experience...'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.user:
            self.fields['course'].initial = getattr(self.user, 'course', '')
            self.fields['level'].initial = getattr(self.user, 'level', '')
            self.fields['department'].initial = getattr(self.user, 'department', '')

    def clean_acceptance_letter(self):
        file = self.cleaned_data.get('acceptance_letter')
        if file:
            ext = file.name.split('.')[-1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                raise forms.ValidationError("Only PDF, JPG, and PNG files are allowed.")
            if file.size > MAX_FILE_SIZE:
                raise forms.ValidationError("File size must not exceed 5MB.")
        return file

    def save(self, commit=True):
        company_name = self.cleaned_data['company_name'].strip()
        company_location = self.cleaned_data.get('company_location', '').strip()

        company = Company.objects.filter(name__iexact=company_name).first()
        if not company:
            company = Company.objects.create(name=company_name, location=company_location)
        elif company_location and not company.location:
            company.location = company_location
            company.save()

        placement = super().save(commit=False)
        placement.company = company
        placement.student = self.user
        placement.status = 'pending'
        if commit:
            placement.save()
        return placement


class ReviewForm(forms.Form):
    action = forms.ChoiceField(
        choices=[('confirm', 'Confirm'), ('reject', 'Reject')],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    comment = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        required=False,
        label="Coordinator Comment"
    )


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['reason']
        widgets = {
            'reason': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 3,
                'placeholder': 'Explain why this entry should be reviewed...'
            }),
        }


class SearchForm(forms.Form):
    q = forms.CharField(required=False, label="Search", widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Search company, role, course...'
    }))
    department = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Department'
    }))
    course = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'class': 'form-control', 'placeholder': 'Course'
    }))
    year = forms.IntegerField(required=False, widget=forms.NumberInput(attrs={
        'class': 'form-control', 'placeholder': 'Year'
    }))
    min_rating = forms.ChoiceField(
        required=False,
        choices=[('', 'Any Rating')] + [(str(i), f'{i}+ Stars') for i in range(1, 6)],
        widget=forms.Select(attrs={'class': 'form-select'})
    )