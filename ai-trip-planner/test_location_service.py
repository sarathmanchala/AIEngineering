
from location_service import reverse_geocode, LocationLookupError

# Test with coordinates around Lonavla, Maharashtra.
try:
    location = reverse_geocode(18.7546, 73.4062)

    print("Detected location:")
    print(location)

except LocationLookupError as error:
    print(f"Location lookup failed: {error}")
