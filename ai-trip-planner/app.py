import json

import gradio as gr

from location_service import reverse_geocode, LocationLookupError
from tools import collect_preferences, recommend_destination


# --------------------------------------------------
# 1. Trip planning callback
# --------------------------------------------------

def plan_trip(
    budget,
    duration,
    travel_type,
    weather,
    interests,
    starting_location,
    country
):
    """
    Collect user preferences and stream destination
    recommendations from the configured Gemini models.
    """

    preferences = collect_preferences(
        budget=budget,
        duration=duration,
        travel_type=travel_type,
        weather=weather,
        interests=interests,
        starting_location=starting_location,
        country=country
    )

    accumulated_response = ""
    heading = "### ✈️ Your Travel Recommendations\n\n"

    try:
        for alias, chunk in recommend_destination(preferences):

            # A new model has started working.
            if chunk is None:
                status = f"🧭 **{alias}** is exploring destinations for you..."

                # Keep any text already received on screen.
                if accumulated_response:
                    yield f"{heading}{accumulated_response}\n\n{status}"
                else:
                    yield status
                continue

            # Append each incoming response chunk.
            accumulated_response += chunk
            yield heading + accumulated_response

        if not accumulated_response:
            yield "⚠️ No recommendations were generated. Please try again."

    except Exception as error:
        print(f"Trip planning failed: {error}")

        if accumulated_response:
            yield (
                f"{heading}{accumulated_response}\n\n"
                "⚠️ The response was interrupted. "
                "Please try again for a complete recommendation."
            )
        else:
            yield (
                "⚠️ Unable to generate recommendations right now. "
                "Please try again."
            )


# --------------------------------------------------
# 2. Location helpers
# --------------------------------------------------

DEFAULT_STATE = "State"
DEFAULT_COUNTRY = "India"


def destination_choices(state=DEFAULT_STATE, country=DEFAULT_COUNTRY):
    """Build the destination list, skipping duplicates (e.g. city-states)."""

    choices = ["District", state, country, "International", "Any"]
    return list(dict.fromkeys(choices))


def read_location_field(location, field):
    """Read a field from the top level or from a nested 'address' dict."""

    address = location.get("address")
    nested = address.get(field) if isinstance(address, dict) else None

    return location.get(field) or nested


def location_failed(message):
    """Show an error and leave the destination list unchanged."""

    return f"⚠️ {message}", "", gr.update(), gr.update(), gr.update()


def display_coordinates(location_data, selected, old_state, old_country):
    """
    Receive browser GPS coordinates, reverse geocode them, and put the
    detected state and country into the destination dropdown.
    """

    if not location_data:
        return location_failed("Unable to detect your location.")

    try:
        location = json.loads(location_data)

    except (TypeError, json.JSONDecodeError):
        return location_failed("Invalid location data received.")

    if not location.get("success"):
        return location_failed(
            location.get("error", "Unknown location error.")
        )

    latitude = location.get("latitude")
    longitude = location.get("longitude")

    if latitude is None or longitude is None:
        return location_failed("Coordinates are missing.")

    try:
        detected = reverse_geocode(latitude, longitude)

    except LocationLookupError as error:
        return location_failed(f"Could not identify your location: {error}")

    state = read_location_field(detected, "state") or DEFAULT_STATE
    country = read_location_field(detected, "country") or DEFAULT_COUNTRY

    # If "State" or the country was selected, keep that meaning selected.
    if selected == old_state:
        selected = state
    elif selected == old_country:
        selected = country

    status = "📍 **Location detected!** Please review it before confirming."

    if state == DEFAULT_STATE:
        status += " Your state could not be determined."

    return (
        status,
        detected["display_name"],
        gr.update(choices=destination_choices(state, country), value=selected),
        state,
        country
    )


def confirm_location(detected_location):

    if not detected_location:
        return gr.update()

    return detected_location


# Runs in the browser. This is what triggers the native permission prompt.
GEOLOCATION_JS = """
async (current_data, selected, old_state, old_country) => {
    const reply = (data) =>
        [JSON.stringify(data), selected, old_state, old_country];

    if (!navigator.geolocation) {
        return reply({success: false, error: "Geolocation is not supported."});
    }

    try {
        const position = await new Promise((resolve, reject) => {
            navigator.geolocation.getCurrentPosition(resolve, reject, {
                enableHighAccuracy: false,
                timeout: 15000,
                maximumAge: 60000
            });
        });

        return reply({
            success: true,
            latitude: position.coords.latitude,
            longitude: position.coords.longitude
        });

    } catch (error) {
        const message = error.code === 1
            ? "Location access is blocked. Allow it from the icon next to the address bar, then try again."
            : error.message;

        return reply({success: false, error: message});
    }
}
"""


# --------------------------------------------------
# 3. Styling
# --------------------------------------------------

CSS = """
.gradio-container {
    max-width: 920px !important;
    margin: 0 auto !important;
}

#hero {
    background: linear-gradient(135deg, #4f46e5 0%, #0891b2 60%, #10b981 100%);
    border-radius: 20px;
    padding: 36px 28px;
    text-align: center;
}
#hero h1 { color: #fff; font-size: 2.3rem; margin: 0 0 8px; }
#hero p  { color: #fff; font-size: 1.05rem; margin: 0; opacity: .92; }

.card {
    background: var(--block-background-fill) !important;
    border: 1px solid var(--border-color-primary) !important;
    border-radius: 18px !important;
    padding: 20px !important;
    box-shadow: 0 6px 20px rgba(15, 23, 42, .07);
}

#explore-btn {
    background: linear-gradient(90deg, #4f46e5, #0891b2) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 14px !important;
    font-size: 1.1rem;
    padding: 14px !important;
    transition: transform .15s, box-shadow .15s;
}
#explore-btn:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 22px rgba(79, 70, 229, .35);
}

/* Popup: dimmed backdrop with a centred dialog */
#location-modal {
    position: fixed !important;
    inset: 0;
    z-index: 1000;
    background: rgba(15, 23, 42, .6);
    backdrop-filter: blur(4px);
    justify-content: center;
    align-items: center;
    padding: 16px;
}
#location-dialog {
    width: min(420px, 100%) !important;
    flex: 0 0 auto !important;
    background: var(--body-background-fill) !important;
    border-radius: 20px !important;
    padding: 24px !important;
    text-align: center;
    box-shadow: 0 24px 60px rgba(0, 0, 0, .35);
}
"""

THEME = gr.themes.Soft(
    primary_hue="indigo",
    secondary_hue="cyan",
    font=[gr.themes.GoogleFont("Inter"), "sans-serif"]
)

# Gradio 6 moved theme/css from Blocks() to launch().
STYLE = {"theme": THEME, "css": CSS}
IS_GRADIO_6 = int(gr.__version__.split(".")[0]) >= 6


# --------------------------------------------------
# 4. Gradio application
# --------------------------------------------------

with gr.Blocks(
    title="AI Trip Planner",
    **({} if IS_GRADIO_6 else STYLE)
) as demo:

    gr.HTML(
        """
        <div id="hero">
            <h1>🌍 AI Trip Planner</h1>
            <p>Tell us what kind of trip you want, and our AI travel
               experts will find destinations that match.</p>
        </div>
        """
    )

    # Detected names, remembered per visitor.
    state_name = gr.State(DEFAULT_STATE)
    country_name = gr.State(DEFAULT_COUNTRY)

    # ----------------------------------------------
    # Starting location
    # ----------------------------------------------

    with gr.Column(elem_classes="card"):

        gr.Markdown("## 📍 Where are you starting from?")

        get_location_button = gr.Button("🎯 Get my location")

        # Hidden component receives browser geolocation data.
        location_data = gr.Textbox(visible="hidden")

        location_status = gr.Markdown()

        detected_location = gr.Textbox(
            label="Detected location",
            placeholder="Your detected location will appear here",
            interactive=False
        )

        confirm_location_button = gr.Button("✅ Use this location")

        starting_location = gr.Textbox(
            label="From where would you like to start?",
            placeholder="Example: Pune",
            value="Pune"
        )

    # ----------------------------------------------
    # Travel preferences
    # ----------------------------------------------

    with gr.Column(elem_classes="card"):

        gr.Markdown("## 🧳 Your travel preferences")

        with gr.Row():

            budget = gr.Dropdown(
                choices=["Budget", "Moderate", "Luxury"],
                label="💰 Budget",
                value="Moderate"
            )

            duration = gr.Dropdown(
                choices=[
                    "Weekend (2-3 days)",
                    "3-5 days",
                    "5-7 days",
                    "1-2 weeks",
                    "More than 2 weeks"
                ],
                label="🗓️ Trip duration",
                value="3-5 days"
            )

        with gr.Row():

            travel_type = gr.Dropdown(
                choices=["Solo", "Couple", "Family", "Friends", "Adventure"],
                label="👥 Travel type",
                value="Solo"
            )

            weather = gr.Dropdown(
                choices=["Cold", "Moderate", "Warm", "Any"],
                label="⛅ Preferred weather",
                value="Any"
            )

        country = gr.Dropdown(
            choices=destination_choices(),
            label="🗺️ Preferred destination",
            value=DEFAULT_COUNTRY
        )

        interests = gr.CheckboxGroup(
            choices=[
                "Adventure", "Nature", "Beaches", "Mountains",
                "Historical Places", "Food", "Culture", "Shopping",
                "Nightlife", "Relaxation"
            ],
            label="❤️ What interests you?",
            info="Select one or more interests."
        )

    generate_button = gr.Button("Explore Destinations ✨", elem_id="explore-btn")

    recommendation_output = gr.Markdown()

    # ----------------------------------------------
    # Location permission popup
    # ----------------------------------------------

    with gr.Column(visible=False, elem_id="location-modal") as location_modal:

        with gr.Column(elem_id="location-dialog"):

            gr.Markdown(
                "## 📍 Allow location access?\n\n"
                "We use your location to fill in your starting point, state "
                "and country. Your browser may ask you to confirm."
            )

            with gr.Row():
                deny_button = gr.Button("Not now", variant="secondary")
                allow_button = gr.Button("Allow", variant="primary")

    # ----------------------------------------------
    # Events
    # ----------------------------------------------

    get_location_button.click(
        fn=lambda: gr.update(visible=True),
        outputs=location_modal
    )

    deny_button.click(
        fn=lambda: (
            gr.update(visible=False),
            "ℹ️ No problem. Type your starting location below."
        ),
        outputs=[location_modal, location_status]
    )

    # Close the popup first, then ask the browser for the position.
    allow_button.click(
        fn=lambda: (gr.update(visible=False), "⏳ Detecting your location..."),
        outputs=[location_modal, location_status]
    ).then(
        fn=display_coordinates,
        inputs=[location_data, country, state_name, country_name],
        outputs=[
            location_status,
            detected_location,
            country,
            state_name,
            country_name
        ],
        js=GEOLOCATION_JS
    )

    confirm_location_button.click(
        fn=confirm_location,
        inputs=[detected_location],
        outputs=[starting_location]
    )

    generate_button.click(
        fn=plan_trip,
        inputs=[
            budget,
            duration,
            travel_type,
            weather,
            interests,
            starting_location,
            country
        ],
        outputs=recommendation_output
    )


# --------------------------------------------------
# 5. Launch application
# --------------------------------------------------

if __name__ == "__main__":

    demo.queue()

    demo.launch(**(STYLE if IS_GRADIO_6 else {}), share=True)