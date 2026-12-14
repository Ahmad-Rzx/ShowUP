from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.utils import timezone

from .models import Event


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = [
            'title',
            'category',
            'capacity',
            'event_mode',
            'venue_name',
            'city',
            'address',
            'online_link',
            'start_datetime',
            'end_datetime',
            'description',
        ]
        labels = {
            'event_mode': 'How will people attend?',
            'venue_name': 'Venue name',
            'start_datetime': 'Starts',
            'end_datetime': 'Ends',
        }
        help_texts = {
            'capacity': 'Leave empty for unlimited seats.',
            'online_link': 'Only the host and confirmed attendees can see this link.',
            'description': 'What will happen, who it is for and what to bring.',
        }
        error_messages = {
            'title': {
                'required': 'Use a title between 3 and 150 characters.',
                'max_length': 'Use a title between 3 and 150 characters.',
            },
            'description': {
                'required': 'Use a description between 10 and 5000 characters.',
                'max_length': 'Use a description between 10 and 5000 characters.',
            },
            'start_datetime': {
                'required': 'Enter a valid start date and time.',
                'invalid': 'Enter a valid start date and time.',
            },
            'end_datetime': {
                'required': 'Enter a valid end date and time.',
                'invalid': 'Enter a valid end date and time.',
            },
            'venue_name': {
                'max_length': 'Enter a venue name (2 to 150 characters).',
            },
            'address': {
                'max_length': 'Enter an address (5 to 255 characters).',
            },
            'city': {
                'max_length': 'City must be 80 characters or fewer.',
            },
            'online_link': {
                'max_length': 'Enter a meeting link (10 to 500 characters).',
            },
            'category': {
                'required': 'Choose a category.',
                'invalid_choice': 'Choose a category.',
            },
            'event_mode': {
                'required': 'Choose in person or online.',
                'invalid_choice': 'Choose in person or online.',
            },
        }
        widgets = {
            'title': forms.TextInput(attrs={'maxlength': '150', 'autocomplete': 'off'}),
            'event_mode': forms.RadioSelect,
            'capacity': forms.NumberInput(attrs={
                'min': '1',
                'max': '100000',
                'step': '1',
                'inputmode': 'numeric',
            }),
            'venue_name': forms.TextInput(attrs={
                'maxlength': '150',
                'autocomplete': 'organization',
            }),
            'city': forms.TextInput(attrs={
                'maxlength': '80',
                'autocomplete': 'address-level2',
            }),
            'address': forms.TextInput(attrs={
                'maxlength': '255',
                'autocomplete': 'street-address',
            }),
            'online_link': forms.URLInput(attrs={
                'maxlength': '500',
                'placeholder': 'https://',
            }),
            'start_datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'end_datetime': forms.DateTimeInput(
                attrs={'type': 'datetime-local'},
                format='%Y-%m-%dT%H:%M',
            ),
            'description': forms.Textarea(attrs={'rows': 8, 'maxlength': '5000'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].empty_label = 'Choose a category'
        self.fields['start_datetime'].input_formats = ['%Y-%m-%dT%H:%M']
        self.fields['end_datetime'].input_formats = ['%Y-%m-%dT%H:%M']

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 3 or len(title) > 150:
            raise forms.ValidationError('Use a title between 3 and 150 characters.')
        return title

    def clean_description(self):
        description = self.cleaned_data['description'].strip()
        if len(description) < 10 or len(description) > 5000:
            raise forms.ValidationError('Use a description between 10 and 5000 characters.')
        return description

    def clean_capacity(self):
        capacity = self.cleaned_data['capacity']
        if capacity is not None and (capacity < 1 or capacity > 100000):
            raise forms.ValidationError('Capacity must be a whole number between 1 and 100000.')
        return capacity

    def clean(self):
        cleaned_data = super().clean()
        mode = cleaned_data.get('event_mode')
        start = cleaned_data.get('start_datetime')
        end = cleaned_data.get('end_datetime')

        if start and end and end <= start:
            self.add_error('end_datetime', 'The end time must be after the start time.')

        if self.instance.pk is None and start and start <= timezone.now():
            self.add_error('start_datetime', 'The start time must be in the future.')

        if mode == Event.MODE_PHYSICAL:
            venue_name = cleaned_data.get('venue_name', '').strip()
            address = cleaned_data.get('address', '').strip()
            city = cleaned_data.get('city', '').strip()

            if len(venue_name) < 2 or len(venue_name) > 150:
                self.add_error('venue_name', 'Enter a venue name (2 to 150 characters).')
            if len(address) < 5 or len(address) > 255:
                self.add_error('address', 'Enter an address (5 to 255 characters).')
            if len(city) > 80:
                self.add_error('city', 'City must be 80 characters or fewer.')
        elif mode == Event.MODE_ONLINE:
            online_link = cleaned_data.get('online_link', '').strip()

            if len(online_link) < 10 or len(online_link) > 500:
                self.add_error('online_link', 'Enter a meeting link (10 to 500 characters).')
            else:
                try:
                    URLValidator(schemes=['http', 'https'])(online_link)
                except ValidationError:
                    self.add_error(
                        'online_link',
                        'Enter a full link starting with http:// or https://.',
                    )

        capacity = cleaned_data.get('capacity')
        if self.instance.pk and capacity is not None and capacity < self.instance.attendee_count:
            self.add_error(
                'capacity',
                f'Capacity cannot be lower than the {self.instance.attendee_count} '
                'people already attending.',
            )

        return cleaned_data