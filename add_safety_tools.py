"""Run once from the project root (the folder with manage.py), then delete."""
from pathlib import Path

plan = {}  # nothing is saved unless every edit succeeds


def read(name):
    return plan.get(name) or Path(name).read_text(encoding='utf-8')


def edit(name, old, new, every=False):
    s = read(name)
    if old not in s:
        raise SystemExit(f'Stopped, nothing changed. Unexpected text in {name}: {old[:50]!r}')
    plan[name] = s.replace(old, new) if every else s.replace(old, new, 1)


if 'class Report(' in read('core/models.py'):
    raise SystemExit('Already installed.')

# Database
edit('core/models.py', '    is_active = models.BooleanField(default=True)\n',
     '    is_active = models.BooleanField(default=True)\n    is_sold = models.BooleanField(default=False)\n')
plan['core/models.py'] = read('core/models.py') + '''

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
'''

plan['core/safety.py'] = '''from functools import wraps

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
'''

plan['core/templatetags/__init__.py'] = '\n'
plan['core/templatetags/safety_tags.py'] = '''from django import template

from core.models import Block
from core.safety import blocked_between

register = template.Library()


@register.filter
def has_blocked(user, other):
    return Block.objects.filter(blocker=user, blocked=other).exists()


@register.filter
def is_blocked_with(user, other):
    return blocked_between(user, other)
'''

plan['templates/core/block_button.html'] = '''{% load safety_tags %}
<form method="post" action="{% url 'toggle_block' other.id %}" style="margin-top:10px;">
  {% csrf_token %}
  <input type="hidden" name="next" value="{{ request.path }}">
  <button type="submit" class="mg-btn mg-btn-ghost" style="padding:7px 14px;font-size:13px;">
    {% if request.user|has_blocked:other %}Unblock{% else %}Block{% endif %} {{ other.username }}
  </button>
</form>
'''

# URLs
edit('core/urls.py', 'from . import views\n', 'from . import safety, views\n')
edit('core/urls.py', '        views.contact_seller,\n', '        safety.guard_contact(views.contact_seller),\n')
edit('core/urls.py', '        views.conversation,\n', '        safety.guard_conversation(views.conversation),\n')
edit('core/urls.py', '    # New views\n', '''    path("listings/<int:listing_id>/report/", safety.report_listing, name="report_listing"),
    path("listings/<int:listing_id>/sold/", safety.toggle_sold, name="toggle_sold"),
    path("users/<int:user_id>/block/", safety.toggle_block, name="toggle_block"),

    # New views
''')

# Hide sold items from the dashboard and marketplace
s = read('core/views.py')
a, b = s.index('def dashboard(request):'), s.index('def create_listing(request):')
plan['core/views.py'] = s[:a] + s[a:b].replace('filter(is_active=True)', 'filter(is_active=True, is_sold=False)') + s[b:]

# Listing page
page = 'templates/core/listing_detail.html'
edit(page, '      {% else %}\n        <a href="{% url \'contact_seller\' listing.id %}"',
     '''      {% elif listing.is_sold %}
        <p style="text-align:center;font-weight:600;">Sold</p>
      {% else %}
        <a href="{% url 'contact_seller' listing.id %}"''')
edit(page, '  </aside>\n', '''    {% if user.is_authenticated and user != listing.seller %}
      <details style="margin-top:16px;">
        <summary style="cursor:pointer;font-size:13px;color:var(--muted);">Report this listing</summary>
        <form method="post" action="{% url 'report_listing' listing.id %}" style="margin-top:10px;">
          {% csrf_token %}
          <select class="mg-input" name="reason" required aria-label="Reason">
            <option value="">Choose a reason</option>
            <option value="scam">Scam or fraud</option>
            <option value="banned">Banned item (exam paper, pirated book)</option>
            <option value="abuse">Offensive content</option>
            <option value="other">Something else</option>
          </select>
          <textarea class="mg-textarea" name="details" maxlength="500" placeholder="Details (optional)" style="margin-top:8px;"></textarea>
          <button type="submit" class="mg-btn mg-btn-danger" style="margin-top:8px;">Send report</button>
        </form>
      </details>
      {% include "core/block_button.html" with other=listing.seller %}
    {% endif %}
  </aside>
''')

# My listings
page = 'templates/core/my_listings.html'
edit(page, '{% if listing.is_active %}● Active{% else %}○ Inactive{% endif %}',
     '{% if listing.is_sold %}Sold{% elif listing.is_active %}● Active{% else %}○ Inactive{% endif %}')
edit(page, '<div style="display:flex;gap:8px;">\n', '''<div style="display:flex;gap:8px;flex-wrap:wrap;">
            <form method="post" action="{% url 'toggle_sold' listing.id %}" style="margin:0;">
              {% csrf_token %}
              <button type="submit" class="mg-btn mg-btn-ghost" style="padding:7px 14px;font-size:13px;">{% if listing.is_sold %}Relist{% else %}Mark sold{% endif %}</button>
            </form>
''')

# Chat
page = 'templates/core/conversation.html'
edit(page, '{% load static %}\n', '{% load static safety_tags %}\n')
edit(page, '  <!-- Original inquiry -->', '''  {% if is_seller %}
    {% include "core/block_button.html" with other=inquiry.sender %}
  {% else %}
    {% include "core/block_button.html" with other=inquiry.listing.seller %}
  {% endif %}
  {% if inquiry.sender|is_blocked_with:inquiry.listing.seller %}
    <p style="color:var(--muted);margin:12px 0;">Messaging is blocked in this conversation.</p>
    <style>#reply-form { display: none; }</style>
  {% endif %}

  <!-- Original inquiry -->''')

# Admin
plan['core/admin.py'] = read('core/admin.py') + '''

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
'''

for name, text in plan.items():
    Path(name).parent.mkdir(parents=True, exist_ok=True)
    Path(name).write_text(text, encoding='utf-8')
    print('saved', name)
print('Next: python manage.py makemigrations core && python manage.py migrate')