
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Listing, ListingInquiry, Message
from decimal import Decimal, InvalidOperation
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden





def home(request):
    listings = Listing.objects.filter(
        is_active=True
    ).select_related("seller")

    search_query = request.GET.get("q", "").strip()
    selected_type = request.GET.get("type", "").strip()
    selected_category = request.GET.get("category", "").strip()

    # Search listing titles, descriptions, categories, and sellers
    if search_query:
        listings = listings.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(category__icontains=search_query)
            | Q(seller__username__icontains=search_query)
        )

    # Filter by listing type
    if selected_type in ["service", "resource"]:
        listings = listings.filter(listing_type=selected_type)
    else:
        selected_type = ""

    # Filter by category
    if selected_category:
        listings = listings.filter(category__iexact=selected_category)

    categories = (
        Listing.objects.filter(is_active=True)
        .values_list("category", flat=True)
        .distinct()
        .order_by("category")
    )

    # Unread messages for the navbar dot (only for logged-in users)
    unread_messages_count = 0
    if request.user.is_authenticated:
        unread_messages_count = Message.objects.filter(
            is_read=False,
        ).filter(
            Q(inquiry__sender=request.user)
            | Q(inquiry__listing__seller=request.user)
        ).exclude(
            sender=request.user
        ).count()

    context = {
        "listings": listings,
        "search_query": search_query,
        "selected_type": selected_type,
        "selected_category": selected_category,
        "categories": categories,
        "unread_messages_count": unread_messages_count,
    }

    return render(request, "core/home.html", context)


def register(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if not username or not email or not password:
            messages.error(request, "Please fill in all required fields.")

        elif password != confirm_password:
            messages.error(request, "Passwords do not match.")

        elif User.objects.filter(username=username).exists():
            messages.error(request, "This username is already taken.")

        elif User.objects.filter(email=email).exists():
            messages.error(request, "This email is already registered.")

        elif len(password) < 8:
            messages.error(request, "Password must contain at least 8 characters.")

        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            login(request, user)
            return redirect("home")

    return render(request, "core/register.html")


def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "core/login.html")


@login_required
def user_logout(request):
    if request.method == "POST":
        logout(request)
        return redirect("home")

    return redirect("home")


@login_required(login_url="login")
def create_listing(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        listing_type = request.POST.get("listing_type", "").strip()
        category = request.POST.get("category", "").strip()
        price_text = request.POST.get("price", "0").strip()

        # Check required fields
        if not title or not description or not category:
            messages.error(request, "Please fill in all required fields.")

        elif listing_type not in ["service", "resource"]:
            messages.error(request, "Please select a valid listing type.")

        else:
            try:
                price = Decimal(price_text)

                if not price.is_finite() or price < 0:
                    messages.error(request, "Price cannot be negative.")

                elif price.as_tuple().exponent < -2:
                    messages.error(
                        request,
                        "Price can have a maximum of two decimal places."
                    )

                elif price > Decimal("999999.99"):
                    messages.error(request, "The price is too high.")

                else:
                    listing = Listing.objects.create(
                        title=title,
                        description=description,
                        listing_type=listing_type,
                        category=category,
                        price=price,
                        seller=request.user,
                    )

                    image = request.FILES.get("image")
                    if image:
                        listing.image = image
                        listing.save()

                    messages.success(
                        request,
                        "Your listing has been published successfully!"
                    )
                    return redirect("home")

            except (InvalidOperation, ValueError):
                messages.error(request, "Please enter a valid price.")

    return render(request, "core/create_listing.html")


@login_required(login_url="login")
def my_listings(request):
    listings = Listing.objects.filter(
        seller=request.user
    ).order_by("-created_at")

    return render(
        request,
        "core/my_listings.html",
        {"listings": listings},
    )


@login_required(login_url="login")
def edit_listing(request, listing_id):
    listing = get_object_or_404(
        Listing,
        id=listing_id,
        seller=request.user,
    )

    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        description = request.POST.get("description", "").strip()
        listing_type = request.POST.get("listing_type", "").strip()
        category = request.POST.get("category", "").strip()
        price_text = request.POST.get("price", "").strip()

        form_data = {
            "title": title,
            "description": description,
            "listing_type": listing_type,
            "category": category,
            "price": price_text,
        }

        if not title or not description or not category or not price_text:
            messages.error(request, "Please fill in all required fields.")

        elif listing_type not in ["service", "resource"]:
            messages.error(request, "Please select a valid listing type.")

        else:
            try:
                price = Decimal(price_text)

                if not price.is_finite() or price < 0:
                    messages.error(request, "Price cannot be negative.")

                elif price.as_tuple().exponent < -2:
                    messages.error(
                        request,
                        "Price can have a maximum of two decimal places.",
                    )

                elif price > Decimal("999999.99"):
                    messages.error(request, "The price is too high.")

                else:
                    listing.title = title
                    listing.description = description
                    listing.listing_type = listing_type
                    listing.category = category
                    listing.price = price

                    image = request.FILES.get("image")
                    if image:
                        listing.image = image

                    if request.POST.get("remove_image") == "1":
                        listing.image = None

                    listing.save()

                    messages.success(
                        request,
                        "Your listing has been updated successfully!",
                    )
                    return redirect("my_listings")

            except (InvalidOperation, ValueError):
                messages.error(request, "Please enter a valid price.")

        return render(
            request,
            "core/edit_listing.html",
            {"listing": listing, "form_data": form_data},
        )

    return render(
        request,
        "core/edit_listing.html",
        {"listing": listing},
    )


@login_required(login_url="login")
def delete_listing(request, listing_id):
    if request.method == "POST":
        listing = get_object_or_404(
            Listing,
            id=listing_id,
            seller=request.user,
        )

        listing.delete()
        messages.success(request, "Your listing has been deleted.")

    return redirect("my_listings")


def listing_detail(request, listing_id):
    listing = get_object_or_404(
        Listing.objects.select_related("seller"),
        id=listing_id,
        is_active=True,
    )

    return render(
        request,
        "core/listing_detail.html",
        {"listing": listing},
    )



@login_required(login_url="login")
def contact_seller(request, listing_id):
    listing = get_object_or_404(
        Listing,
        id=listing_id,
        is_active=True,
    )

    # A seller cannot contact themselves.
    if listing.seller_id == request.user.id:
        messages.error(
            request,
            "You cannot contact yourself about your own listing."
        )
        return redirect("listing_detail", listing_id=listing.id)

    if request.method == "POST":
        message_text = request.POST.get("message", "").strip()

        if not message_text:
            messages.error(request, "Please enter a message.")

        elif len(message_text) > 3000:
            messages.error(
                request,
                "Your message must be 3000 characters or fewer."
            )

        else:
            # Reuse the existing conversation for this buyer and listing.
            inquiry = ListingInquiry.objects.filter(
                listing=listing,
                sender=request.user,
            ).order_by("created_at", "id").first()

            if inquiry is None:
                # First contact: create the conversation.
                inquiry = ListingInquiry.objects.create(
                    listing=listing,
                    sender=request.user,
                    message=message_text,
                )
            else:
                # Existing conversation: add a message instead of
                # creating another inbox conversation.
                Message.objects.create(
                    inquiry=inquiry,
                    sender=request.user,
                    body=message_text,
                )

            messages.success(
                request,
                "Your message has been sent."
            )

            return redirect(
                "conversation",
                inquiry_id=inquiry.id,
            )

    return render(
        request,
        "core/contact_seller.html",
        {"listing": listing},
    )



@login_required(login_url="login")
def seller_inbox(request):
    inquiries = ListingInquiry.objects.filter(
        listing__seller=request.user
    ).select_related("listing", "sender")

    # Mark messages as read only when their seller opens the inbox.
    ListingInquiry.objects.filter(
        listing__seller=request.user,
        is_read=False,
    ).update(is_read=True)

    unread_messages_count = Message.objects.filter(
    inquiry__listing__seller=request.user,
    is_read=False,
    ).exclude(sender=request.user).count()

    return render(
        request,
        "core/seller_inbox.html",
        {"inquiries": inquiries, "unread_messages_count": unread_messages_count},
    )



@login_required(login_url="login")
def my_sent_inquiries(request):
    inquiries = ListingInquiry.objects.filter(
        Q(sender=request.user) |
        Q(listing__seller=request.user)
    ).select_related(
        "listing", "sender", "listing__seller"
    ).distinct().order_by("-created_at")

    unread_messages_count = Message.objects.filter(
        is_read=False
    ).filter(
        Q(inquiry__sender=request.user) |
        Q(inquiry__listing__seller=request.user)
    ).exclude(
        sender=request.user
    ).count()

    for inquiry in inquiries:
        inquiry.is_buyer = inquiry.sender_id == request.user.id

        if inquiry.is_buyer:
            inquiry.other_person = inquiry.listing.seller
        else:
            inquiry.other_person = inquiry.sender

        inquiry.unread_count = inquiry.messages.filter(
            is_read=False
        ).exclude(sender=request.user).count()

        # The seller must also see an unread original inquiry.
        if not inquiry.is_buyer and not inquiry.is_read:
            inquiry.unread_count += 1

        latest_message = inquiry.messages.order_by(
            "-created_at", "-id"
        ).first()

        inquiry.preview_text = (
            latest_message.body if latest_message else inquiry.message
        )

    return render(
        request,
        "core/my_sent_inquiries.html",
        {
            "inquiries": inquiries,
            "unread_messages_count": unread_messages_count,
        },
    )


@login_required(login_url="login")
@require_POST
def delete_inquiry(request, inquiry_id):
    inquiry = get_object_or_404(
        ListingInquiry,
        id=inquiry_id,
        listing__seller=request.user,
    )

    inquiry.delete()
    messages.success(request, "Inquiry deleted.")
    return redirect("seller_inbox")


@login_required(login_url="login")
def conversation(request, inquiry_id):
    # Only the original buyer or the listing's seller can access this conversation.
    inquiry = get_object_or_404(
        ListingInquiry.objects.select_related(
            "listing", "sender", "listing__seller"
        ).filter(
            Q(sender=request.user) |
            Q(listing__seller=request.user)
        ),
        id=inquiry_id,
    )

    is_seller = inquiry.listing.seller_id == request.user.id

    if request.method == "POST":
        body = request.POST.get("body", "").strip()

        if not body:
            messages.error(request, "Please enter a message.")
        elif len(body) > 3000:
            messages.error(
                request,
                "Your message cannot exceed 3000 characters."
            )
        else:
            Message.objects.create(
                inquiry=inquiry,
                sender=request.user,
                body=body,
            )
            messages.success(request, "Message sent successfully.")
            return redirect("conversation", inquiry_id=inquiry.id)

    # Mark messages from the other participant as read.
    Message.objects.filter(
        inquiry=inquiry,
        is_read=False,
    ).exclude(
        sender=request.user,
    ).update(is_read=True)

    conversation_messages = inquiry.messages.select_related(
        "sender"
    ).all()

    return render(
        request,
        "core/conversation.html",
        {
            "inquiry": inquiry,
            "conversation_messages": conversation_messages,
            "is_seller": is_seller,
        },
    )
