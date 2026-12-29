from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import Block, Listing, ListingInquiry, Report


def blocked_between(a, b):
    return Block.objects.filter(Q(blocker=a, blocked=b) | Q(blocker=b, blocked=a)).exists()


def _back(request):
    url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}):
        return redirect(url)
    return redirect("dashboard")


@login_required
@require_POST
def report_listing(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id, is_active=True)
    reason = request.POST.get("reason")
    if reason in dict(Report.REASONS) and listing.seller != request.user:
        Report.objects.get_or_create(
            listing=listing, reporter=request.user,
            defaults={"reason": reason, "details": request.POST.get("details", "")[:500]},
        )
        messages.success(request, "Thanks. This listing has been reported.")
    return redirect("listing_detail", listing_id=listing.id)


@login_required
@require_POST
def toggle_block(request, user_id):
    other = get_object_or_404(User, id=user_id)
    if other != request.user:
        block, created = Block.objects.get_or_create(blocker=request.user, blocked=other)
        if not created:
            block.delete()
    return _back(request)


@login_required
@require_POST
def toggle_sold(request, listing_id):
    listing = get_object_or_404(Listing, id=listing_id, seller=request.user)
    listing.is_sold = not listing.is_sold
    listing.save(update_fields=["is_sold"])
    return redirect("my_listings")


def guard_contact(view):
    """No new inquiry on a sold listing or between blocked users."""
    @wraps(view)
    def wrapper(request, listing_id):
        listing = get_object_or_404(Listing, id=listing_id)
        if request.user.is_authenticated and (
                listing.is_sold or blocked_between(request.user, listing.seller)):
            messages.error(request, "You cannot contact this seller about this listing.")
            return redirect("listing_detail", listing_id=listing.id)
        return view(request, listing_id)
    return wrapper


def guard_conversation(view):
    """No new messages between blocked users."""
    @wraps(view)
    def wrapper(request, inquiry_id):
        if request.method == "POST" and request.user.is_authenticated:
            inquiry = get_object_or_404(ListingInquiry, id=inquiry_id)
            people = (inquiry.sender, inquiry.listing.seller)
            if request.user in people and blocked_between(*people):
                return HttpResponseForbidden("Messaging is blocked.")
        return view(request, inquiry_id)
    return wrapper
