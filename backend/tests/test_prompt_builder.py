from app import config
from app.services import prompt_builder

PASSAGES = [
    {"filename": "esp32.pdf", "page_number": 12, "text": "VDD is 3.0 V to 3.6 V."},
    {"filename": "sensor.pdf", "page_number": 3, "text": "Idle current is 5 uA."},
]


def test_messages_have_system_rules_and_user_content():
    messages = prompt_builder.build_messages("What is VDD?", PASSAGES)

    assert [m["role"] for m in messages] == ["system", "user"]
    # the model is told exactly which sentence to use when it cannot answer
    assert config.NO_ANSWER_MESSAGE in messages[0]["content"]


def test_passages_are_numbered_and_labelled_with_source():
    user_message = prompt_builder.build_messages("What is VDD?", PASSAGES)[1]["content"]

    assert "[1] (esp32.pdf, page 12)\nVDD is 3.0 V to 3.6 V." in user_message
    assert "[2] (sensor.pdf, page 3)\nIdle current is 5 uA." in user_message
    assert user_message.endswith("Question: What is VDD?")
