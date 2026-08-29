from matraix.provider_credentials import (
    canonicalize_persona_model,
    credential_env_templates,
    format_credential_preflight,
    resolve_provider_credential,
)


def test_resolve_openai_and_dashscope(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DASHSCOPE_API_KEY", raising=False)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    openai = resolve_provider_credential("openai/gpt-4o-mini")
    assert openai.provider == "OpenAI"
    assert openai.env_var == "OPENAI_API_KEY"
    assert openai.present is False
    monkeypatch.setenv("DASHSCOPE_API_KEY", "sk-test")
    dash = resolve_provider_credential("dashscope/qwen-plus")
    assert dash.provider == "DashScope"
    assert dash.env_var == "DASHSCOPE_API_KEY"
    assert dash.present is True
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-deepseek")
    official = resolve_provider_credential("deepseek/deepseek-v4-flash")
    assert official.provider == "DeepSeek"
    assert official.env_var == "DEEPSEEK_API_KEY"
    assert official.present is True
    aliased = resolve_provider_credential("dashscope/deepseek-v4-flash")
    assert aliased.provider == "DeepSeek"
    assert aliased.env_var == "DEEPSEEK_API_KEY"
    assert aliased.model_name == "deepseek/deepseek-v4-flash"


def test_credential_env_templates_for_deepseek() -> None:
    env = credential_env_templates("dashscope/deepseek-v4-flash")
    assert env["DEEPSEEK_API_KEY"] == "${DEEPSEEK_API_KEY}"
    assert "LLM_API_KEY" in env
    assert "DEEPSEEK_API_BASE" in env


def test_canonicalize_dashscope_deepseek_to_official() -> None:
    assert (
        canonicalize_persona_model("dashscope/deepseek-v4-flash")
        == "deepseek/deepseek-v4-flash"
    )
    assert canonicalize_persona_model("deepseek/deepseek-v4-pro") == (
        "deepseek/deepseek-v4-pro"
    )


def test_resolve_anthropic_default_and_bare_model() -> None:
    assert resolve_provider_credential("anthropic/claude-sonnet-4-6").env_var == (
        "ANTHROPIC_API_KEY"
    )
    assert resolve_provider_credential("claude-sonnet-4-6").provider == "Anthropic"


def test_format_preflight_never_prints_secret(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-should-not-appear")
    lines = format_credential_preflight("openai/gpt-4o-mini")
    joined = "\n".join(lines)
    assert "OPENAI_API_KEY present" in joined
    assert "sk-secret" not in joined
    assert "Credential value: not inspected" in joined
