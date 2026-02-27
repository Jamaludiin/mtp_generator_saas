"""
Forms for Generator app.
"""
from django import forms


class MTPGeneratorForm(forms.Form):
    """Form for MTP generation."""
    
    cis_file = forms.FileField(
        label='Course Information Sheet (CIS)',
        help_text='Upload .docx, .md, or .txt file',
        required=True,
        widget=forms.FileInput(attrs={
            'accept': '.docx,.md,.txt',
            'class': 'file-input'
        })
    )
    
    sow_file = forms.FileField(
        label='Scheme of Work (SOW)',
        help_text='Optional - Upload .docx, .md, or .txt file. If not provided, weekly plan will be extracted from CIS.',
        required=False,
        widget=forms.FileInput(attrs={
            'accept': '.docx,.md,.txt',
            'class': 'file-input'
        })
    )
    
    lecturer = forms.CharField(
        label='Lecturer Name',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., Dr. John Smith',
            'class': 'input'
        })
    )
    
    programme_manager = forms.CharField(
        label='Programme Manager',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., Prof. Jane Doe',
            'class': 'input'
        })
    )
    
    hod = forms.CharField(
        label='Head of Department',
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., Dr. Bob Wilson',
            'class': 'input'
        })
    )
    
    venue = forms.CharField(
        label='Venue',
        max_length=100,
        initial='A0712 / A0713',
        required=False,
        widget=forms.TextInput(attrs={'class': 'input'})
    )
    
    total_students = forms.CharField(
        label='Total Students',
        max_length=10,
        initial='20',
        required=False,
        widget=forms.TextInput(attrs={'class': 'input'})
    )
    
    lecture_time = forms.CharField(
        label='Lecture Time',
        max_length=50,
        initial='2:00pm - 3:00pm',
        required=False,
        widget=forms.TextInput(attrs={'class': 'input'})
    )
    
    lab_time = forms.CharField(
        label='Lab Time',
        max_length=50,
        initial='2:30pm - 5:30pm',
        required=False,
        widget=forms.TextInput(attrs={'class': 'input'})
    )
    
    def clean_cis_file(self):
        file = self.cleaned_data.get('cis_file')
        if file:
            ext = file.name.split('.')[-1].lower()
            if ext not in ['docx', 'md', 'txt']:
                raise forms.ValidationError('Only .docx, .md, and .txt files are allowed.')
            if file.size > 10 * 1024 * 1024:  # 10MB limit
                raise forms.ValidationError('File size must be under 10MB.')
        return file
    
    def clean_sow_file(self):
        file = self.cleaned_data.get('sow_file')
        if file:
            ext = file.name.split('.')[-1].lower()
            if ext not in ['docx', 'md', 'txt']:
                raise forms.ValidationError('Only .docx, .md, and .txt files are allowed.')
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError('File size must be under 10MB.')
        return file


class SOWGeneratorForm(forms.Form):
    """Form for SOW generation."""
    
    cis_file = forms.FileField(
        label='Course Information Sheet (CIS)',
        help_text='Upload .docx, .md, or .txt file',
        required=True,
        widget=forms.FileInput(attrs={
            'accept': '.docx,.md,.txt',
            'class': 'file-input'
        })
    )
    
    semester = forms.CharField(
        label='Semester',
        max_length=50,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'e.g., September 2024',
            'class': 'input'
        })
    )
    
    faculty = forms.CharField(
        label='Faculty',
        max_length=100,
        initial='FISE',
        required=False,
        widget=forms.TextInput(attrs={'class': 'input'})
    )
    
    department = forms.CharField(
        label='Department',
        max_length=255,
        initial='Information Sciences & Computing',
        required=False,
        widget=forms.TextInput(attrs={'class': 'input'})
    )
    
    def clean_cis_file(self):
        file = self.cleaned_data.get('cis_file')
        if file:
            ext = file.name.split('.')[-1].lower()
            if ext not in ['docx', 'md', 'txt']:
                raise forms.ValidationError('Only .docx, .md, and .txt files are allowed.')
            if file.size > 10 * 1024 * 1024:
                raise forms.ValidationError('File size must be under 10MB.')
        return file
