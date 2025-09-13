from django.urls import path
from . import views

app_name = 'listings'

urlpatterns = [
    # Health check endpoint
    path('health/', views.api_health_check, name='api-health-check'),
    
    # Featured listings
    path('featured/', views.featured_listings, name='featured-listings'),
    
    # Listing endpoints
    path('listings/', views.ListingListCreateView.as_view(), name='listing-list-create'),
    path('listings/<uuid:pk>/', views.ListingDetailView.as_view(), name='listing-detail'),
    
    # Review endpoints
    path('listings/<uuid:listing_id>/reviews/', views.ReviewListCreateView.as_view(), name='review-list-create'),
    path('reviews/<uuid:pk>/', views.ReviewDetailView.as_view(), name='review-detail'),
    
    # Booking endpoints
    path('bookings/', views.BookingListCreateView.as_view(), name='booking-list-create'),
    path('bookings/<uuid:pk>/', views.BookingDetailView.as_view(), name='booking-detail'),
]
