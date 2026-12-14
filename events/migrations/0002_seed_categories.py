from django.db import migrations


CATEGORIES = [
    ('Technology', 'technology'),
    ('Sports', 'sports'),
    ('Arts', 'arts'),
    ('Education', 'education'),
    ('Food', 'food'),
    ('Networking', 'networking'),
    ('Gaming', 'gaming'),
]


def create_categories(apps, schema_editor):
    Category = apps.get_model('events', 'Category')

    for name, slug in CATEGORIES:
        Category.objects.get_or_create(name=name, slug=slug)


def delete_categories(apps, schema_editor):
    Category = apps.get_model('events', 'Category')
    Category.objects.filter(slug__in=[slug for _, slug in CATEGORIES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('events', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_categories, delete_categories),
    ]