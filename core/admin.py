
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

from .models import Block, Report


@admin.action(description="Hide reported listings and mark resolved")
def hide_listings(modeladmin, request, queryset):
    Listing.objects.filter(reports__in=queryset).update(is_active=False)
    queryset.update(resolved=True)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("listing", "reason", "reporter", "resolved", "created_at")
    list_filter = ("resolved", "reason")
    actions = [hide_listings]


admin.site.register(Block)


from .models import Deal, Rating


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ("rater", "ratee", "score", "reported", "created_at")
    list_filter = ("reported",)
    search_fields = ("rater__username", "ratee__username")


admin.site.register(Deal)
