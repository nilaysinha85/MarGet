from django import template

from core.trust import BUYER_QUESTIONS, SELLER_QUESTIONS, pending_deal

register = template.Library()


@register.inclusion_tag("core/rating_popup.html", takes_context=True)
def rating_popup(context):
    request = context.get("request")
    if not request or not request.user.is_authenticated:
        return {}
    deal = pending_deal(request.user)
    if not deal:
        return {}
    rating_seller = request.user == deal.inquiry.sender
    other = deal.inquiry.listing.seller if rating_seller else deal.inquiry.sender
    questions = SELLER_QUESTIONS if rating_seller else BUYER_QUESTIONS
    return {
        "deal": deal, "other": other, "request": request,
        "questions": [(f"q{i}", text) for i, text in enumerate(questions, 1)],
        "csrf_token": context.get("csrf_token"),
    }
