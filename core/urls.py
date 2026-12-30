
from django.urls import path, reverse_lazy
from django.contrib.auth import views as auth_views
from . import safety, trust, views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.user_login, name="login"),
    path("logout/", views.user_logout, name="logout"),

    # Password reset (built into Django)
    path("password-reset/", auth_views.PasswordResetView.as_view(
        template_name="core/reset/form.html",
        email_template_name="core/reset/email.txt",
        subject_template_name="core/reset/subject.txt",
        success_url=reverse_lazy("password_reset_done"),
    ), name="password_reset"),
    path("password-reset/sent/", auth_views.PasswordResetDoneView.as_view(
        template_name="core/reset/sent.html",
    ), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name="core/reset/confirm.html",
        success_url=reverse_lazy("password_reset_complete"),
    ), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(
        template_name="core/reset/complete.html",
    ), name="password_reset_complete"),

    path("listings/<int:listing_id>/report/", safety.report_listing, name="report_listing"),
    path("listings/<int:listing_id>/sold/", safety.toggle_sold, name="toggle_sold"),
    path("users/<int:user_id>/block/", safety.toggle_block, name="toggle_block"),

    path("inquiries/<int:inquiry_id>/deal/", trust.deal_action, name="deal_action"),
    path("deals/<int:deal_id>/rate/", trust.rate_deal, name="rate_deal"),
    path("reviews/<int:rating_id>/report/", trust.report_review, name="report_review"),
    path("users/<int:user_id>/", trust.profile, name="profile"),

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
        safety.guard_contact(views.contact_seller),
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
        safety.guard_conversation(views.conversation),
        name="conversation",
    ),
]
