from django import template
from django.template.loader import render_to_string

register = template.Library()

@register.simple_tag(takes_context=True)
def agenda_row(context, item, show_notes=False):
    cache = context.get("agenda_render_cache")
    key = (item["url"], item["date"], bool(show_notes))
    if cache is None:
        return render_to_string("projects/agenda_row.html", {"item": item, "show_notes": show_notes})
    if key not in cache:
        cache[key] = render_to_string("projects/agenda_row.html", {"item": item, "show_notes": show_notes})
    return cache[key]
