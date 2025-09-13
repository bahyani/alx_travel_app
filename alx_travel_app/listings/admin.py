from django.contrib import admin
from .models import Listing, Review, Booking


@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    """Admin configuration for Listing model"""
    list_display = ['title', 'host', 'property_type', 'price_per_night', 'location', 'is_active', 'created_at']
    list_filter = ['property_type', 'is_active', 'created_at', 'bedrooms', 'bathrooms']
    search_fields = ['title', 'description', 'location', 'host__username', 'host__email']
    list_editable = ['is_active', 'price_per_night']
    readonly_fields = ['id', 'created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'title', 'description', 'host')
        }),
        ('Property Details', {
            'fields': ('property_type', 'price_per_night', 'max_guests', 'bedrooms', 'bathrooms', 'amenities')
        }),
        ('Location', {
            'fields': ('location', 'latitude', 'longitude')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    date_hierarchy = 'created_at'
    ordering = ['-created_at']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Admin configuration for Review model"""
    list_display = ['reviewer', 'listing', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['reviewer__username', 'listing__title', 'comment']
    readonly_fields = ['id', 'created_at', 'updated_at']
    fieldsets = (
        ('Review Information', {
            'fields': ('id', 'listing', 'reviewer', 'rating', 'comment')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    date_hierarchy = 'created_at'
    ordering = ['-created_at']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    """Admin configuration for Booking model"""
    list_display = ['guest', 'listing', 'check_in_date', 'check_out_date', 'guests_count', 'status', 'total_price', 'created_at']
    list_filter = ['status', 'created_at', 'check_in_date']
    search_fields = ['guest__username', 'listing__title', 'special_requests']
    list_editable = ['status']
    readonly_fields = ['id', 'total_price', 'duration_nights', 'created_at', 'updated_at']
    fieldsets = (
        ('Booking Information', {
            'fields': ('id', 'listing', 'guest', 'status')
        }),
        ('Dates and Guests', {
            'fields': ('check_in_date', 'check_out_date', 'guests_count', 'duration_nights')
        }),
        ('Financial', {
            'fields': ('total_price',)
        }),
        ('Additional Information', {
            'fields': ('special_requests',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    def duration_nights(self, obj):
        return obj.duration_nights
    duration_nights.short_description = 'Duration (nights)'