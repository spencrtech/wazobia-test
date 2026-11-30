from django.template.library import Library

register = Library()

@register.filter
def format_money(amount):
    return f"{amount:,.2f}"