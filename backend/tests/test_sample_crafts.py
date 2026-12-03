from pathlib import Path

import pytest
from django.core.management import CommandError, call_command

from accounts.models import User
from crafts.models import Craft, CraftMedia, CraftPart, Material, PracticeStatusChange, Tool
from crafts.samples import SAMPLE_DATA, read_samples, sample_email

pytestmark = pytest.mark.django_db

SAMPLES = read_samples()


def places_of(item):
    """A sample in several places lists them; otherwise its own fields are its place."""
    return item.get("places", [item])


def sample_crafts():
    return Craft.all_objects.filter(
        author__email__endswith="@example.org", author__email__startswith="sample-"
    )


def test_the_data_file_is_complete():
    names = [item["name"] for item in SAMPLES["crafts"]]
    assert len(names) == len(set(names)) >= 25
    for item in SAMPLES["crafts"]:
        assert item["author"] in SAMPLES["authors"]
        for place in places_of(item):
            assert -90 <= place["latitude"] <= 90 and -180 <= place["longitude"] <= 180
            assert place["address"] and place["city"] and place["country"]
        # Every sample shows what the craft looks like.
        assert item["photos"], item["name"]
        part_names = [part["name"].casefold() for part in item.get("parts", [])]
        assert len(part_names) == len(set(part_names)), item["name"]
        assert all(part["materials"] for part in item.get("parts", [])), item["name"]
        for photo in item["photos"]:
            assert (SAMPLE_DATA / "photos" / photo["file"]).is_file()
            assert photo["alt_text"]
            # Free licenses ask for credit, so every caption names the author and license.
            assert photo["credit"]["author"] in photo["caption"]
            assert photo["credit"]["license"] in photo["caption"]
            assert len(photo["caption"]) <= 200


def test_every_photo_is_credited():
    credits = (SAMPLE_DATA / "CREDITS.md").read_text(encoding="utf-8")
    files = {path.name for path in (SAMPLE_DATA / "photos").iterdir()}
    listed = {photo["file"] for item in SAMPLES["crafts"] for photo in item["photos"]}

    assert files == listed
    assert all(name in credits for name in files)


def test_sample_crafts_are_loaded_with_their_details(api_client):
    call_command("load_sample_crafts")

    assert sample_crafts().count() == len(SAMPLES["crafts"])
    craft = Craft.objects.get(name="Kütahya Çinisi")
    assert craft.category.slug == "ceramics"
    assert craft.craft_type.name == "Tile"
    assert craft.culture.name == "Turkish"
    assert (craft.city, craft.country) == ("Kütahya", "Türkiye")
    assert craft.tools.filter(name="Kiln").exists()
    assert craft.colors.count() == 5
    assert craft.attributes["dimensions"][0] == {"type": "height", "value": 20, "unit": "cm"}

    detail = api_client.get(f"/api/v1/crafts/{craft.id}/").json()["data"]
    photo = detail["media"][0]
    assert photo["media_type"] == "photo"
    assert "Wikimedia Commons" in photo["caption"]
    assert detail["author"]["display_name"] == "Sample Contributor (Anatolia)"


def test_sample_crafts_show_on_the_map_and_filters(api_client):
    call_command("load_sample_crafts")

    pins = api_client.get("/api/v1/crafts/map/").json()["data"]
    facets = api_client.get("/api/v1/crafts/facets/").json()["data"]
    countries = [item["name"] for item in facets["countries"]]

    # A pin for each place of each craft.
    assert len(pins) == sum(len(places_of(item)) for item in SAMPLES["crafts"])
    assert {"Türkiye", "Ghana", "Japan", "Mexico"} <= set(countries)


def test_samples_in_several_places_get_each_place(api_client):
    call_command("load_sample_crafts")
    craft = Craft.objects.get(name="Yörük kilim")

    detail = api_client.get(f"/api/v1/crafts/{craft.id}/").json()["data"]

    assert [place["city"] for place in detail["places"]] == ["Fethiye", "Mut"]
    assert not any(place["is_origin"] for place in detail["places"])
    kilims = api_client.get("/api/v1/crafts/", {"search": "kilim"}).json()["data"]["items"]
    assert {"Yörük kilim", "Konya kilim", "Shirvan kilim"} <= {item["name"] for item in kilims}


def parts_of(detail):
    return [
        (part["name"], [material["name"] for material in part["materials"]])
        for part in detail["parts"]
    ]


def test_samples_made_of_parts_get_their_parts(api_client):
    call_command("load_sample_crafts")
    craft = Craft.objects.get(name="Zuni jewelry")

    detail = api_client.get(f"/api/v1/crafts/{craft.id}/").json()["data"]

    assert detail["materials"] == []
    assert parts_of(detail) == [("Setting", ["Silver"]), ("Inlaid stones", ["Coral", "Turquoise"])]
    found = api_client.get("/api/v1/crafts/", {"search": "turquoise"}).json()["data"]["items"]
    assert "Zuni jewelry" in {item["name"] for item in found}
    with_parts = sum(bool(item.get("parts")) for item in SAMPLES["crafts"])
    assert (
        CraftPart.objects.filter(craft__in=sample_crafts()).values("craft").distinct().count()
        == with_parts
    )


def test_loading_again_gives_older_samples_their_parts():
    call_command("load_sample_crafts")
    # As loaded before crafts had parts: the materials on the whole craft, and no parts.
    craft = Craft.objects.get(name="Gaziantep copperware")
    craft.parts.all().delete()
    craft.materials.set(Material.objects.filter(name__in=["Copper", "Tin"]))
    # A sample that has parts keeps them as they are.
    kept = Craft.objects.get(name="Zuni jewelry")
    kept.parts.exclude(name="Setting").delete()

    call_command("load_sample_crafts")

    assert list(craft.materials.all()) == []
    assert list(craft.parts.values_list("name", flat=True)) == ["Vessel", "Inner lining"]
    assert list(kept.parts.values_list("name", flat=True)) == ["Setting"]


def test_samples_get_their_dates(api_client):
    call_command("load_sample_crafts")

    carpet = Craft.objects.get(name="Uşak carpet")
    sandals = Craft.objects.get(name="Çarık (rawhide sandals)")
    undated = Craft.objects.get(name="Nazar boncuk")

    assert (carpet.date_kind, carpet.date_year, carpet.date_circa) == ("year", 1650, True)
    assert sandals.date_kind == "day" and sandals.date_day.isoformat() == "2025-09-06"
    assert undated.date_kind == "unknown"
    detail = api_client.get(f"/api/v1/crafts/{carpet.id}/").json()["data"]
    assert detail["date"] == {"kind": "year", "year": 1650, "day": None, "circa": True}
    # Nearly every sample has a date, so the date filters and the timeline have something to show.
    unknown = [item for item in SAMPLES["crafts"] if "date" not in item]
    assert 1 <= len(unknown) <= 3


def test_loading_again_gives_older_samples_their_dates():
    call_command("load_sample_crafts")
    # As loaded before the samples had dates.
    Craft.objects.filter(name__in=["Uşak carpet", "Zuni jewelry"]).update(
        date_kind="unknown", date_year=None, date_circa=False
    )
    # A date set since then, for example by an admin, is kept.
    kept = Craft.objects.get(name="Zuni jewelry")
    kept.date_kind, kept.date_year = "year", 1910
    kept.save()

    call_command("load_sample_crafts")

    carpet = Craft.objects.get(name="Uşak carpet")
    kept.refresh_from_db()
    assert (carpet.date_kind, carpet.date_year) == ("year", 1650)
    assert (kept.date_year, kept.date_circa) == (1910, False)


def test_samples_get_their_practice_status(api_client):
    call_command("load_sample_crafts")
    tent = Craft.objects.get(name="Kara çadır (Yörük black tent)")

    assert tent.practice_status == "endangered"
    assert "Gülnar" in tent.practice_status_source
    assert PracticeStatusChange.objects.filter(craft=tent, new_status="endangered").exists()
    found = api_client.get("/api/v1/crafts/", {"practice_status": "endangered"}).json()["data"]
    assert tent.name in {item["name"] for item in found["items"]}


def test_samples_from_everyday_contributors_are_loaded(api_client):
    call_command("load_sample_crafts")
    craft = Craft.objects.get(name="Heybe from Sütçüler")

    detail = api_client.get(f"/api/v1/crafts/{craft.id}/").json()["data"]

    assert detail["author"]["display_name"] == "Zeynep A."
    assert [part["name"] for part in detail["parts"]] == ["Front face", "Back", "Tassels"]
    assert [media["alt_text"] for media in detail["media"]] == [
        photo["alt_text"]
        for photo in next(i for i in SAMPLES["crafts"] if i["name"] == craft.name)["photos"]
    ]


def test_loading_again_gives_samples_without_photos_their_photos():
    call_command("load_sample_crafts")
    # As loaded while the sample had no photos.
    tent = Craft.objects.get(name="Kara çadır (Yörük black tent)")
    CraftMedia.all_objects.filter(craft=tent).hard_delete()
    # Photos removed by hand stay removed.
    spoon = Craft.objects.get(name="Carved wooden spoon")
    CraftMedia.objects.filter(craft=spoon).delete()

    call_command("load_sample_crafts")

    assert list(tent.media.values_list("file", flat=True)) != []
    assert tent.media.first().caption.startswith("A Yörük black tent")
    assert not spoon.media.exists()


def test_loading_twice_adds_nothing():
    call_command("load_sample_crafts")
    photos = CraftMedia.objects.count()

    call_command("load_sample_crafts")

    assert sample_crafts().count() == len(SAMPLES["crafts"])
    assert CraftMedia.objects.count() == photos


def test_loading_again_restores_missing_photo_files():
    call_command("load_sample_crafts")
    media = CraftMedia.objects.filter(craft__name="Kütahya Çinisi").order_by("order").first()
    media.file.storage.delete(media.file.name)

    call_command("load_sample_crafts")

    assert media.file.storage.exists(media.file.name)


def test_sample_contributors_cannot_log_in(api_client):
    call_command("load_sample_crafts")
    user = User.objects.get(email=sample_email("anatolia"))

    assert user.is_email_verified
    assert not user.has_usable_password()


def test_removing_takes_out_crafts_photos_and_contributors():
    call_command("load_sample_crafts")
    files = [Path(media.file.path) for media in CraftMedia.objects.all()]

    call_command("load_sample_crafts", "--remove")

    assert not sample_crafts().exists()
    assert not CraftMedia.all_objects.exists()
    assert not User.objects.filter(email__startswith="sample-").exists()
    assert not any(path.exists() for path in files)


def test_loading_stops_cleanly_when_a_lookup_item_is_missing():
    Tool.objects.filter(name="Kiln").delete()

    with pytest.raises(CommandError, match="Tool not found"):
        call_command("load_sample_crafts")

    # Nothing is half loaded.
    assert not sample_crafts().exists()
