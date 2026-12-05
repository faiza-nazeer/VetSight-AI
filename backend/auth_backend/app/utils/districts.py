"""Punjab districts (ids must match the frontend file src/data/punjab.js)."""

# id -> (latitude, longitude)
DISTRICT_COORDS = {
    "Lahore": (31.5497, 74.3436),
    "Faisalabad": (31.4504, 73.135),
    "Chiniot": (31.7292, 72.9789),
    "Rawalpindi": (33.5651, 73.0169),
    "Multan": (30.1575, 71.5249),
    "Gujranwala": (32.1877, 74.1945),
    "Sargodha": (32.0836, 72.6711),
    "Bahawalpur": (29.3956, 71.6836),
    "Sialkot": (32.4945, 74.5229),
    "Sheikhupura": (31.7167, 73.985),
    "Jhang": (31.2681, 72.3181),
    "Gujrat": (32.5731, 74.075),
    "Kasur": (31.1187, 74.4502),
    "RahimYarKhan": (28.4202, 70.2952),
    "Sahiwal": (30.6682, 73.1114),
    "Okara": (30.8138, 73.4534),
    "DGKhan": (30.0489, 70.6455),
    "Mianwali": (32.5839, 71.537),
    "Bhakkar": (31.6082, 71.0854),
    "Layyah": (30.9693, 70.9428),
    "Muzaffargarh": (30.0703, 71.1933),
    "Khanewal": (30.3017, 71.9321),
    "Vehari": (30.0445, 72.3556),
    "Lodhran": (29.5339, 71.6324),
    "Pakpattan": (30.3436, 73.3894),
    "TobaTekSingh": (30.9709, 72.4826),
    "Narowal": (32.1019, 74.8731),
    "Hafizabad": (32.0709, 73.688),
    "MandiBahauddin": (32.5861, 73.4917),
    "Khushab": (32.2967, 72.3525),
    "Attock": (33.766, 72.3609),
    "Jhelum": (32.9425, 73.7257),
    "Chakwal": (32.9328, 72.863),
    "NankanaSahib": (31.4492, 73.706),
    "Rajanpur": (29.1044, 70.3301),
    "Bahawalnagar": (29.9987, 73.2536),
}

DEFAULT_REGION = "Lahore"


def is_valid_region(region: str) -> bool:
    return region in DISTRICT_COORDS


def build_location(region: str) -> dict:
    """Build a GeoJSON Point for a district. GeoJSON order is [longitude, latitude]."""
    lat, lng = DISTRICT_COORDS.get(region, DISTRICT_COORDS[DEFAULT_REGION])
    return {"type": "Point", "coordinates": [lng, lat], "region": region if region in DISTRICT_COORDS else DEFAULT_REGION}
