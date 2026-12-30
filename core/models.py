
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
    is_sold = models.BooleanField(default=False)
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


class Report(models.Model):
    REASONS = [
        ("scam", "Scam or fraud"),
        ("banned", "Banned item (exam paper, pirated book)"),
        ("abuse", "Offensive content"),
        ("other", "Something else"),
    ]
    listing = models.ForeignKey(Listing, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reports_made")
    reason = models.CharField(max_length=20, choices=REASONS)
    details = models.TextField(max_length=500, blank=True)
    resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["resolved", "-created_at"]
        constraints = [models.UniqueConstraint(fields=["listing", "reporter"], name="one_report_each")]


class Block(models.Model):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocks_made")
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocks_received")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["blocker", "blocked"], name="one_block_each")]


class Deal(models.Model):
    inquiry = models.OneToOneField(ListingInquiry, on_delete=models.CASCADE, related_name="deal")
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Deal: {self.inquiry.listing.title}"


class Rating(models.Model):
    deal = models.ForeignKey(Deal, on_delete=models.CASCADE, related_name="ratings")
    rater = models.ForeignKey(User, on_delete=models.CASCADE, related_name="ratings_given")
    ratee = models.ForeignKey(User, on_delete=models.CASCADE, related_name="ratings_received")
    q1 = models.PositiveSmallIntegerField()
    q2 = models.PositiveSmallIntegerField()
    q3 = models.PositiveSmallIntegerField()
    score = models.FloatField()
    comment = models.TextField(max_length=300, blank=True)
    reported = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["deal", "rater"], name="one_rating_each")]
