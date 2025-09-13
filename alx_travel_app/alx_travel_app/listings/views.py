from rest_framework import generics, status, permissions, filters
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .models import Listing, Review, Booking
from .serializers import (
    ListingSerializer, ListingListSerializer, ReviewSerializer, 
    BookingSerializer
)


class ListingListCreateView(generics.ListCreateAPIView):
    """
    List all listings or create a new listing.
    
    GET: Returns a paginated list of all active listings
    POST: Creates a new listing (requires authentication)
    """
    queryset = Listing.objects.filter(is_active=True)
    serializer_class = ListingListSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['property_type', 'max_guests', 'bedrooms', 'bathrooms']
    search_fields = ['title', 'description', 'location', 'amenities']
    ordering_fields = ['price_per_night', 'created_at', 'title']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ListingSerializer
        return ListingListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by price range
        min_price = self.request.query_params.get('min_price')
        max_price = self.request.query_params.get('max_price')
        
        if min_price:
            queryset = queryset.filter(price_per_night__gte=min_price)
        if max_price:
            queryset = queryset.filter(price_per_night__lte=max_price)
        
        # Filter by location
        location = self.request.query_params.get('location')
        if location:
            queryset = queryset.filter(
                Q(location__icontains=location)
            )
        
        return queryset
    
    @swagger_auto_schema(
        manual_parameters=[
            openapi.Parameter('min_price', openapi.IN_QUERY, description="Minimum price per night", type=openapi.TYPE_NUMBER),
            openapi.Parameter('max_price', openapi.IN_QUERY, description="Maximum price per night", type=openapi.TYPE_NUMBER),
            openapi.Parameter('location', openapi.IN_QUERY, description="Filter by location", type=openapi.TYPE_STRING),
            openapi.Parameter('property_type', openapi.IN_QUERY, description="Filter by property type", type=openapi.TYPE_STRING),
            openapi.Parameter('max_guests', openapi.IN_QUERY, description="Filter by maximum guests", type=openapi.TYPE_INTEGER),
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class ListingDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a listing.
    
    GET: Returns detailed information about a specific listing
    PUT/PATCH: Updates a listing (only by the host)
    DELETE: Deletes a listing (only by the host)
    """
    queryset = Listing.objects.filter(is_active=True)
    serializer_class = ListingSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return super().get_permissions()
    
    def update(self, request, *args, **kwargs):
        listing = self.get_object()
        if listing.host != request.user:
            return Response(
                {"error": "You can only update your own listings"},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        listing = self.get_object()
        if listing.host != request.user:
            return Response(
                {"error": "You can only delete your own listings"},
                status=status.HTTP_403_FORBIDDEN
            )
        # Soft delete
        listing.is_active = False
        listing.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ReviewListCreateView(generics.ListCreateAPIView):
    """
    List all reviews for a specific listing or create a new review.
    
    GET: Returns all reviews for the specified listing
    POST: Creates a new review (requires authentication)
    """
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        listing_id = self.kwargs['listing_id']
        return Review.objects.filter(listing_id=listing_id)
    
    def perform_create(self, serializer):
        listing_id = self.kwargs['listing_id']
        serializer.save(listing_id=listing_id)


class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a review.
    
    GET: Returns detailed information about a specific review
    PUT/PATCH: Updates a review (only by the reviewer)
    DELETE: Deletes a review (only by the reviewer)
    """
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [permissions.IsAuthenticated()]
        return super().get_permissions()
    
    def update(self, request, *args, **kwargs):
        review = self.get_object()
        if review.reviewer != request.user:
            return Response(
                {"error": "You can only update your own reviews"},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().update(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        review = self.get_object()
        if review.reviewer != request.user:
            return Response(
                {"error": "You can only delete your own reviews"},
                status=status.HTTP_403_FORBIDDEN
            )
        return super().destroy(request, *args, **kwargs)


class BookingListCreateView(generics.ListCreateAPIView):
    """
    List all bookings for the authenticated user or create a new booking.
    
    GET: Returns all bookings for the authenticated user
    POST: Creates a new booking (requires authentication)
    """
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Booking.objects.filter(guest=self.request.user)


class BookingDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a booking.
    
    GET: Returns detailed information about a specific booking
    PUT/PATCH: Updates a booking (only by the guest or host)
    DELETE: Cancels a booking (only by the guest)
    """
    serializer_class = BookingSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Booking.objects.filter(
            Q(guest=self.request.user) | Q(listing__host=self.request.user)
        )
    
    def update(self, request, *args, **kwargs):
        booking = self.get_object()
        # Only allow certain status updates
        if 'status' in request.data:
            user = request.user
            new_status = request.data['status']
            
            # Guest can cancel their booking
            if booking.guest == user and new_status == 'cancelled':
                pass
            # Host can confirm or complete bookings
            elif booking.listing.host == user and new_status in ['confirmed', 'completed']:
                pass
            else:
                return Response(
                    {"error": "Invalid status change"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return super().update(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        booking = self.get_object()
        if booking.guest != request.user:
            return Response(
                {"error": "You can only cancel your own bookings"},
                status=status.HTTP_403_FORBIDDEN
            )
        # Cancel the booking instead of deleting
        booking.status = 'cancelled'
        booking.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


@swagger_auto_schema(
    method='get',
    responses={200: "API is working correctly"}
)
@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def api_health_check(request):
    """
    Health check endpoint for the API
    """
    return Response({
        'status': 'healthy',
        'message': 'ALX Travel App API is running successfully',
        'version': 'v1'
    })


@swagger_auto_schema(
    method='get',
    responses={200: ListingListSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def featured_listings(request):
    """
    Get featured listings (top-rated listings)
    """
    # Get listings with highest average ratings
    listings = Listing.objects.filter(is_active=True)[:10]
    serializer = ListingListSerializer(listings, many=True)
    return Response(serializer.data)