
from django.contrib import admin
from .models import Listing
from .models import ListingInquiry

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "listing_type",
        "category",
        "price",
        "seller",
        "is_active",
        "image",
        "created_at",
    )

    list_filter = ("listing_type", "category", "is_active")
    search_fields = ("title", "description", "seller__username")

@admin.register(ListingInquiry)
class ListingInquiryAdmin(admin.ModelAdmin):
    list_display = (
        "listing",
        "sender",
        "is_read",
        "created_at",
    )
    list_filter = ("is_read", "created_at")
    search_fields = (
        "listing__title",
        "sender__username",
        "message",
    )
    readonly_fields = ("created_at",)