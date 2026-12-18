"""Published authority routes for the domestic main-residence registration pilot."""

REGISTRATION_PORTAL = "https://serviceportal.gemeinsamonline.de/Onlinedienste/Service/Entry/EWA"
SERVICE_FINDER = "https://servicesuche.bund.de/"

RESIDENCE_OFFICES = {
    "berlin": ("Berlin", "Bürgeramt", "https://service.berlin.de/dienstleistung/120686/"),
    "hamburg": (
        "Hamburg", "Hamburg Service vor Ort – Einwohnerangelegenheiten",
        "https://www.hamburg.de/service/info/111202447/n0/",
    ),
}


def residence_route(municipality: str) -> dict[str, str | list[str]]:
    """Resolve the destination municipality for a move within Germany."""
    office = RESIDENCE_OFFICES.get(municipality.strip().casefold())
    if office is None:
        return {
            "status": "outside_pilot",
            "message": "Use the official service finder to look up Wohnsitz anmelden for your new municipality.",
            "service_finder_url": SERVICE_FINDER,
        }

    city, authority, authority_url = office
    return {
        "status": "matched",
        "service": "Register your main residence (Wohnsitz anmelden)",
        "municipality": city,
        "authority": authority,
        "authority_url": authority_url,
        "online_url": REGISTRATION_PORTAL,
        "steps": [
            "Check your eligibility on the official online registration website.",
            "For online registration, have a BundID account, an accepted eID with its PIN, and AusweisApp. If you do not own the home, prepare your Wohnungsgeberbestätigung.",
            "If you need to register in person, use the local authority page for offices, appointments and the document list.",
        ],
    }
