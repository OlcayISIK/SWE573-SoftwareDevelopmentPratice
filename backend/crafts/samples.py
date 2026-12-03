"""
Sample crafts for trying the site: real crafts at their real towns, each with freely licensed
photos from Wikimedia Commons (credited in each caption and in sample_data/CREDITS.md). Some are
written the way everyday users add what they saw somewhere.

They belong to sample contributor accounts that cannot log in, so they are easy to find and
remove again. Loading twice adds nothing.
"""

import json
from decimal import Decimal
from pathlib import Path

from django.core.files import File
from django.db import transaction

from accounts.models import User

from . import services
from .models import Category, Craft, CraftMedia, CraftType, Culture, Material, Tool
from .serializers import CraftDateSerializer

SAMPLE_DATA = Path(__file__).resolve().parent / "sample_data"


class SampleDataError(Exception):
    """The sample data refers to something the database does not have."""


def read_samples():
    return json.loads((SAMPLE_DATA / "crafts.json").read_text(encoding="utf-8"))


def sample_email(key):
    # example.org is reserved for examples, so these addresses can never reach anyone.
    return f"sample-{key}@example.org"


def _contributor(key, info):
    user = User.objects.filter(email=sample_email(key)).first()
    if user is None:
        # No password, so nobody can sign in as a sample contributor.
        user = User.objects.create_user(
            email=sample_email(key), password=None, is_email_verified=True
        )
    profile = user.profile
    profile.display_name = info["display_name"]
    profile.city = info["city"]
    profile.country = info["country"]
    profile.save()
    return user


def _lookup(model, **filters):
    item = model.objects.filter(**filters).first()
    if item is None:
        described = ", ".join(f"{key}={value}" for key, value in filters.items())
        raise SampleDataError(f"{model.__name__} not found: {described}")
    return item


def _place(item):
    return {
        "address": item["address"],
        "city": item["city"],
        "country": item["country"],
        "latitude": Decimal(str(item["latitude"])),
        "longitude": Decimal(str(item["longitude"])),
        "is_origin": item.get("is_origin", False),
    }


def _part(item):
    return {
        "name": item["name"],
        "materials": [_lookup(Material, name=name) for name in item["materials"]],
        "tools": [_lookup(Tool, name=name) for name in item.get("tools", [])],
        "colors": item.get("colors", []),
        "dimensions": item.get("dimensions", []),
    }


def _date(item):
    """
    The craft fields for the sample's date, such as {"kind": "year", "year": 1650, "circa": true},
    checked like a date sent to the API. A sample without a date has an unknown date.
    """
    serializer = CraftDateSerializer(data=item.get("date", {"kind": "unknown"}))
    if not serializer.is_valid():
        raise SampleDataError(f"Invalid date for {item['name']}: {serializer.errors}")
    return serializer.validated_data


def _craft_fields(item):
    category = _lookup(Category, slug=item["category"])
    status = item.get("practice_status", {})
    return {
        "name": item["name"],
        "category": category,
        "craft_type": _lookup(CraftType, category=category, name=item["craft_type"]),
        "culture": _lookup(Culture, name=item["culture"]),
        "tools": [_lookup(Tool, name=name) for name in item["tools"]],
        "materials": [_lookup(Material, name=name) for name in item["materials"]],
        "parts": [_part(part) for part in item.get("parts", [])],
        # A sample in several places lists them; otherwise its own place is the only one.
        "places": [_place(place) for place in item.get("places", [item])],
        "description": item["description"],
        "story": item.get("story", ""),
        "date": _date(item),
        "colors": item["colors"],
        "attributes": {"dimensions": item["dimensions"]} if item["dimensions"] else {},
        "practice_status": status.get("status", Craft.PracticeStatus.UNKNOWN),
        "practice_status_source": status.get("source", ""),
    }


def _add_photos(craft, photos):
    for order, photo in enumerate(photos):
        with open(SAMPLE_DATA / "photos" / photo["file"], "rb") as file:
            CraftMedia.objects.create(
                craft=craft,
                media_type=CraftMedia.MediaType.PHOTO,
                file=File(file, name=photo["file"]),
                alt_text=photo["alt_text"],
                caption=photo["caption"],
                order=order,
            )


def _restore_photos(craft, photos):
    """
    Puts back photo files that are missing from storage, for example on hosting without a
    persistent disk, where uploaded files are gone after a redeploy but the database is kept.
    """
    by_order = {media.order: media for media in craft.media.filter(media_type="photo")}
    for order, photo in enumerate(photos):
        media = by_order.get(order)
        if media and media.file and not media.file.storage.exists(media.file.name):
            with open(SAMPLE_DATA / "photos" / photo["file"], "rb") as file:
                media.file.storage.save(media.file.name, File(file))


def _fill_in_photos(craft, photos):
    """
    Gives a sample craft loaded while it had no photos the photos the data file has now. A craft
    with photos, even ones removed since, is kept as it is.
    """
    if photos and not CraftMedia.all_objects.filter(craft=craft, media_type="photo").exists():
        _add_photos(craft, photos)


def _fill_in_parts(craft, item):
    """
    Gives a sample craft loaded before crafts had parts the parts listed for it, with the
    materials of the whole craft as the data file has them now. Crafts that have parts are kept.
    """
    if not item.get("parts") or craft.parts.exists():
        return
    craft.materials.set([_lookup(Material, name=name) for name in item["materials"]])
    services.set_parts(craft, [_part(part) for part in item["parts"]])


def _fill_in_date(craft, item):
    """
    Gives a sample craft loaded while its date was unknown the date the data file has now. A
    date that is already set, for example by an admin, is kept.
    """
    if "date" not in item or craft.date_kind != Craft.DateKind.UNKNOWN:
        return
    for field, value in _date(item).items():
        setattr(craft, field, value)
    craft.save(update_fields=["date_kind", "date_year", "date_day", "date_circa", "updated_at"])


@transaction.atomic
def load_samples():
    """Adds the sample crafts that are not there yet. Returns (added, already there)."""
    data = read_samples()
    contributors = {key: _contributor(key, info) for key, info in data["authors"].items()}
    added = existing = 0
    for item in data["crafts"]:
        author = contributors[item["author"]]
        # Includes crafts deleted since, so removing a sample craft by hand keeps it removed.
        craft = Craft.all_objects.filter(author=author, name=item["name"]).first()
        if craft is not None:
            if not craft.is_deleted:
                _restore_photos(craft, item.get("photos", []))
                _fill_in_photos(craft, item.get("photos", []))
                _fill_in_parts(craft, item)
                _fill_in_date(craft, item)
            existing += 1
            continue
        craft = services.publish_craft(author=author, data=_craft_fields(item))
        _add_photos(craft, item.get("photos", []))
        added += 1
    return added, existing


@transaction.atomic
def remove_samples():
    """Deletes the sample crafts, their photo files, and the sample contributors."""
    emails = [sample_email(key) for key in read_samples()["authors"]]
    contributors = User.objects.filter(email__in=emails)
    crafts = Craft.all_objects.filter(author__in=contributors)
    for media in CraftMedia.all_objects.filter(craft__in=crafts):
        media.file.delete(save=False)
    removed = crafts.count()
    CraftMedia.all_objects.filter(craft__in=crafts).hard_delete()
    crafts.hard_delete()
    contributors.delete()
    return removed
