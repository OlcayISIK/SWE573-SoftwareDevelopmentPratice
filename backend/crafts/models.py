import unicodedata
import uuid
from pathlib import Path

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models.functions import Lower

from core.models import BaseModel, SoftDeleteModel

from .colors import MAIN_COLORS

WIKIDATA_ID = r"^Q[1-9][0-9]{0,11}$"
# Turkish letters that do not lose their mark by Unicode decomposition.
_FOLDED = str.maketrans({"ı": "i", "İ": "I", "ş": "s", "Ş": "S", "ğ": "g", "Ğ": "G"})


def fold(text):
    """The text without accents and Turkish letters, as typed on a keyboard without them."""
    decomposed = unicodedata.normalize("NFKD", text.translate(_FOLDED))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def unique_names(names, skip=""):
    """The names once each, ignoring case, in their first order, without `skip`."""
    seen = {skip.casefold()}
    result = []
    for name in names:
        key = name.casefold()
        if name and key not in seen:
            seen.add(key)
            result.append(name)
    return result


class LookupItem(BaseModel):
    """
    A value picked from a list on the craft form. Seeded items have no `created_by`; items added
    by users can be used by everyone right away and reported to admins, who can hide them.
    """

    name = models.CharField(max_length=80)
    # A sentence or two on what the item is, shown when a user hovers over or focuses it.
    description = models.CharField(max_length=300, blank=True)
    is_hidden = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    # The Wikidata item the lookup item stands for, such as "Q163446" for carpet. Its names in
    # other languages let a search for "halı" find carpets.
    wikidata_id = models.CharField(
        max_length=16,
        blank=True,
        validators=[RegexValidator(WIKIDATA_ID, "Use a Wikidata item id such as Q163446.")],
    )
    # Names of the Wikidata item in English and Turkish, refreshed from Wikidata.
    wikidata_names = models.JSONField(default=list, blank=True)
    # Wikidata items this one is a kind of, a few steps up, so a search for carpets also
    # finds kilims.
    broader = models.JSONField(default=list, blank=True)
    # Names admins add, such as "rug" for Carpet, and names of duplicates merged into it.
    other_names = models.JSONField(default=list, blank=True)
    # Every other name, one per line, also without Turkish letters and accents, so "hali"
    # finds "halı". Kept in step on save; searches match it.
    search_names = models.TextField(blank=True, editable=False)

    class Meta:
        abstract = True
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def user_added(self):
        return self.created_by_id is not None

    @property
    def names(self):
        """Its other names, without its own name, in the order shown to users."""
        return unique_names([*self.other_names, *self.wikidata_names], skip=self.name)

    def save(self, *args, **kwargs):
        names = self.names
        self.search_names = "\n".join(unique_names([*names, *map(fold, names)]))
        fields = kwargs.get("update_fields")
        if fields is not None:
            kwargs["update_fields"] = {*fields, "search_names"}
        super().save(*args, **kwargs)


def _unique_name(model_name, *fields):
    return models.UniqueConstraint(*fields, Lower("name"), name=f"unique_{model_name}_name_ci")


# Icons a category can have, by the names the frontend draws them with.
CATEGORY_ICONS = [
    "spool",
    "amphora",
    "glass-water",
    "feather",
    "mountain",
    "shopping-basket",
    "axe",
    "hammer",
    "gem",
    "footprints",
    "paintbrush",
    "drum",
    "scissors",
    "shirt",
    "leaf",
    "flower",
    "shell",
    "fish",
    "bird",
    "sun",
    "flame",
    "palette",
    "wheat",
    "sparkles",
]
DEFAULT_CATEGORY_ICON = "sparkles"


class Category(LookupItem):
    slug = models.SlugField(max_length=90, unique=True)
    # Shown on chips, cards, and map pins. Users pick it when they add a category.
    icon = models.CharField(
        max_length=20,
        choices=[(name, name) for name in CATEGORY_ICONS],
        default=DEFAULT_CATEGORY_ICON,
    )

    class Meta(LookupItem.Meta):
        verbose_name_plural = "categories"
        constraints = [_unique_name("category")]


class CraftType(LookupItem):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="craft_types")

    class Meta(LookupItem.Meta):
        constraints = [_unique_name("craft_type", "category")]


class Tool(LookupItem):
    craft_types = models.ManyToManyField(CraftType, related_name="tools", blank=True)

    class Meta(LookupItem.Meta):
        constraints = [_unique_name("tool")]


class Material(LookupItem):
    craft_types = models.ManyToManyField(CraftType, related_name="materials", blank=True)

    class Meta(LookupItem.Meta):
        constraints = [_unique_name("material")]


class Culture(LookupItem):
    homeland = models.CharField(max_length=120, blank=True)

    class Meta(LookupItem.Meta):
        constraints = [_unique_name("culture")]


# Lookup lists by the name other modules and the API use for them.
LOOKUP_MODELS = {
    "category": Category,
    "craft_type": CraftType,
    "tool": Tool,
    "material": Material,
    "culture": Culture,
}


# Long enough for a citation or a link to the source of a practice status.
MAX_SOURCE_LENGTH = 500


class Craft(SoftDeleteModel):
    class Status(models.TextChoices):
        PUBLISHED = "published", "Published"
        HIDDEN = "hidden", "Hidden"

    class PracticeStatus(models.TextChoices):
        UNKNOWN = "unknown", "Unknown"
        LIVING = "living", "Living"
        ENDANGERED = "endangered", "Endangered"
        NO_LONGER_PRACTICED = "no_longer_practiced", "No longer practiced"

    name = models.CharField(max_length=150)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="crafts")
    craft_type = models.ForeignKey(CraftType, on_delete=models.PROTECT, related_name="crafts")
    tools = models.ManyToManyField(Tool, related_name="crafts", blank=True)
    materials = models.ManyToManyField(Material, related_name="crafts", blank=True)
    # Required for new crafts; crafts added before cultures existed may have none.
    culture = models.ForeignKey(
        Culture, on_delete=models.PROTECT, related_name="crafts", null=True, blank=True
    )
    # The main place: the origin, or the first place when all places are equal. A copy of one of
    # `places`, kept in step by the services, so lists and cards need no join.
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    # What the craft is and how it is made.
    description = models.TextField()
    # How to understand it, its history and meaning, and its role in the community.
    story = models.TextField(blank=True)

    class DateKind(models.TextChoices):
        UNKNOWN = "unknown", "Unknown"
        YEAR = "year", "Year"
        DAY = "day", "Exact date"

    # When the craft, or the piece shown, was made: unknown, a year, or an exact day. Years before
    # the common era are negative, so -500 is 500 BC; there is no year 0. An exact day also keeps
    # its year, so crafts can be compared by year whatever their kind of date.
    date_kind = models.CharField(max_length=7, choices=DateKind.choices, default=DateKind.UNKNOWN)
    date_year = models.IntegerField(null=True, blank=True)
    date_day = models.DateField(null=True, blank=True)
    # The year is approximate ("c. 1850").
    date_circa = models.BooleanField(default=False)
    attributes = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PUBLISHED)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="crafts"
    )
    # Whether the craft is still practiced. A value anyone could set would not be reliable, so it
    # is based on a source and set by admins, directly or by approving a user's proposal.
    practice_status = models.CharField(
        max_length=20, choices=PracticeStatus.choices, default=PracticeStatus.UNKNOWN
    )
    practice_status_source = models.TextField(max_length=MAX_SOURCE_LENGTH, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["latitude", "longitude"], name="craft_location_idx"),
            models.Index(fields=["practice_status"], name="craft_practice_status_idx"),
            models.Index(fields=["status", "is_deleted"], name="craft_visibility_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(latitude__gte=-90, latitude__lte=90),
                name="craft_latitude_range",
            ),
            models.CheckConstraint(
                condition=models.Q(longitude__gte=-180, longitude__lte=180),
                name="craft_longitude_range",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(date_kind="unknown", date_year=None, date_day=None)
                    | models.Q(date_kind="year", date_year__isnull=False, date_day=None)
                    | models.Q(date_kind="day", date_year__isnull=False, date_day__isnull=False)
                )
                & ~models.Q(date_year=0),
                name="craft_date_matches_kind",
            ),
        ]

    def __str__(self):
        return self.name


class PracticeStatusChange(BaseModel):
    """A change of a craft's practice status, with who made it, the source, and why."""

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="status_changes")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    old_status = models.CharField(max_length=20, choices=Craft.PracticeStatus.choices)
    new_status = models.CharField(max_length=20, choices=Craft.PracticeStatus.choices)
    source = models.TextField(max_length=MAX_SOURCE_LENGTH, blank=True)
    reason = models.TextField(max_length=1000)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.craft_id}: {self.old_status} to {self.new_status}"


MAX_STORY_LENGTH = 5000


class CraftStory(SoftDeleteModel):
    """A registered user's own story about a craft: what it means to them, how it is made where
    they live, or its history. Each user has one story per craft, which they can edit."""

    class Status(models.TextChoices):
        PUBLISHED = "published", "Published"
        HIDDEN = "hidden", "Hidden"

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="stories")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="craft_stories"
    )
    text = models.TextField(max_length=MAX_STORY_LENGTH)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PUBLISHED)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["craft", "status", "is_deleted"], name="story_listing_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["craft", "author"],
                condition=models.Q(is_deleted=False),
                name="one_story_per_user_per_craft",
            ),
        ]

    def __str__(self):
        return f"Story by {self.author_id} on {self.craft_id}"


class CraftPlace(BaseModel):
    """
    A place where the craft is made or belongs. A craft has one or more; the author can mark one
    as its origin, or leave all of them equal.
    """

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="places")
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    is_origin = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        indexes = [models.Index(fields=["latitude", "longitude"], name="craft_place_location_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["craft"],
                condition=models.Q(is_origin=True),
                name="one_origin_per_craft",
            ),
            models.CheckConstraint(
                condition=models.Q(latitude__gte=-90, latitude__lte=90),
                name="craft_place_latitude_range",
            ),
            models.CheckConstraint(
                condition=models.Q(longitude__gte=-180, longitude__lte=180),
                name="craft_place_longitude_range",
            ),
        ]

    def __str__(self):
        return self.address


class CraftPart(BaseModel):
    """
    A part of a craft made of its own materials, such as a metal blade and a wooden handle. The
    craft's own `materials`, `tools`, colors, and dimensions are those of the whole piece; a part
    has its own, which are listed only when they differ.
    """

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="parts")
    name = models.CharField(max_length=80)
    materials = models.ManyToManyField(Material, related_name="craft_parts")
    # The tools this part is made with, such as a hammer for the blade.
    tools = models.ManyToManyField(Tool, related_name="craft_parts", blank=True)
    # "#rrggbb", or "#rrggbbaa" when see-through, in the order the author listed them.
    colors = models.JSONField(default=list, blank=True)
    # Rows like a craft's `attributes["dimensions"]`: {"type", "value", "unit"}.
    dimensions = models.JSONField(default=list, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.name


class CraftColor(BaseModel):
    """A color of a craft, in the order the author listed them."""

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="colors")
    # "#rrggbb", or "#rrggbbaa" when the color is see-through.
    value = models.CharField(max_length=9)
    # The named main color it is closest to, such as "red", which the color filter matches.
    main_color = models.CharField(max_length=10, choices=[(name, name) for name in MAIN_COLORS])
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        indexes = [models.Index(fields=["main_color"], name="craft_color_main_color_idx")]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(value__regex=r"^#[0-9a-f]{6}([0-9a-f]{2})?$"),
                name="craft_color_hex_value",
            ),
        ]

    def __str__(self):
        return self.value


def craft_media_path(instance, filename):
    return f"crafts/{instance.craft_id}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class CraftMedia(SoftDeleteModel):
    class MediaType(models.TextChoices):
        PHOTO = "photo", "Photo"
        VIDEO = "video", "Video link"
        DOCUMENT = "document", "Document"

    craft = models.ForeignKey(Craft, on_delete=models.CASCADE, related_name="media")
    media_type = models.CharField(max_length=10, choices=MediaType.choices)
    file = models.FileField(upload_to=craft_media_path, blank=True)
    url = models.URLField(blank=True)
    caption = models.CharField(max_length=200, blank=True)
    alt_text = models.CharField(max_length=250, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name_plural = "craft media"
        constraints = [
            models.CheckConstraint(
                condition=(
                    (models.Q(media_type="video", file="") & ~models.Q(url=""))
                    | (models.Q(media_type__in=["photo", "document"], url="") & ~models.Q(file=""))
                ),
                name="craft_media_has_file_or_link",
            ),
            models.CheckConstraint(
                condition=~models.Q(media_type="photo") | ~models.Q(alt_text=""),
                name="craft_photo_has_alt_text",
            ),
        ]

    def __str__(self):
        return f"{self.get_media_type_display()} for {self.craft}"
