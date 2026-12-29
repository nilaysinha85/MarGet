from django import template

from core.models import Block
from core.safety import blocked_between

register = template.Library()


@register.filter
def has_blocked(user, other):
    return Block.objects.filter(blocker=user, blocked=other).exists()


@register.filter
def is_blocked_with(user, other):
    return blocked_between(user, other)
