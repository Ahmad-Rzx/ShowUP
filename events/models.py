import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format


def generate_checkin_code():
    alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return ''.join(secrets.choice(alphabet) for _ in range(6))


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=60, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Event(models.Model):
    MODE_PHYSICAL = 'physical'
    MODE_ONLINE = 'online'
    MODE_CHOICES = [
        (MODE_PHYSICAL, 'In person'),
        (MODE_ONLINE, 'Online'),
    ]

    STATUS_PUBLISHED = 'published'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PUBLISHED, 'Published'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    host = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='hosted_events',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='events',
    )
    title = models.CharField(max_length=150)
    description = models.TextField()
    event_mode = models.CharField(max_length=10, choices=MODE_CHOICES, default=MODE_PHYSICAL)
    venue_name = models.CharField(max_length=150, blank=True)
    address = models.CharField(max_length=255, blank=True)
    online_link = models.CharField(max_length=500, blank=True)
    location = models.CharField(max_length=200, blank=True)
    city = models.CharField(max_length=80, blank=True)
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    capacity = models.PositiveIntegerField(null=True, blank=True)
    checkin_code = models.CharField(max_length=6)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PUBLISHED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['start_datetime']
        constraints = [
            models.CheckConstraint(
                check=models.Q(end_datetime__gt=models.F('start_datetime')),
                name='chk_event_dates',
            ),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.event_mode == self.MODE_ONLINE:
            self.location = 'Online'
            self.venue_name = ''
            self.address = ''
            self.city = ''
        else:
            self.online_link = ''
            if self.city:
                self.location = f'{self.venue_name}, {self.city}'
            else:
                self.location = self.venue_name

        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('events:event_detail', args=[self.pk])

    @property
    def is_cancelled(self):
        return self.status == self.STATUS_CANCELLED

    @property
    def registration_open(self):
        return self.start_datetime > timezone.now()

    @property
    def checkin_opens(self):
        return self.start_datetime - timedelta(minutes=30)

    @property
    def checkin_closes(self):
        return self.end_datetime

    @property
    def checkin_open(self):
        now = timezone.now()
        return self.checkin_opens <= now <= self.checkin_closes

    @property
    def attendee_count(self):
        return self.registrations.filter(status=Registration.STATUS_REGISTERED).count()

    @property
    def confirmed_count(self):
        return self.registrations.filter(
            status=Registration.STATUS_REGISTERED,
            confirmed_at__isnull=False,
        ).count()

    @property
    def checked_in_count(self):
        return self.registrations.filter(checked_in_at__isnull=False).count()

    @property
    def when(self):
        start = timezone.localtime(self.start_datetime)
        end = timezone.localtime(self.end_datetime)
        start_text = date_format(start, 'D, j M Y, g:i A')

        if start.date() == end.date():
            return f'{start_text} - {date_format(end, "g:i A")}'

        return f'{start_text} - {date_format(end, "D, j M Y, g:i A")}'

    @property
    def excerpt(self):
        text = ' '.join(self.description.split())

        if len(text) <= 160:
            return text

        return text[:160].rsplit(' ', 1)[0] + '...'


class Registration(models.Model):
    STATUS_REGISTERED = 'registered'
    STATUS_WAITLISTED = 'waitlisted'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_REGISTERED, 'Registered'),
        (STATUS_WAITLISTED, 'Waitlisted'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='registrations',
    )
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_REGISTERED)
    registered_at = models.DateTimeField(default=timezone.now)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['registered_at']
        constraints = [
            models.UniqueConstraint(fields=['event', 'user'], name='uq_event_user'),
        ]

    def __str__(self):
        return f'{self.user.full_name} - {self.event.title}'

    @property
    def status_label(self):
        if self.status == self.STATUS_CANCELLED:
            return 'Cancelled'
        if self.checked_in_at is not None:
            return 'Checked in'
        if self.confirmed_at is not None:
            return 'Confirmed'
        if self.status == self.STATUS_WAITLISTED:
            return 'Waitlisted'

        return 'Registered'

    @property
    def status_class(self):
        classes = {
            'Registered': 'registered',
            'Waitlisted': 'waitlisted',
            'Confirmed': 'confirmed',
            'Checked in': 'checked-in',
            'Cancelled': 'cancelled',
        }

        return classes.get(self.status_label, 'registered')


class EventReview(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews',
    )
    rating = models.PositiveSmallIntegerField()
    comment = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['event', 'user'], name='uq_review_event_user'),
            models.CheckConstraint(
                check=models.Q(rating__gte=1, rating__lte=5),
                name='chk_rating',
            ),
        ]

    def __str__(self):
        return f'{self.user.full_name} - {self.event.title} ({self.rating}/5)'