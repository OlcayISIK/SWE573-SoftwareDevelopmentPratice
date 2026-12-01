import logging
import re
from functools import reduce
from operator import or_

from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Prefetch, Q, Value

from core.exceptions import NotFoundError

from .colors import MAIN_COLORS
from .models import (
    LOOKUP_MODELS,
    Category,
    Craft,
    CraftColor,
    CraftMedia,
    CraftPart,
    CraftPlace,
    CraftStory,
    CraftType,
    Culture,
    Material,
    Tool,
)

logger = logging.getLogger(__name__)

CRAFT_NOT_FOUND = "Craft not found."
MEDIA_NOT_FOUND = "Media not found."
STORY_NOT_FOUND = "Story not found."


def _with_photos(crafts):
    photos = CraftMedia.objects.filter(media_type=CraftMedia.MediaType.PHOTO)
    return crafts.prefetch_related(Prefetch("media", queryset=photos, to_attr="photos"))


def list_categories():
    return Category.objects.filter(is_hidden=False)


def list_craft_types(*, category=None):
    craft_types = CraftType.objects.filter(is_hidden=False, category__is_hidden=False)
    if category is not None:
        craft_types = craft_types.filter(category_id=category)
    return craft_types


def _typical_first(model, craft_type):
    """Visible items, with the ones linked to `craft_type` marked `typical` and listed first."""
    items = model.objects.filter(is_hidden=False)
    if craft_type is None:
        return items.annotate(typical=Value(False))
    links = model.craft_types.through.objects.filter(
        **{f"{model._meta.model_name}_id": OuterRef("pk")}, crafttype_id=craft_type
    )
    return items.annotate(typical=Exists(links)).order_by("-typical", "name")


def list_tools(*, craft_type=None):
    return _typical_first(Tool, craft_type)


def list_materials(*, craft_type=None):
    return _typical_first(Material, craft_type)


def list_cultures():
    return Culture.objects.filter(is_hidden=False)


def visible_crafts(viewer=None):
    """Crafts a viewer may see: not deleted, and published or their own. Admins see hidden too."""
    crafts = Craft.objects.all()
    if viewer is not None and viewer.is_authenticated:
        if viewer.is_admin:
            return crafts
        return crafts.filter(Q(status=Craft.Status.PUBLISHED) | Q(author=viewer))
    return crafts.filter(status=Craft.Status.PUBLISHED)


# Craft fields a search looks in. Tools, materials, and parts are searched too, see _matches.
SEARCHED_FIELDS = [
    "name",
    "description",
    "story",
    "craft_type__name",
    "category__name",
    "culture__name",
    # Patterns and motifs, such as "floral border" or "geometric".
    "attributes__distinguishing_features",
]
# Place fields a search looks in; a craft matches when any of its places does.
SEARCHED_PLACE_FIELDS = ["address", "city", "country"]
MAX_SEARCH_WORDS = 6


def _word_pattern(word):
    """`\\m` is the start of a word in PostgreSQL regular expressions."""
    return r"\m" + re.escape(word)


# At most this many Wikidata items found by a word have their narrower kinds searched too.
MAX_BROADER = 20


def related_items(word):
    """
    Lookup items a search word finds other than by their own name: by another name, such as
    "halı" (Turkish) or "rug" for Carpet, or as a narrower kind of an item the word finds, such
    as Kilim for Carpet. Returns {kind: [items]}, with kinds as in LOOKUP_MODELS.

    Other names only widen a search, so if they cannot be looked up, for example because the
    names were never stored, the search goes on without them instead of failing.
    """
    try:
        # A savepoint, so a failed query does not break the rest of the request's queries.
        with transaction.atomic():
            return _find_related(word)
    except Exception:
        logger.exception("Searching %r without other names, which could not be looked up", word)
        return {}


def _find_related(word):
    pattern = _word_pattern(word)
    # Python's regular expressions have no \m; this is the same start of a word.
    own_name = re.compile(r"(?<!\w)" + re.escape(word), re.IGNORECASE)
    named = {
        kind: list(model.objects.filter(Q(name__iregex=pattern) | Q(search_names__iregex=pattern)))
        for kind, model in LOOKUP_MODELS.items()
    }
    wikidata_ids = list(
        dict.fromkeys(
            item.wikidata_id for items in named.values() for item in items if item.wikidata_id
        )
    )[:MAX_BROADER]
    related = {}
    for kind, model in LOOKUP_MODELS.items():
        items = [item for item in named[kind] if not own_name.search(item.name)]
        if wikidata_ids:
            narrower = model.objects.filter(
                reduce(or_, (Q(broader__contains=[wikidata_id]) for wikidata_id in wikidata_ids))
            ).exclude(pk__in=[item.pk for item in named[kind]])
            items += list(narrower)
        if items:
            related[kind] = items
    return related


# The "Also matching" list shows at most this many items per word, and this many other names
# of each.
MAX_RELATED_SHOWN = 8
MAX_NAMES_SHOWN = 3


def list_related_items(word):
    """The visible items related_items finds, as {kind, id, name, names} for the search page."""
    rows = [
        {"kind": kind, "id": item.pk, "name": item.name, "names": item.names[:MAX_NAMES_SHOWN]}
        for kind, items in related_items(word).items()
        for item in items
        if not item.is_hidden
    ]
    return rows[:MAX_RELATED_SHOWN]


def _related_condition(related):
    """Crafts that use one of the related items, as related_items returns them."""
    ids = {kind: [item.pk for item in items] for kind, items in related.items()}
    condition = Q()
    for kind, field in (
        ("category", "category_id"),
        ("craft_type", "craft_type_id"),
        ("culture", "culture_id"),
    ):
        if ids.get(kind):
            condition |= Q(**{f"{field}__in": ids[kind]})
    if ids.get("tool"):
        tools = Craft.tools.through.objects.filter(craft_id=OuterRef("pk"), tool_id__in=ids["tool"])
        in_parts = CraftPart.objects.filter(craft=OuterRef("pk"), tools__in=ids["tool"])
        condition |= Exists(tools) | Exists(in_parts)
    if ids.get("material"):
        materials = Craft.materials.through.objects.filter(
            craft_id=OuterRef("pk"), material_id__in=ids["material"]
        )
        in_parts = CraftPart.objects.filter(craft=OuterRef("pk"), materials__in=ids["material"])
        condition |= Exists(materials) | Exists(in_parts)
    return condition


def prepare_search(search, exact=False):
    """
    The search words, each with the lookup items it finds by other names, unless `exact`.
    Prepared once, so the list, the map, and the facets do not look them up again.
    """
    if not search or isinstance(search, list):
        return search or []
    words = search.split()[:MAX_SEARCH_WORDS]
    return [(word, {} if exact else related_items(word)) for word in words]


def _matches(word, related=None):
    """
    Crafts where some searched field has a word starting with `word`, so "tile" finds tiles
    but not textiles, or that use a lookup item the word finds by another name.
    """
    pattern = _word_pattern(word)
    condition = _related_condition(related) if related else Q()
    for field in SEARCHED_FIELDS:
        condition |= Q(**{f"{field}__iregex": pattern})
    for model in (Tool, Material):
        condition |= Exists(model.objects.filter(crafts=OuterRef("pk"), name__iregex=pattern))
    # A part matches by its own name, such as "handle", or by one of its materials or tools.
    in_part = (
        Q(name__iregex=pattern)
        | Q(materials__name__iregex=pattern)
        | Q(tools__name__iregex=pattern)
    )
    condition |= Exists(CraftPart.objects.filter(in_part, craft=OuterRef("pk")))
    in_place = Q()
    for field in SEARCHED_PLACE_FIELDS:
        in_place |= Q(**{f"{field}__iregex": pattern})
    condition |= Exists(CraftPlace.objects.filter(in_place, craft=OuterRef("pk")))
    return condition


def _in_box(places, box):
    """The places inside west, south, east, north; a box can cross the 180th meridian."""
    west, south, east, north = box
    places = places.filter(latitude__gte=south, latitude__lte=north)
    if west <= east:
        return places.filter(longitude__gte=west, longitude__lte=east)
    return places.filter(Q(longitude__gte=west) | Q(longitude__lte=east))


def _apply_filters(
    crafts,
    *,
    category=None,
    craft_type=None,
    culture=None,
    country=None,
    color=None,
    practice_status=None,
    search=None,
    exact=False,
    area=None,
):
    if practice_status:
        crafts = crafts.filter(practice_status=practice_status)
    if category:
        crafts = crafts.filter(category__slug=category)
    if craft_type:
        crafts = crafts.filter(craft_type_id=craft_type)
    if culture:
        crafts = crafts.filter(culture_id=culture)
    if country:
        # Any of the craft's places can be in the country.
        crafts = crafts.filter(
            Exists(CraftPlace.objects.filter(craft=OuterRef("pk"), country__iexact=country))
        )
    if area:
        # Any of the craft's places can be in the area.
        crafts = crafts.filter(
            Exists(_in_box(CraftPlace.objects.filter(craft=OuterRef("pk")), area))
        )
    if color:
        # Any of the craft's colors can be close to the chosen main color.
        crafts = crafts.filter(
            Exists(CraftColor.objects.filter(craft=OuterRef("pk"), main_color=color))
        )
    # Every word must match, so adding words narrows the results.
    for word, related in prepare_search(search, exact):
        crafts = crafts.filter(_matches(word, related))
    return crafts


def craft_facets(viewer=None, **filters):
    """
    The values each filter can take among the crafts the other filters find, with counts, so
    a filter list only offers values that lead to crafts. A list ignores its own filter, so
    another value in the same list can still be picked.
    """
    filters["search"] = prepare_search(filters.get("search"), filters.pop("exact", False))

    def found(without):
        others = {key: value for key, value in filters.items() if key != without}
        return _apply_filters(visible_crafts(viewer), **others)

    def counted(rows, counting="id", **fields):
        """Counts crafts per value, as {output name: field path} plus "count", by name."""
        paths = list(fields.values())
        rows = (
            rows.values(*paths)
            .annotate(count=Count(counting, distinct=True))
            .order_by(fields["name"])
        )
        return [
            {**{key: row[path] for key, path in fields.items()}, "count": row["count"]}
            for row in rows
        ]

    return {
        "categories": counted(
            found("category"),
            slug="category__slug",
            name="category__name",
            icon="category__icon",
        ),
        "craft_types": counted(
            found("craft_type"),
            id="craft_type_id",
            name="craft_type__name",
            category="craft_type__category_id",
        ),
        "cultures": counted(
            found("culture").exclude(culture=None), id="culture_id", name="culture__name"
        ),
        # A craft counts once in each country it has a place in.
        "countries": counted(
            CraftPlace.objects.filter(craft__in=found("country")).exclude(country=""),
            counting="craft",
            name="country",
        ),
        # A craft counts once for each main color it has.
        "colors": sorted(
            counted(
                CraftColor.objects.filter(craft__in=found("color")),
                counting="craft",
                name="main_color",
            ),
            key=lambda item: MAIN_COLORS.index(item["name"]),
        ),
        "practice_statuses": sorted(
            counted(found("practice_status"), name="practice_status"),
            key=lambda item: Craft.PracticeStatus.values.index(item["name"]),
        ),
    }


def browse_crafts(viewer=None, *, author_id=None, **filters):
    crafts = visible_crafts(viewer).select_related(
        "category", "craft_type", "culture", "author__profile"
    )
    if author_id is not None:
        crafts = crafts.filter(author_id=author_id)
    return _with_photos(_apply_filters(crafts, **filters))


def map_pins(viewer=None, *, bbox=None, **filters):
    """A pin for every place of the crafts the filters find."""
    crafts = _apply_filters(visible_crafts(viewer), **filters)
    places = CraftPlace.objects.filter(craft__in=crafts)
    # Only the pins inside the chosen area and the visible part of the map.
    for box in (filters.get("area"), bbox):
        if box:
            places = _in_box(places, box)
    return places.order_by("-craft__created_at", "-craft_id", "order").values(
        "id",
        "craft_id",
        "craft__name",
        "craft__category__slug",
        "craft__category__icon",
        "latitude",
        "longitude",
    )


def get_visible_craft(craft_id, viewer=None):
    craft = (
        visible_crafts(viewer)
        .select_related("category", "craft_type", "culture", "author__profile")
        .prefetch_related(
            "media", "tools", "materials", "parts__materials", "parts__tools", "colors", "places"
        )
        .annotate(story_count=_published_stories())
        .filter(pk=craft_id)
        .first()
    )
    if craft is None:
        raise NotFoundError(CRAFT_NOT_FOUND)
    return craft


def find_visible_craft(craft_id, viewer=None):
    """A visible craft without its related rows, for endpoints that only need to know it exists."""
    craft = visible_crafts(viewer).filter(pk=craft_id).first()
    if craft is None:
        raise NotFoundError(CRAFT_NOT_FOUND)
    return craft


def _published_stories():
    return Count(
        "stories",
        filter=Q(stories__status=CraftStory.Status.PUBLISHED, stories__is_deleted=False),
        distinct=True,
    )


def list_stories(craft, *, author_id=None):
    """The craft's published stories, oldest first, with their writers."""
    stories = craft.stories.filter(status=CraftStory.Status.PUBLISHED)
    if author_id is not None:
        stories = stories.filter(author_id=author_id)
    return stories.select_related("author__profile")


def get_published_story(story_id, viewer=None):
    """A published story of a craft the viewer can see."""
    story = (
        CraftStory.objects.filter(
            pk=story_id,
            status=CraftStory.Status.PUBLISHED,
            craft__in=visible_crafts(viewer),
        )
        .select_related("craft")
        .first()
    )
    if story is None:
        raise NotFoundError(STORY_NOT_FOUND)
    return story


def get_story(craft, story_id, viewer):
    """A story of the craft. Hidden stories are found only by their writer and admins."""
    story = craft.stories.select_related("author__profile").filter(pk=story_id).first()
    if story is None or (
        story.status != CraftStory.Status.PUBLISHED
        and story.author_id != getattr(viewer, "id", None)
        and not getattr(viewer, "is_admin", False)
    ):
        raise NotFoundError(STORY_NOT_FOUND)
    return story


def get_media(craft, media_id):
    media = craft.media.filter(pk=media_id).first()
    if media is None:
        raise NotFoundError(MEDIA_NOT_FOUND)
    return media
