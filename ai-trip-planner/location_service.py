import math
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen



NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "TripAssist/0.1 (travel recommendation prototype)"
class LocationLookupError(Exception):
    """Raised when reverse geocoding cannot resolve a location."""


def reverse_geocode(latitude, longitude):
    """
        Convert GPS coordinates into a readable location.

    Returns:
        {
            "city": str | None,
            "state": str | None,
            "country": str,
            "country_code": str,
            "display_name": str
        }
    """

    try:
        latitude = float(latitude)
        longitude = float(longitude)

    except (TypeError, ValueError):
        raise LocationLookupError("Invalid coordinates received.")

    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise LocationLookupError("Coordinates must be finite numbers.")

    if not -90 <= latitude <= 90:
        raise LocationLookupError("Latitude must be between -90 and 90.")

    if not -180 <= longitude <= 180:
        raise LocationLookupError("Longitude must be between -180 and 180.")

    params = urlencode({
        "lat": latitude,
        "lon": longitude,
        "format": "jsonv2",
        "addressdetails": 1,
        "accept-language": "en"
    })

    request = Request(f"{NOMINATIM_URL}?{params}", headers={"User-Agent": USER_AGENT})

    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))

    except HTTPError as err:
        raise LocationLookupError(
            f"Location service returned HTTP {err.code}."
        ) from err

    except (URLError, TimeoutError) as error:
        raise LocationLookupError(
            "Could not connect to the location service."
        ) from error

    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LocationLookupError(
            "Location service returned an invalid response."
        ) from error

    if not isinstance(data, dict):
        raise LocationLookupError("Unexpected location response.")

    address = data.get("address")
    if not isinstance(address, dict):
        raise LocationLookupError("No address details found for these coordinates.")

    city = (
        address.get("city")
        or address.get("town")
        or address.get("village")
        or address.get("municipality")
        or address.get("hamlet")
        or address.get("suburb")
    )
    state = address.get("state")
    country = address.get("country")
    country_code = address.get("country_code")
    if not country:
        raise LocationLookupError("Could not identify the country.")
    display_parts = [
        city,
        state,
        country
    ]
    display_name = ", ".join(
        part for part in display_parts if part
    )

    return {
        "city": city,
        "state": state,
        "country": country,
        "country_code": country_code.upper() if country_code else None,
        "display_name": display_name
    }
