from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Avg, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import Deal, ListingInquiry, Rating

# What a person is asked, depending on who they are rating
SELLER_QUESTIONS = ["Item matched the description", "Replied politely and on time", "Kept the deal"]
BUYER_QUESTIONS = ["Paid as agreed", "Replied politely and on time", "Showed up as planned"]


def _back(request):
    url = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}):
        return redirect(url)
    return redirect("dashboard")


def pending_deal(user):
    """Oldest confirmed deal this user has not rated yet."""
    return (Deal.objects.filter(confirmed_at__isnull=False)
            .filter(Q(inquiry__sender=user) | Q(inquiry__listing__seller=user))
            .exclude(ratings__rater=user)
            .order_by("confirmed_at").first())


def visible_ratings(user):
    """Hidden until both have rated, or 7 days after the deal."""
    week_ago = timezone.now() - timedelta(days=7)
    both = [d for d in Deal.objects.filter(ratings__ratee=user)
            if d.ratings.count() == 2]
    return Rating.objects.filter(ratee=user).filter(
        Q(deal__in=both) | Q(deal__confirmed_at__lte=week_ago))


@login_required
@require_POST
def deal_action(request, inquiry_id):
    inquiry = get_object_or_404(ListingInquiry, id=inquiry_id)
    seller, buyer = inquiry.listing.seller, inquiry.sender
    action = request.POST.get("action")
    if request.user == seller and action == "done":
        Deal.objects.get_or_create(inquiry=inquiry)
    elif request.user == buyer:
        waiting = Deal.objects.filter(inquiry=inquiry, confirmed_at__isnull=True)
        if action == "confirm":
            waiting.update(confirmed_at=timezone.now())
        elif action == "decline":
            waiting.delete()
    return redirect("conversation", inquiry_id=inquiry.id)


@login_required
@require_POST
def rate_deal(request, deal_id):
    deal = get_object_or_404(Deal, id=deal_id, confirmed_at__isnull=False)
    seller, buyer = deal.inquiry.listing.seller, deal.inquiry.sender
    if request.user not in (seller, buyer):
        return redirect("dashboard")
    try:
        stars = [int(request.POST[f"q{i}"]) for i in (1, 2, 3)]
    except (KeyError, ValueError):
        stars = []
    if len(stars) == 3 and all(1 <= s <= 5 for s in stars):
        Rating.objects.get_or_create(
            deal=deal, rater=request.user,
            defaults={
                "ratee": buyer if request.user == seller else seller,
                "q1": stars[0], "q2": stars[1], "q3": stars[2],
                "score": sum(stars) / 3,
                "comment": request.POST.get("comment", "").strip()[:300],
            },
        )
        messages.success(request, "Thanks for your rating.")
    return _back(request)


@login_required
@require_POST
def report_review(request, rating_id):
    rating = get_object_or_404(Rating, id=rating_id, ratee=request.user)
    rating.reported = True
    rating.save(update_fields=["reported"])
    messages.success(request, "Review sent to the admin.")
    return redirect("profile", user_id=request.user.id)


@login_required
def profile(request, user_id):
    person = get_object_or_404(User, id=user_id, is_active=True)
    ratings = visible_ratings(person)
    as_seller = ratings.filter(deal__inquiry__listing__seller=person)
    deals = Deal.objects.filter(inquiry__listing__seller=person, confirmed_at__isnull=False).count()
    average = as_seller.aggregate(a=Avg("score"))["a"]
    return render(request, "core/profile.html", {
        "person": person,
        "average": average,
        "count": as_seller.count(),
        "deals": deals,
        "trusted": deals >= 5 and (average or 0) >= 4.5,
        "buyer_average": ratings.filter(deal__inquiry__sender=person).aggregate(a=Avg("score"))["a"],
        "reviews": ratings.select_related("rater"),
        "listings": person.listings.filter(is_active=True, is_sold=False),
    })
