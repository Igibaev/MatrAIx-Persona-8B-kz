from backend.service.application_task_metadata import title_from_harbor_task_name


def test_title_from_harbor_task_name():
    # The application-type prefix is metadata (``metadata.type``), so display
    # titles drop it instead of repeating it.
    assert (
        title_from_harbor_task_name("application/web-playwright-quote-choice")
        == "Playwright Quote Choice"
    )
    assert (
        title_from_harbor_task_name("application/survey-nike-air-max-dn")
        == "Nike Air Max Dn"
    )
    assert (
        title_from_harbor_task_name("application/survey-product-feedback")
        == "Product Feedback"
    )
    assert (
        title_from_harbor_task_name("application/chat-meal-planning-nutrition")
        == "Meal Planning Nutrition"
    )
    assert (
        title_from_harbor_task_name("application/chat-openbb-corporate-action-honesty")
        == "OpenBB Corporate Action Honesty"
    )
    assert (
        title_from_harbor_task_name("application/os-app-macos-stocks-mu-sentiment")
        == "Stocks MU Sentiment"
    )
    # Legacy Harbor names still parse.
    assert (
        title_from_harbor_task_name("matraix/application-chat-api-support-chatbot")
        == "API Support Chatbot"
    )


def test_metadata_title_overrides_derived_title():
    from pathlib import Path

    from backend.service.application_task_metadata import parse_application_task

    repo_root = Path(__file__).resolve().parents[4]
    record = parse_application_task(
        repo_root / "application" / "tasks" / "example-survey-ru_kaspi-app-feedback"
    )
    assert record is not None
    assert record.title == "Обратная связь по мобильному приложению Kaspi.kz"

    derived = parse_application_task(
        repo_root / "application" / "tasks" / "example-survey_product-feedback"
    )
    assert derived is not None
    assert derived.title == "Product Feedback"
