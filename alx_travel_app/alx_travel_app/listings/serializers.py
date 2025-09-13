from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Listing, Review, Booking


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class ListingSerializer(serializers.ModelSerializer):
    """Serializer for Listing model"""
    host = UserSerializer(read_only=True)
    average_rating = serializers.ReadOnlyField()
    review_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Listing
        fields = [
            'id', 'title', 'description', 'property_type', 'price_per_night',
            'location', 'latitude', 'longitude', 'max_guests', 'bedrooms',
            'bathrooms', 'amenities', 'is_active', 'host', 'average_rating',
            'review_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'host', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        """Create a new listing with the current user as host"""
        validated_data['host'] = self.context['request'].user
        return super().create(validated_data)
    
    def validate_price_per_night(self, value):
        """Validate price is positive"""
        if value <= 0:
            raise serializers.ValidationError("Price per night must be positive")
        return value
    
    def validate(self, data):
        """Validate listing data"""
        if data.get('check_in_date') and data.get('check_out_date'):
            if data['check_out_date'] <= data['check_in_date']:
                raise serializers.ValidationError("Check-out date must be after check-in date")
        return data


class ListingListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing lists"""
    host = serializers.StringRelatedField()
    average_rating = serializers.ReadOnlyField()
    
    class Meta:
        model = Listing
        fields = [
            'id', 'title', 'property_type', 'price_per_night',
            'location', 'max_guests', 'host', 'average_rating', 'created_at'
        ]


class ReviewSerializer(serializers.ModelSerializer):
    """Serializer for Review model"""
    reviewer = UserSerializer(read_only=True)
    listing = serializers.PrimaryKeyRelatedField(queryset=Listing.objects.all())
    
    class Meta:
        model = Review
        fields = [
            'id', 'listing', 'reviewer', 'rating', 'comment',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'reviewer', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        """Create a new review with the current user as reviewer"""
        validated_data['reviewer'] = self.context['request'].user
        return super().create(validated_data)
    
    def validate_rating(self, value):
        """Validate rating is between 1 and 5"""
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value
    
    def validate(self, data):
        """Validate that user hasn't already reviewed this listing"""
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            listing = data.get('listing')
            if listing and Review.objects.filter(
                listing=listing, reviewer=request.user
            ).exists():
                raise serializers.ValidationError(
                    "You have already reviewed this listing"
                )
        return data


class BookingSerializer(serializers.ModelSerializer):
    """Serializer for Booking model"""
    guest = UserSerializer(read_only=True)
    listing = ListingListSerializer(read_only=True)
    listing_id = serializers.UUIDField(write_only=True)
    duration_nights = serializers.ReadOnlyField()
    
    class Meta:
        model = Booking
        fields = [
            'id', 'listing', 'listing_id', 'guest', 'check_in_date',
            'check_out_date', 'guests_count', 'total_price', 'status',
            'special_requests', 'duration_nights', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'guest', 'total_price', 'created_at', 'updated_at']
    
    def create(self, validated_data):
        """Create a new booking with the current user as guest"""
        listing_id = validated_data.pop('listing_id')
        try:
            listing = Listing.objects.get(id=listing_id)
        except Listing.DoesNotExist:
            raise serializers.ValidationError("Listing not found")
        
        validated_data['guest'] = self.context['request'].user
        validated_data['listing'] = listing
        
        # Calculate total price
        duration = (validated_data['check_out_date'] - validated_data['check_in_date']).days
        validated_data['total_price'] = listing.price_per_night * duration
        
        return super().create(validated_data)
    
    def validate_guests_count(self, value):
        """Validate guests count is positive"""
        if value <= 0:
            raise serializers.ValidationError("Guests count must be positive")
        return value
    
    def validate(self, data):
        """Validate booking data"""
        from django.utils import timezone
        
        check_in = data.get('check_in_date')
        check_out = data.get('check_out_date')
        guests_count = data.get('guests_count')
        listing_id = data.get('listing_id')
        
        # Validate dates
        if check_in and check_out:
            if check_out <= check_in:
                raise serializers.ValidationError("Check-out date must be after check-in date")
            
            if check_in < timezone.now().date():
                raise serializers.ValidationError("Check-in date cannot be in the past")
        
        # Validate guests count against listing capacity
        if listing_id and guests_count:
            try:
                listing = Listing.objects.get(id=listing_id)
                if guests_count > listing.max_guests:
                    raise serializers.ValidationError(
                        f"Number of guests ({guests_count}) exceeds maximum allowed ({listing.max_guests})"
                    )
            except Listing.DoesNotExist:
                raise serializers.ValidationError("Invalid listing")
        
        return data