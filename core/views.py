import json
import time
import requests as _requests
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth import login as django_login
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden, JsonResponse
from django.db.models import Q
from decimal import Decimal, InvalidOperation
from .models import Listing, ListingInquiry, Message
from django import forms
from django.core.exceptions import ValidationError

def _bad_image(f):
    if not f:
        return False
    try:
        forms.ImageField().clean(f)
        return False
    except ValidationError:
        return True
# ---------------------------------------------------------------------------
# Firebase ID-token verification WITHOUT a service account.
# Uses Google's public JWK endpoint + PyJWT — no firebase-admin credentials
# needed at all.
# ---------------------------------------------------------------------------
import jwt as _pyjwt
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from cryptography import x509

FIREBASE_PROJECT_ID = 'marget-2010d'
_GOOGLE_CERTS_URL = 'https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com'
_cert_cache = {}  # {kid: public_key_pem, '_expires': timestamp}


def _get_google_certs():
    """Fetch (and cache) Google's public signing certs for Firebase tokens."""
    global _cert_cache
    now = time.time()
    if _cert_cache.get('_expires', 0) > now:
        return _cert_cache

    resp = _requests.get(_GOOGLE_CERTS_URL, timeout=5)
    resp.raise_for_status()
    certs = resp.json()
    # Cache until the Cache-Control max-age expires
    cache_control = resp.headers.get('Cache-Control', '')
    max_age = 3600  # default 1 h
    for part in cache_control.split(','):
        part = part.strip()
        if part.startswith('max-age='):
            try:
                max_age = int(part.split('=')[1])
            except ValueError:
                pass
    certs['_expires'] = now + max_age
    _cert_cache = certs
    return certs


def _verify_firebase_token(id_token: str) -> dict:
    """
    Verify a Firebase ID token using Google's public certs.
    Returns the decoded payload dict on success, raises ValueError on failure.
    """
    try:
        header = _pyjwt.get_unverified_header(id_token)
    except _pyjwt.DecodeError as exc:
        raise ValueError(f'Malformed token: {exc}') from exc

    kid = header.get('kid')
    if not kid:
        raise ValueError('Token header missing "kid"')

    certs = _get_google_certs()
    cert_pem = certs.get(kid)
    if not cert_pem:
        raise ValueError(f'Unknown signing key: {kid}')

    # Google's endpoint returns X.509 certificates, while PyJWT's RSA
    # verifier needs the public key contained inside the certificate.
    try:
        certificate = x509.load_pem_x509_certificate(cert_pem.encode('utf-8'))
        public_key = certificate.public_key()
        if not isinstance(public_key, RSAPublicKey):
            raise ValueError('Firebase signing certificate is not an RSA key')
        public_key_pem = public_key.public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    except (ValueError, TypeError) as exc:
        raise ValueError('Could not read Firebase signing certificate') from exc

    try:
        payload = _pyjwt.decode(
            id_token,
            public_key_pem,
            algorithms=['RS256'],
            audience=FIREBASE_PROJECT_ID,
            options={'verify_exp': True},
        )
    except _pyjwt.ExpiredSignatureError:
        raise ValueError('Token has expired')
    except _pyjwt.InvalidTokenError as exc:
        raise ValueError(f'Invalid token: {exc}') from exc

    # Extra Firebase-specific checks
    iss = payload.get('iss', '')
    if iss != f'https://securetoken.google.com/{FIREBASE_PROJECT_ID}':
        raise ValueError(f'Invalid issuer: {iss}')

    if not payload.get('sub'):
        raise ValueError('Token missing "sub" claim')

    return payload


# ---------------------------------------------------------------------------
# Public / landing views
# ---------------------------------------------------------------------------

def home(request):
    """Show the marketplace landing page or the signed-in dashboard at /."""
    if request.user.is_authenticated:
        return dashboard(request)
    return render(request, 'core/landing.html')


def _welcome_name(user):
    """Pick a friendly greeting name, falling back to the email's local part."""
    if user.first_name:
        return user.first_name
    email_name = (user.email or '').split('@', 1)[0]
    if email_name:
        return email_name.replace('.', ' ').replace('_', ' ').replace('-', ' ').title()
    return user.username


# ---------------------------------------------------------------------------
# Authentication views
# ---------------------------------------------------------------------------

@receiver(user_logged_in)
def _flag_role_popup(sender, request, user, **kwargs):
    """Runs on every login: password, register and Google."""
    request.session['show_role_popup'] = True


def register(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email or not password:
            messages.error(request, 'Please fill in all required fields.')

        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')

        elif User.objects.filter(username=username).exists():
            messages.error(request, 'This username is already taken.')

        elif User.objects.filter(email=email).exists():
            messages.error(request, 'This email is already registered.')

        elif len(password) < 8:
            messages.error(request, 'Password must contain at least 8 characters.')

        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
            )
            login(request, user)
            return redirect('dashboard')

    return render(request, 'core/register.html')


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'core/login.html')


@login_required
def user_logout(request):
    logout(request)
    return redirect('home')


# ---------------------------------------------------------------------------
# Firebase-based Google Sign-In
# ---------------------------------------------------------------------------

@csrf_exempt
def firebase_auth_view(request):
    """
    POST endpoint: verifies a Firebase Google ID token (using Google's public
    certs — no service account required) and creates/logs in the Django user.
    Returns JSON: {"success": true, "redirect": "/dashboard/"} or {"error": "..."}
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    try:
        data = json.loads(request.body)
        id_token = data.get('id_token', '')

        if not id_token:
            return JsonResponse({'error': 'No ID token provided'}, status=400)

        # Verify the token using Google's public certs (no service account needed)
        decoded_token = _verify_firebase_token(id_token)

        email = decoded_token.get('email', '')
        name = decoded_token.get('name', '')

        if not email:
            return JsonResponse({'error': 'No email in token'}, status=400)
        if not decoded_token.get('email_verified', False):
            return JsonResponse({'error': 'Google has not verified this email address.'}, status=401)

        # Get or create Django user
        user = User.objects.filter(email=email).first()
        if user is not None and user.has_usable_password():
            if user.is_staff:
                return JsonResponse({'error': 'Admin accounts must sign in with a password.'}, status=409)
            # Google has verified the owner. Remove the old password, which
            # may have been set by someone else using this email address.
            user.set_unusable_password()
            user.save(update_fields=['password'])

        if user is None:
            base_username = (
                email.split('@')[0]
                .replace('.', '_')
                .replace('-', '_')[:30]
            )
            username = base_username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f'{base_username}_{counter}'
                counter += 1

            user = User.objects.create_user(
                username=username,
                email=email,
                password=None,  # Firebase-only account — no password needed
            )
            if name:
                parts = name.split(' ', 1)
                user.first_name = parts[0]
                if len(parts) > 1:
                    user.last_name = parts[1]
                user.save()

        # Create Django session
        django_login(request, user, backend='django.contrib.auth.backends.ModelBackend')

        return JsonResponse({'success': True, 'redirect': reverse('dashboard')})

    except ValueError as exc:
        return JsonResponse({'error': str(exc)}, status=401)
    except Exception as exc:
        return JsonResponse({'error': f'Server error: {exc}'}, status=500)


# ---------------------------------------------------------------------------
# Dashboard (authenticated home)
# ---------------------------------------------------------------------------

@login_required(login_url='login')
def dashboard(request):
    # Recent 6 active listings
    listings = Listing.objects.filter(is_active=True, is_sold=False).select_related('seller')[:6]

    # Unread messages count
    unread_messages_count = Message.objects.filter(
        is_read=False,
    ).filter(
        Q(inquiry__sender=request.user) | Q(inquiry__listing__seller=request.user)
    ).exclude(sender=request.user).count()

    return render(request, 'core/dashboard.html', {
        'listings': listings,
        'unread_messages_count': unread_messages_count,
        'welcome_name': _welcome_name(request.user),
        # pop() removes the flag, so a refresh will not show it again
        'show_role_popup': request.session.pop('show_role_popup', False),
    })


# ---------------------------------------------------------------------------
# Browse listings (authenticated)
# ---------------------------------------------------------------------------

@login_required(login_url='login')
def browse(request):
    listings = Listing.objects.filter(is_active=True, is_sold=False).select_related('seller')

    search_query = request.GET.get('q', '').strip()
    selected_type = request.GET.get('type', '').strip()
    selected_category = request.GET.get('category', '').strip()

    # Search listing titles, descriptions, categories, and sellers
    if search_query:
        listings = listings.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(category__icontains=search_query)
            | Q(seller__username__icontains=search_query)
        )

    # Filter by listing type
    if selected_type in ['service', 'resource']:
        listings = listings.filter(listing_type=selected_type)
    else:
        selected_type = ''

    # Filter by category
    if selected_category:
        listings = listings.filter(category__iexact=selected_category)

    categories = (
        Listing.objects.filter(is_active=True, is_sold=False)
        .values_list('category', flat=True)
        .distinct()
        .order_by('category')
    )

    # Unread messages for the navbar dot
    unread_messages_count = Message.objects.filter(
        is_read=False,
    ).filter(
        Q(inquiry__sender=request.user)
        | Q(inquiry__listing__seller=request.user)
    ).exclude(
        sender=request.user
    ).count()

    context = {
        'listings': listings,
        'search_query': search_query,
        'selected_type': selected_type,
        'selected_category': selected_category,
        'categories': categories,
        'unread_messages_count': unread_messages_count,
    }

    return render(request, 'core/home.html', context)


# ---------------------------------------------------------------------------
# Listing management
# ---------------------------------------------------------------------------

@login_required(login_url='login')
def create_listing(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        listing_type = request.POST.get('listing_type', '').strip()
        category = request.POST.get('category', '').strip()
        price_text = request.POST.get('price', '0').strip()

        # Check required fields
        if not title or not description or not category:
            messages.error(request, 'Please fill in all required fields.')

        elif listing_type not in ['service', 'resource']:
            messages.error(request, 'Please select a valid listing type.')
        elif _bad_image(request.FILES.get('image')):
            messages.error(request, 'Please upload a valid image file.')
        else:
            try:
                price = Decimal(price_text)

                if not price.is_finite() or price < 0:
                    messages.error(request, 'Price cannot be negative.')

                elif price.as_tuple().exponent < -2:
                    messages.error(
                        request,
                        'Price can have a maximum of two decimal places.',
                    )

                elif price > Decimal('999999.99'):
                    messages.error(request, 'The price is too high.')

                else:
                    listing = Listing.objects.create(
                        title=title,
                        description=description,
                        listing_type=listing_type,
                        category=category,
                        price=price,
                        seller=request.user,
                    )

                    image = request.FILES.get('image')
                    if image:
                        listing.image = image
                        listing.save()

                    messages.success(
                        request,
                        'Your listing has been published successfully!',
                    )
                    return redirect('home')

            except (InvalidOperation, ValueError):
                messages.error(request, 'Please enter a valid price.')

    return render(request, 'core/create_listing.html')


@login_required(login_url='login')
def my_listings(request):
    listings = Listing.objects.filter(
        seller=request.user
    ).order_by('-created_at')

    return render(
        request,
        'core/my_listings.html',
        {'listings': listings},
    )


@login_required(login_url='login')
def edit_listing(request, listing_id):
    listing = get_object_or_404(
        Listing,
        id=listing_id,
        seller=request.user,
    )

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        listing_type = request.POST.get('listing_type', '').strip()
        category = request.POST.get('category', '').strip()
        price_text = request.POST.get('price', '').strip()

        form_data = {
            'title': title,
            'description': description,
            'listing_type': listing_type,
            'category': category,
            'price': price_text,
        }

        if not title or not description or not category or not price_text:
            messages.error(request, 'Please fill in all required fields.')

        elif listing_type not in ['service', 'resource']:
            messages.error(request, 'Please select a valid listing type.')

        elif _bad_image(request.FILES.get('image')):
            messages.error(request, 'Please upload a valid image file.')
        else:
            try:
                price = Decimal(price_text)

                if not price.is_finite() or price < 0:
                    messages.error(request, 'Price cannot be negative.')

                elif price.as_tuple().exponent < -2:
                    messages.error(
                        request,
                        'Price can have a maximum of two decimal places.',
                    )

                elif price > Decimal('999999.99'):
                    messages.error(request, 'The price is too high.')

                else:
                    listing.title = title
                    listing.description = description
                    listing.listing_type = listing_type
                    listing.category = category
                    listing.price = price

                    image = request.FILES.get('image')
                    if image:
                        listing.image = image

                    if request.POST.get('remove_image') == '1':
                        listing.image = None

                    listing.save()

                    messages.success(
                        request,
                        'Your listing has been updated successfully!',
                    )
                    return redirect('my_listings')

            except (InvalidOperation, ValueError):
                messages.error(request, 'Please enter a valid price.')

        return render(
            request,
            'core/edit_listing.html',
            {'listing': listing, 'form_data': form_data},
        )

    return render(
        request,
        'core/edit_listing.html',
        {'listing': listing},
    )


@login_required(login_url='login')
def delete_listing(request, listing_id):
    if request.method == 'POST':
        listing = get_object_or_404(
            Listing,
            id=listing_id,
            seller=request.user,
        )

        listing.delete()
        messages.success(request, 'Your listing has been deleted.')

    return redirect('my_listings')


def listing_detail(request, listing_id):
    listing = get_object_or_404(
        Listing.objects.select_related('seller'),
        id=listing_id,
        is_active=True,
    )

    return render(
        request,
        'core/listing_detail.html',
        {'listing': listing},
    )


# ---------------------------------------------------------------------------
# Messaging / inquiries
# ---------------------------------------------------------------------------

@login_required(login_url='login')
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
            'You cannot contact yourself about your own listing.',
        )
        return redirect('listing_detail', listing_id=listing.id)

    if request.method == 'POST':
        message_text = request.POST.get('message', '').strip()

        if not message_text:
            messages.error(request, 'Please enter a message.')

        elif len(message_text) > 3000:
            messages.error(
                request,
                'Your message must be 3000 characters or fewer.',
            )

        else:
            # Reuse the existing conversation for this buyer and listing.
            inquiry = ListingInquiry.objects.filter(
                listing=listing,
                sender=request.user,
            ).order_by('created_at', 'id').first()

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

            messages.success(request, 'Your message has been sent.')

            return redirect('conversation', inquiry_id=inquiry.id)

    return render(
        request,
        'core/contact_seller.html',
        {'listing': listing},
    )


@login_required(login_url='login')
def seller_inbox(request):
    inquiries = ListingInquiry.objects.filter(
        listing__seller=request.user
    ).select_related('listing', 'sender')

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
        'core/seller_inbox.html',
        {'inquiries': inquiries, 'unread_messages_count': unread_messages_count},
    )


@login_required(login_url='login')
def my_sent_inquiries(request):
    inquiries = ListingInquiry.objects.filter(
        Q(sender=request.user) |
        Q(listing__seller=request.user)
    ).select_related(
        'listing', 'sender', 'listing__seller'
    ).distinct().order_by('-created_at')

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

        latest_message = inquiry.messages.order_by('-created_at', '-id').first()

        inquiry.preview_text = (
            latest_message.body if latest_message else inquiry.message
        )

    return render(
        request,
        'core/my_sent_inquiries.html',
        {
            'inquiries': inquiries,
            'unread_messages_count': unread_messages_count,
        },
    )


@login_required(login_url='login')
@require_POST
def delete_inquiry(request, inquiry_id):
    inquiry = get_object_or_404(
        ListingInquiry,
        id=inquiry_id,
        listing__seller=request.user,
    )

    inquiry.delete()
    messages.success(request, 'Inquiry deleted.')
    return redirect('seller_inbox')


@login_required(login_url='login')
def conversation(request, inquiry_id):
    # Only the original buyer or the listing's seller can access this conversation.
    inquiry = get_object_or_404(
        ListingInquiry.objects.select_related(
            'listing', 'sender', 'listing__seller'
        ).filter(
            Q(sender=request.user) |
            Q(listing__seller=request.user)
        ),
        id=inquiry_id,
    )

    is_seller = inquiry.listing.seller_id == request.user.id

    if request.method == 'POST':
        body = request.POST.get('body', '').strip()

        if not body:
            messages.error(request, 'Please enter a message.')
        elif len(body) > 3000:
            messages.error(
                request,
                'Your message cannot exceed 3000 characters.',
            )
        else:
            Message.objects.create(
                inquiry=inquiry,
                sender=request.user,
                body=body,
            )
            messages.success(request, 'Message sent successfully.')
            return redirect('conversation', inquiry_id=inquiry.id)

    # Mark messages from the other participant as read.
    Message.objects.filter(
        inquiry=inquiry,
        is_read=False,
    ).exclude(
        sender=request.user,
    ).update(is_read=True)

    conversation_messages = inquiry.messages.select_related('sender').all()

    return render(
        request,
        'core/conversation.html',
        {
            'inquiry': inquiry,
            'conversation_messages': conversation_messages,
            'is_seller': is_seller,
        },
    )