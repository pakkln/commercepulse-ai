import gradio as gr


SAVED_MODE = "Saved benchmark (no API calls)"
LIVE_MODE = "Live generation"


def prompt_selector_update(mode):
    return gr.Radio(interactive=mode == LIVE_MODE)
