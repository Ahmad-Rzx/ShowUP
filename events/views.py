import hmac
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from .forms import EventForm
from .models import Category, Event, EventReview, Registration, generate_checkin_code
from .services import promote_waitlisted, reliability_badge, reliability_stats


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = 'events/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        active_event_ids = Registration.objects.filter(
            user=user,
            status__in=[
                Registration.STATUS_REGISTERED,
                Registration.STATUS_WAITLISTED,
            ],
        ).values('event_id')

        upcoming_events = (
            Event.objects.filter(
                status=Event.STATUS_PUBLISHED,
                start_datetime__gt=timezone.now(),
            )
            .exclude(host=user)
            .exclude(pk__in=active_event_ids)
            .select_related('category', 'host')
            .order_by('start_datetime')[:6]
        )

        stats = reliability_stats(user)
        context['upcoming_events'] = upcoming_events
        context['reliability'] = stats
        context['reliability_badge'] = reliability_badge(stats)

        return context


class EventListView(LoginRequiredMixin, ListView):
    model = Event
    context_object_name = 'events'
    template_name = 'events/event_list.html'

    def get_queryset(self):
        queryset = Event.objects.filter(
            status=Event.STATUS_PUBLISHED,
            start_datetime__gt=timezone.now(),
        ).select_related('category', 'host')

        query = self.request.GET.get('q', '').strip()
        if query:
            queryset = queryset.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(host__full_name__icontains=query)
            )

        category_id = self.request.GET.get('category_id', '')
        if category_id.isdigit() and int(category_id) > 0:
            queryset = queryset.filter(category_id=int(category_id))

        mode = self.request.GET.get('mode', 'all')
        if mode in (Event.MODE_PHYSICAL, Event.MODE_ONLINE):
            queryset = queryset.filter(event_mode=mode)

        return queryset.order_by('start_datetime')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        category_id = self.request.GET.get('category_id', '')
        mode = self.request.GET.get('mode', 'all')

        context['categories'] = Category.objects.all()
        context['search'] = self.request.GET.get('q', '').strip()
        context['selected_category'] = int(category_id) if category_id.isdigit() else 0
        context['mode'] = mode if mode in ('all', Event.MODE_PHYSICAL, Event.MODE_ONLINE) else 'all'

        return context


class EventDetailView(LoginRequiredMixin, DetailView):
    model = Event
    context_object_name = 'event'
    template_name = 'events/event_detail.html'

    def get_queryset(self):
        return Event.objects.select_related('category', 'host')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.object
        user = self.request.user

        registration = event.registrations.filter(user=user).first()
        review = event.reviews.filter(user=user).first()

        is_host = event.host_id == user.id
        is_cancelled = event.status == Event.STATUS_CANCELLED
        can_manage_rsvp = not is_host and not is_cancelled and event.registration_open
        is_confirmed_attendee = (
            registration is not None
            and registration.status == Registration.STATUS_REGISTERED
            and registration.confirmed_at is not None
        )
        is_checked_in = registration is not None and registration.checked_in_at is not None
        can_see_online_link = is_host or is_confirmed_attendee
        checkin_is_open = not is_cancelled and event.checkin_open

        context.update({
            'registration': registration,
            'review': review,
            'is_host': is_host,
            'is_cancelled': is_cancelled,
            'can_manage_rsvp': can_manage_rsvp,
            'is_confirmed_attendee': is_confirmed_attendee,
            'is_checked_in': is_checked_in,
            'can_see_online_link': can_see_online_link,
            'checkin_is_open': checkin_is_open,
            'checkin_opens': event.checkin_opens,
            'checkin_closes': event.checkin_closes,
            'now': timezone.now(),
        })

        if is_host:
            stats = reliability_stats(user)
            context['host_reliability'] = stats
            context['host_reliability_badge'] = reliability_badge(stats)

        return context


class EventCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = 'events/event_form.html'
    success_message = 'Event created. You can edit or cancel it from your host dashboard.'

    def form_valid(self, form):
        form.instance.host = self.request.user
        form.instance.checkin_code = generate_checkin_code()
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('events:event_detail', args=[self.object.pk])


class EventUpdateView(LoginRequiredMixin, UserPassesTestMixin, SuccessMessageMixin, UpdateView):
    model = Event
    form_class = EventForm
    template_name = 'events/event_form.html'
    success_message = 'Event updated.'

    def test_func(self):
        return self.get_object().host_id == self.request.user.id

    def get_permission_denied_message(self):
        return 'Only the host can edit this event.'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and kwargs.get('pk'):
            event = Event.objects.filter(pk=kwargs['pk']).first()
            if (
                event is not None
                and event.host_id == request.user.id
                and event.status == Event.STATUS_CANCELLED
            ):
                return render(request, 'events/event_cancelled.html', {'event': event})

        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.POST.get('action') == 'cancel':
            event = self.get_object()

            if event.status == Event.STATUS_PUBLISHED:
                event.status = Event.STATUS_CANCELLED
                event.save(update_fields=['status'])
                messages.success(request, 'Event cancelled.')
            else:
                messages.info(request, 'This event was already cancelled.')

            return redirect('events:event_detail', pk=event.pk)

        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            promote_waitlisted(self.object)
            return response

    def get_success_url(self):
        return reverse('events:event_detail', args=[self.object.pk])


class MyEventsView(LoginRequiredMixin, TemplateView):
    template_name = 'events/my_events.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        registrations = list(
            Registration.objects.filter(user=self.request.user)
            .select_related('event', 'event__category', 'event__host')
            .order_by('event__start_datetime')
        )

        now = timezone.now()
        upcoming = [registration for registration in registrations if registration.event.start_datetime > now]
        past = [registration for registration in registrations if registration.event.start_datetime <= now]
        past.reverse()

        context['sections'] = [
            {
                'id': 'upcoming-events',
                'title': 'Upcoming events',
                'registrations': upcoming,
            },
            {
                'id': 'past-events',
                'title': 'Past events',
                'registrations': past,
            },
        ]

        return context


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'events/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        attended_registrations = (
            Registration.objects.filter(
                user=user,
                status=Registration.STATUS_REGISTERED,
                checked_in_at__isnull=False,
            )
            .select_related('event', 'event__category', 'event__host')
            .order_by('-event__start_datetime')
        )
        hosted_events = (
            Event.objects.filter(host=user)
            .select_related('category')
            .order_by('-start_datetime')
        )

        stats = reliability_stats(user)
        context['profile'] = user
        context['reliability'] = stats
        context['reliability_badge'] = reliability_badge(stats)
        context['attended_events'] = [
            {
                'event': registration.event,
                'checked_in_at': registration.checked_in_at,
            }
            for registration in attended_registrations
        ]
        context['hosted_events'] = hosted_events
        context['member_since'] = date_format(user.date_joined, 'F Y')

        return context


class HostDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'events/host_dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        events = (
            Event.objects.filter(host=user)
            .select_related('category')
            .order_by('-start_datetime')
        )

        host_events = []
        for event in events:
            attendees = []
            registrations = event.registrations.select_related('user').order_by('registered_at')

            for registration in registrations:
                stats = reliability_stats(registration.user)
                attendees.append({
                    'registration': registration,
                    'badge': reliability_badge(stats),
                })

            host_events.append({
                'event': event,
                'attendees': attendees,
            })

        stats = reliability_stats(user)
        context['host_events'] = host_events
        context['host_reliability'] = stats
        context['host_reliability_badge'] = reliability_badge(stats)

        return context


@login_required
@require_POST
def rsvp(request, pk):
    user = request.user
    action = request.POST.get('action')
    return_url = (
        reverse('events:my_events')
        if request.POST.get('return_to') == 'my-events'
        else reverse('events:event_detail', args=[pk])
    )

    with transaction.atomic():
        event = get_object_or_404(Event.objects.select_for_update(), pk=pk)

        if action not in ('register', 'cancel'):
            messages.error(request, 'That registration action is not available.')
            return redirect(return_url)

        if action == 'register':
            if event.status != Event.STATUS_PUBLISHED or not event.registration_open:
                messages.error(request, 'This event is no longer open for RSVPs.')
                return redirect(return_url)

            if event.host_id == user.id:
                messages.error(request, 'You cannot RSVP to an event you are hosting.')
                return redirect(return_url)

            registration = (
                Registration.objects.select_for_update()
                .filter(event=event, user=user)
                .first()
            )

            if registration is not None and registration.status != Registration.STATUS_CANCELLED:
                messages.info(request, 'You already have an active RSVP for this event.')
                return redirect(return_url)

            registered_count = event.registrations.filter(
                status=Registration.STATUS_REGISTERED,
            ).count()
            has_capacity = event.capacity is None or registered_count < event.capacity
            registration_status = (
                Registration.STATUS_REGISTERED
                if has_capacity
                else Registration.STATUS_WAITLISTED
            )

            if registration is None:
                Registration.objects.create(
                    event=event,
                    user=user,
                    status=registration_status,
                )
            else:
                registration.status = registration_status
                registration.registered_at = timezone.now()
                registration.confirmed_at = None
                registration.checked_in_at = None
                registration.cancelled_at = None
                registration.save()

            messages.success(
                request,
                'Your RSVP is confirmed.'
                if has_capacity
                else 'The event is full, so you have been added to the waitlist.',
            )
            return redirect(return_url)

        if not event.registration_open:
            messages.error(request, 'You can no longer cancel an RSVP after the event has started.')
            return redirect(return_url)

        registration = (
            Registration.objects.select_for_update()
            .filter(event=event, user=user)
            .first()
        )

        if (
            registration is not None
            and registration.status == Registration.STATUS_REGISTERED
            and registration.checked_in_at is not None
        ):
            messages.error(request, 'You cannot cancel an RSVP after checking in.')
            return redirect(return_url)

        changed = Registration.objects.filter(
            event=event,
            user=user,
            status__in=[
                Registration.STATUS_REGISTERED,
                Registration.STATUS_WAITLISTED,
            ],
            checked_in_at__isnull=True,
        ).update(status=Registration.STATUS_CANCELLED, cancelled_at=timezone.now())

        promoted = promote_waitlisted(event) if changed else 0

        if changed:
            messages.success(
                request,
                'Your RSVP has been cancelled. A waitlisted attendee has been moved up.'
                if promoted > 0
                else 'Your RSVP has been cancelled.',
            )
        else:
            messages.info(request, 'You do not have an active RSVP to cancel.')

        return redirect(return_url)


@login_required
@require_POST
def confirm_rsvp(request, pk):
    event = get_object_or_404(Event, pk=pk)

    if event.status != Event.STATUS_PUBLISHED or not event.registration_open:
        messages.error(request, 'This event is no longer open for confirmation.')
        return redirect('events:event_detail', pk=pk)

    changed = Registration.objects.filter(
        event=event,
        user=request.user,
        status=Registration.STATUS_REGISTERED,
        confirmed_at__isnull=True,
    ).update(confirmed_at=timezone.now())

    if changed:
        messages.success(
            request,
            'Your attendance is confirmed. Event details and check-in will be available here.',
        )
    else:
        messages.info(request, 'No unconfirmed active RSVP was found for this event.')

    return redirect('events:event_detail', pk=pk)


@login_required
@require_POST
def checkin(request, pk):
    event = get_object_or_404(Event, pk=pk)

    if event.status == Event.STATUS_CANCELLED:
        messages.error(request, 'That event is not available for check-in.')
        return redirect('events:home')

    registration = event.registrations.filter(user=request.user).first()

    if registration is None or registration.status != Registration.STATUS_REGISTERED:
        messages.error(request, 'You do not have an active registration for this event.')
        return redirect('events:event_detail', pk=pk)

    if registration.checked_in_at is not None:
        messages.info(request, 'You are already checked in.')
        return redirect('events:event_detail', pk=pk)

    if registration.confirmed_at is None:
        messages.error(request, 'Confirm your RSVP before checking in.')
        return redirect('events:event_detail', pk=pk)

    if not event.checkin_open:
        messages.error(request, 'Check-in is not open for this event right now.')
        return redirect('events:event_detail', pk=pk)

    submitted_code = re.sub(r'[^A-Za-z0-9]', '', request.POST.get('checkin_code', '')).upper()

    if not submitted_code or not hmac.compare_digest(event.checkin_code, submitted_code):
        messages.error(request, 'That check-in code is not correct.')
        return redirect('events:event_detail', pk=pk)

    changed = Registration.objects.filter(
        pk=registration.pk,
        checked_in_at__isnull=True,
    ).update(checked_in_at=timezone.now())

    if changed:
        messages.success(request, 'Checked in. Thanks for showing up.')
    else:
        messages.info(request, 'You are already checked in.')

    return redirect('events:event_detail', pk=pk)


@login_required
@require_POST
def submit_review(request, pk):
    event = get_object_or_404(Event, pk=pk)
    rating = request.POST.get('rating', '')
    comment = request.POST.get('comment', '').strip()
    errors = []

    try:
        rating_value = int(rating)
    except (TypeError, ValueError):
        rating_value = None

    if rating_value is None or rating_value < 1 or rating_value > 5:
        errors.append('Choose a rating from 1 to 5.')
    if len(comment) > 1000:
        errors.append('Your comment must be 1000 characters or fewer.')

    if errors:
        messages.error(request, ' '.join(errors))
        return redirect('events:event_detail', pk=pk)

    registration = event.registrations.filter(user=request.user).first()

    if registration is None or registration.checked_in_at is None:
        messages.error(request, 'Only attendees who have checked in can review this event.')
        return redirect('events:event_detail', pk=pk)

    if event.reviews.filter(user=request.user).exists():
        messages.info(request, 'You have already reviewed this event.')
        return redirect('events:event_detail', pk=pk)

    try:
        EventReview.objects.create(
            event=event,
            user=request.user,
            rating=rating_value,
            comment=comment,
        )
        messages.success(request, 'Thanks for reviewing this event.')
    except IntegrityError:
        messages.info(request, 'You have already reviewed this event.')

    return redirect('events:event_detail', pk=pk)