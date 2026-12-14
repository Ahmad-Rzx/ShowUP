from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from events.models import Category, Event

User = get_user_model()


SAMPLES = [
    {
        'category': 'Technology',
        'title': 'Introduction to Web Development',
        'description': 'A beginner-friendly session covering HTML, CSS and the basics of building for the web.',
        'event_mode': 'physical',
        'venue_name': 'Community Learning Hall',
        'address': '12 Garden Road',
        'online_link': '',
        'city': 'Karachi',
        'days': 3,
        'hours': 2,
        'capacity': 30,
        'checkin_code': 'WEB247',
    },
    {
        'category': 'Technology',
        'title': 'Getting Started with Open Source',
        'description': 'Learn how to find a project, make a small contribution and collaborate with other developers.',
        'event_mode': 'online',
        'venue_name': '',
        'address': '',
        'online_link': 'https://example.com/showup-demo-open-source',
        'city': '',
        'days': 8,
        'hours': 1,
        'capacity': 100,
        'checkin_code': 'OPN248',
    },
    {
        'category': 'Sports',
        'title': 'Weekend Community Football',
        'description': 'A friendly, all-levels football game. Bring water and arrive a little early to warm up.',
        'event_mode': 'physical',
        'venue_name': 'Riverside Sports Ground',
        'address': '5 Park Avenue',
        'online_link': '',
        'city': 'Karachi',
        'days': 5,
        'hours': 2,
        'capacity': 22,
        'checkin_code': 'FTB249',
    },
    {
        'category': 'Arts',
        'title': 'Watercolor Sketching Social',
        'description': 'Practice simple watercolor techniques in a relaxed group. Basic supplies are provided.',
        'event_mode': 'physical',
        'venue_name': 'Studio Corner',
        'address': '27 Art Street',
        'online_link': '',
        'city': 'Karachi',
        'days': 7,
        'hours': 2,
        'capacity': 16,
        'checkin_code': 'ART250',
    },
    {
        'category': 'Education',
        'title': 'Study Skills and Time Management',
        'description': 'Share practical ways to plan a study week, stay focused and prepare for exams.',
        'event_mode': 'online',
        'venue_name': '',
        'address': '',
        'online_link': 'https://example.com/showup-demo-study-skills',
        'city': '',
        'days': 10,
        'hours': 1,
        'capacity': 60,
        'checkin_code': 'EDU251',
    },
    {
        'category': 'Food',
        'title': 'Community Cooking: Local Favorites',
        'description': 'Cook and share a few favorite local dishes. Please mention dietary needs when you RSVP.',
        'event_mode': 'physical',
        'venue_name': 'Neighborhood Kitchen',
        'address': '8 Market Lane',
        'online_link': '',
        'city': 'Karachi',
        'days': 12,
        'hours': 3,
        'capacity': 18,
        'checkin_code': 'FOO252',
    },
    {
        'category': 'Networking',
        'title': 'Creative Professionals Coffee Meetup',
        'description': 'Meet local designers, writers and makers for informal conversation and idea sharing.',
        'event_mode': 'physical',
        'venue_name': 'Bean & Leaf Cafe',
        'address': '19 Main Boulevard',
        'online_link': '',
        'city': 'Karachi',
        'days': 14,
        'hours': 2,
        'capacity': 24,
        'checkin_code': 'NET253',
    },
    {
        'category': 'Gaming',
        'title': 'Casual Online Co-op Game Night',
        'description': 'An easygoing online game night. The host will share the game and meeting details with attendees.',
        'event_mode': 'online',
        'venue_name': '',
        'address': '',
        'online_link': 'https://example.com/showup-demo-game-night',
        'city': '',
        'days': 16,
        'hours': 2,
        'capacity': 12,
        'checkin_code': 'GAM254',
    },
    {
        'category': 'Sports',
        'title': 'Sunrise Walk and Stretch',
        'description': 'Start the day with a gentle group walk followed by a short stretching session.',
        'event_mode': 'physical',
        'venue_name': 'Seaview Park Entrance',
        'address': '2 Coast Road',
        'online_link': '',
        'city': 'Karachi',
        'days': 19,
        'hours': 1,
        'capacity': 25,
        'checkin_code': 'WLK255',
    },
    {
        'category': 'Technology',
        'title': 'Build a Tiny JavaScript Project',
        'description': 'Follow along as we build a small browser project and discuss how to keep learning JavaScript.',
        'event_mode': 'online',
        'venue_name': '',
        'address': '',
        'online_link': 'https://example.com/showup-demo-javascript',
        'city': '',
        'days': 21,
        'hours': 2,
        'capacity': 80,
        'checkin_code': 'JSX256',
    },
]


class Command(BaseCommand):
    help = 'Load the demo host and sample events.'

    def handle(self, *args, **options):
        host, created = User.objects.get_or_create(
            email='demo.host@showup.test',
            defaults={
                'full_name': 'ShowUp Demo Host',
                'city': 'Karachi',
            },
        )

        if created:
            host.set_password('ShowUpDemo2026')
            host.save()

        now = timezone.now()

        for sample in SAMPLES:
            category, _ = Category.objects.get_or_create(
                name=sample['category'],
                defaults={'slug': sample['category'].lower()},
            )
            start = now + timedelta(days=sample['days'])
            end = start + timedelta(hours=sample['hours'])

            Event.objects.get_or_create(
                host=host,
                title=sample['title'],
                defaults={
                    'category': category,
                    'description': sample['description'],
                    'event_mode': sample['event_mode'],
                    'venue_name': sample['venue_name'],
                    'address': sample['address'],
                    'online_link': sample['online_link'],
                    'city': sample['city'],
                    'start_datetime': start,
                    'end_datetime': end,
                    'capacity': sample['capacity'],
                    'checkin_code': sample['checkin_code'],
                },
            )

        self.stdout.write(self.style.SUCCESS('Demo data loaded.'))
        self.stdout.write('Login: demo.host@showup.test / ShowUpDemo2026')