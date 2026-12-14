import re

from django import forms
from django.contrib.auth import get_user_model

User = get_user_model()


class SignupForm(forms.ModelForm):
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput,
        help_text='At least 8 characters, with a letter and a number.',
    )
    confirm_password = forms.CharField(
        label='Confirm password',
        widget=forms.PasswordInput,
    )

    class Meta:
        model = User
        fields = ['full_name', 'email', 'city']
        labels = {
            'full_name': 'Full name',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={'autocomplete': 'name', 'maxlength': '100'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email', 'maxlength': '120'}),
            'city': forms.TextInput(attrs={'autocomplete': 'address-level2', 'maxlength': '80'}),
        }
        error_messages = {
            'full_name': {
                'max_length': 'Enter your full name (2 to 100 characters).',
            },
            'email': {
                'unique': 'That email is already registered. Try logging in.',
                'max_length': 'Enter a valid email address.',
            },
            'city': {
                'max_length': 'City must be 80 characters or fewer.',
            },
        }

    def clean_full_name(self):
        full_name = self.cleaned_data['full_name'].strip()
        if len(full_name) < 2 or len(full_name) > 100:
            raise forms.ValidationError('Enter your full name (2 to 100 characters).')
        return full_name

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()

    def clean_city(self):
        city = self.cleaned_data['city'].strip()
        if len(city) > 80:
            raise forms.ValidationError('City must be 80 characters or fewer.')
        return city

    def clean_password(self):
        password = self.cleaned_data['password']

        if len(password) < 8:
            raise forms.ValidationError('Password must be at least 8 characters.')
        if len(password.encode('utf-8')) > 72:
            raise forms.ValidationError('Password can be at most 72 characters.')
        if not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
            raise forms.ValidationError('Password must contain at least one letter and one number.')

        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password', self.data.get('password', ''))
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Passwords do not match.')

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])

        if commit:
            user.save()

        return user