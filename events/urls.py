from django.urls import path

from . import views

app_name = 'events'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('events/', views.EventListView.as_view(), name='event_list'),
    path('events/create/', views.EventCreateView.as_view(), name='event_create'),
    path('events/<int:pk>/', views.EventDetailView.as_view(), name='event_detail'),
    path('events/<int:pk>/edit/', views.EventUpdateView.as_view(), name='event_edit'),
    path('events/<int:pk>/rsvp/', views.rsvp, name='rsvp'),
    path('events/<int:pk>/confirm/', views.confirm_rsvp, name='confirm'),
    path('events/<int:pk>/checkin/', views.checkin, name='checkin'),
    path('events/<int:pk>/review/', views.submit_review, name='review'),
    path('my-events/', views.MyEventsView.as_view(), name='my_events'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('host-dashboard/', views.HostDashboardView.as_view(), name='host_dashboard'),
]