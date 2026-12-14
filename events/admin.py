from django.contrib import admin

from .models import Category, Event, EventReview, Registration


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'host', 'category', 'event_mode', 'start_datetime', 'status')
    list_filter = ('event_mode', 'status', 'category')
    search_fields = ('title', 'description', 'host__full_name')
    ordering = ('-start_datetime',)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('event', 'user', 'status', 'registered_at', 'confirmed_at', 'checked_in_at')
    list_filter = ('status',)
    search_fields = ('event__title', 'user__full_name', 'user__email')


@admin.register(EventReview)
class EventReviewAdmin(admin.ModelAdmin):
    list_display = ('event', 'user', 'rating', 'created_at')
    list_filter = ('rating',)
    search_fields = ('event__title', 'user__full_name')