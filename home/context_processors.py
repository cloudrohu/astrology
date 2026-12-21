from collections import defaultdict

from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from product.models import Category

CACHE_KEY = "nav_categories"


def _node(c):
    return {"name": c.title, "href": c.get_absolute_url()}


def nav_categories(request):
    """Adds `nav_categories` to every template (used by the header menu)."""
    data = cache.get(CACHE_KEY)
    if data is None:
        # One query, tree order. Inactive categories (and their children) are skipped.
        cats = Category.objects.filter(status="True").order_by("tree_id", "lft")
        kids = defaultdict(list)
        for c in cats:
            kids[c.parent_id].append(c)

        data = []
        for root in kids[None]:
            item = _node(root)
            level2 = kids.get(root.id, [])
            if level2:
                item["subs"] = [
                    {**_node(k), "links": [_node(g) for g in kids.get(k.id, [])]}
                    for k in level2
                ]
            data.append(item)
        cache.set(CACHE_KEY, data, 60 * 5)
    return {"nav_categories": data}


# Clear the cached menu whenever a category is added, edited or deleted
@receiver([post_save, post_delete], sender=Category)
def _clear_nav_cache(sender, **kwargs):
    cache.delete(CACHE_KEY)