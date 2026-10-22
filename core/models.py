
from django.db import models
from django.contrib.auth.models import User


class Listing(models.Model):

    LISTING_TYPES = [
        ("service", "Service"),
        ("resource", "Study Resource"),
    ]

    title = models.CharField(max_length=150)
    description = models.TextField()
    listing_type = models.CharField(
        max_length=20,
        choices=LISTING_TYPES
    )
    category = models.CharField(max_length=100)
    price = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0
    )
    seller = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="listings"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    image = models.ImageField(
        upload_to="listings/",
        blank=True,
        null=True,
    )

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["-created_at"]


class ListingInquiry(models.Model):
    listing = models.ForeignKey(
        Listing,
        on_delete=models.CASCADE,
        related_name="inquiries",
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_listing_inquiries",
    )
    message = models.TextField(max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)


class Message(models.Model):
    inquiry = models.ForeignKey(
        ListingInquiry,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="marketplace_messages"
    )
    body = models.TextField(max_length=3000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"Message from {self.sender.username}"
