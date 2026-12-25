import gradio as gr

from tools import (collect_preferences, recommend_destination)

def plan_trip(
        budget,
        duration,
        travel_type,
        weather,
        interests,
        starting_location,
        country
):
    preferences = collect_preferences(
        budget=budget,
        duration=duration,
        travel_type=travel_type,
        weather=weather,
        interests=interests,
        starting_location=starting_location,
        country=country
    )
    yield "🧠 Analyzing your travel preferences..."
    recommendations, model_alias = recommend_destination(preferences)
    yield f"""
       🤖 **{model_alias} is working on your trip!**

       ✨ Here are your personalized recommendations:

       {recommendations}
       """
    return recommendations


#Gradio UI
with gr.Blocks(title="Where do you want to go") as demo:
    gr.Markdown("# Trip Assist")
    gr.Markdown(
        "Let us know your preferences"
        "Let the magic happen"
    )

    with gr.Row():
        budget = gr.Dropdown(
            choices = ["Budget", "Moderate", "Luxury"],
            label = "Your Budget",
            value = "Moderate"
        )

        duration = gr.Slider(
            minimum = 1,
            maximum = 15,
            value = 3,
            step = 1 ,
            label = "How many hours do you want to travel?",
        )

    with gr.Row():
        travel_type = gr.CheckboxGroup(
            choices = ["Solo", "Friends", "Family", "Couple"],
            label = "How would you like to travel?",
            value = "Solo"
        )

        weather = gr.Radio(
            choices = ["Cold", "Pleasant", "Warm", "Any"],
            label = "Preferred Weather?",
            value = "Pleasant"
        )

    interests = gr.CheckboxGroup(
        choices=[
            "Adventure",
            "Beaches",
            "Mountains",
            "Historical Places",
            "Nature",
            "Food"
        ],
        label="What interests you?",
        value=["Mountains", "Adventure"]
    )

    with gr.Row():
        starting_location = gr.Textbox(
            label="From where you would like to start?",
            placeholder="Example: Pune",
            value="Pune"
        )

        country = gr.Dropdown(
            choices=["District", "State", "India", "International", "Any"],
            label = "Preferred Destination?",
            value = "India"
        )

    submit_button = gr.Button("Find my Destination 🪄", variant="primary")
    output = gr.Markdown(
        label="Our Recommendations"
    )

    submit_button.click(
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
        outputs=output
    )


if __name__ == "__main__":
    demo.launch()