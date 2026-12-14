from datetime import timedelta

from django.db.models import F
from django.utils import timezone

from .models import Registration


def reliability_stats(user):
    registrations = Registration.objects.filter(user=user, event__status='published')
    now = timezone.now()

    attended = registrations.filter(
        status=Registration.STATUS_REGISTERED,
        checked_in_at__isnull=False,
    ).count()
    confirmed = registrations.filter(
        status=Registration.STATUS_REGISTERED,
        confirmed_at__isnull=False,
    ).count()
    no_shows = registrations.filter(
        status=Registration.STATUS_REGISTERED,
        checked_in_at__isnull=True,
        event__end_datetime__lt=now,
    ).count()
    late_cancels = registrations.filter(
        status=Registration.STATUS_CANCELLED,
        cancelled_at__gte=F('event__start_datetime') - timedelta(hours=24),
    ).count()

    return {
        'attended': attended,
        'confirmed': confirmed,
        'no_shows': no_shows,
        'late_cancels': late_cancels,
    }


def reliability_badge(stats):
    confirmed = stats['confirmed']
    attended = stats['attended']

    if confirmed < 3:
        return {
            'label': 'New',
            'class': 'new',
            'percent': None,
            'percent_text': '',
            'detail': 'Fewer than three confirmed events',
        }

    percent = int(attended / confirmed * 100 + 0.5)

    if percent >= 90:
        label = 'Highly reliable'
        css_class = 'good'
    elif percent >= 70:
        label = 'Reliable'
        css_class = 'ok'
    elif percent >= 40:
        label = 'Sometimes reliable'
        css_class = 'warn'
    else:
        label = 'Unreliable'
        css_class = 'bad'

    return {
        'label': label,
        'class': css_class,
        'percent': percent,
        'percent_text': f' ({percent}%)',
        'detail': f'Attended {attended} of {confirmed} confirmed events',
    }


def promote_waitlisted(event):
    if event.capacity is None:
        return 0

    promoted = 0

    while True:
        registered_count = event.registrations.filter(
            status=Registration.STATUS_REGISTERED,
        ).count()

        if registered_count >= event.capacity:
            break

        registration = event.registrations.filter(
            status=Registration.STATUS_WAITLISTED,
        ).order_by('registered_at', 'pk').first()

        if registration is None:
            break

        registration.status = Registration.STATUS_REGISTERED
        registration.confirmed_at = None
        registration.checked_in_at = None
        registration.cancelled_at = None
        registration.save(update_fields=[
            'status',
            'confirmed_at',
            'checked_in_at',
            'cancelled_at',
        ])
        promoted += 1

    return promoted