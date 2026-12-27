
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),

    # New views
    path("dashboard/", views.dashboard, name="dashboard"),
    path("browse/", views.browse, name="browse"),
    path("auth/firebase/", views.firebase_auth_view, name="firebase_auth"),

    path(
        "listings/create/",
        views.create_listing,
        name="create_listing",
    ),

    path(
        "my-listings/",
        views.my_listings,
        name="my_listings",
    ),

    path(
        "listings/<int:listing_id>/edit/",
        views.edit_listing,
        name="edit_listing",
    ),

    path(
        "listings/<int:listing_id>/delete/",
        views.delete_listing,
        name="delete_listing",
    ),

    path(
        "listings/<int:listing_id>/",
        views.listing_detail,
        name="listing_detail",
    ),

    path(
        "listings/<int:listing_id>/contact/",
        views.contact_seller,
        name="contact_seller",
    ),

    path(
        "inbox/",
        views.seller_inbox,
        name="seller_inbox",
    ),

    path(
        "sent-inquiries/",
        views.my_sent_inquiries,
        name="my_sent_inquiries",
    ),

    path(
        "inquiries/<int:inquiry_id>/delete/",
        views.delete_inquiry,
        name="delete_inquiry",
    ),

    path(
        "inquiries/<int:inquiry_id>/conversation/",
        views.conversation,
        name="conversation",
    ),
]
