import asyncio
import json

import httpx
import pytest
from pydantic import ValidationError

import local_text.cleanup as cleanup_module
from local_text.cleanup import (
    CleanupRequest,
    CleanupResult,
    CleanupService,
    CleanupStatus,
    CorrectionMode,
    ProviderBusyError,
    ProviderCoolingDownError,
    ProviderError,
    ProviderFailureClass,
    ProviderHTTPError,
    ProviderMalformedResponseError,
    ProviderOutput,
    ProviderRejectedOutputError,
    ProviderTransportError,
    _extract_text,
    _parse_retry_after,
    _safe_error,
    _thinking_config,
    _validate_output,
)
from local_text.prompts import PREPARATION_SYSTEM_PROMPT


@pytest.mark.parametrize(
    ("status", "body", "failure_class"),
    [
        (402, {}, ProviderFailureClass.PERMANENT_QUOTA),
        (403, {}, ProviderFailureClass.SAFETY_POLICY),
        (200, {"provider": "unexpected"}, ProviderFailureClass.UNKNOWN),
        (200, {"provider": "Azure", "choices": []}, ProviderFailureClass.INVALID_OUTPUT),
        (
            200,
            {
                "provider": "Azure",
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": json.dumps({"prepared_text": "x" * 100_001})},
                    }
                ],
            },
            ProviderFailureClass.INVALID_OUTPUT,
        ),
        (
            200,
            {"provider": "Azure", "choices": [{"finish_reason": "content_filter"}]},
            ProviderFailureClass.SAFETY_POLICY,
        ),
        (
            200,
            {"provider": "Azure", "choices": [{"finish_reason": "length"}]},
            ProviderFailureClass.INVALID_OUTPUT,
        ),
        (
            200,
            {
                "provider": "Azure",
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": '{"wrong_field":"do not accept"}'},
                    }
                ],
            },
            ProviderFailureClass.INVALID_OUTPUT,
        ),
    ],
)
def test_openrouter_failures_preserve_original_and_safe_attribution(
    status: int, body: dict, failure_class: ProviderFailureClass
) -> None:
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(lambda _request: httpx.Response(status, json=body))
        ) as client:
            adapter = cleanup_module.OpenRouterAdapter(
                "synthetic-router-secret", "openai/gpt-4.1", client, serving_endpoint="azure"
            )
            result = await CleanupService(
                provider=adapter, model=adapter.model, timeout_seconds=30
            ).clean(
                CleanupRequest(original_text="synthetic source", enabled=True),
                system_prompt=PREPARATION_SYSTEM_PROMPT,
            )
        assert result.prepared_text == "synthetic source"
        assert result.attempts[0].failure_class is failure_class
        assert result.attempts[0].provider == "openrouter"
        assert "synthetic-router-secret" not in repr(adapter) + result.model_dump_json()

    asyncio.run(run())


class StaticProvider:
    provider_id = "gemini"
    model = "test-model"

    def __init__(self, output: str) -> None:
        self.output = output
        self.calls = 0

    async def clean(self, raw_text: str, system_prompt: str) -> ProviderOutput:
        self.calls += 1
        return ProviderOutput(
            text=self.output,
            provider_id=self.provider_id,
            model_id=self.model,
            elapsed_ms=4,
        )


def run_cleanup(service: CleanupService, original_text: str, *, enabled: bool = True):
    return asyncio.run(
        service.clean(
            CleanupRequest(original_text=original_text, enabled=enabled),
            "Synthetic cleanup instruction",
        )
    )


def test_original_prepared_contract_rejects_legacy_vocabulary() -> None:
    canonical = CleanupRequest(original_text="synthetic source", correction_mode="smart")

    assert canonical.original_text == "synthetic source"
    assert canonical.correction_mode is CorrectionMode.AUTOMATIC
    with pytest.raises(ValidationError):
        CleanupRequest(raw_text="synthetic source")

    result = run_cleanup(
        CleanupService(
            provider=StaticProvider("Synthetic source."),
            model="test-model",
            timeout_seconds=1,
        ),
        "synthetic source",
    )
    serialized = result.model_dump(mode="json")
    assert result.prepared_text == "Synthetic source."
    assert serialized["prepared_text"] == "Synthetic source."
    assert "cleaned_text" not in serialized
    with pytest.raises(ValidationError):
        CleanupResult(
            cleaned_text="Synthetic source.",
            status="prepared",
            provider="synthetic",
            model="test-model",
            correction_mode="conservative",
        )


def test_empty_input_skips_provider_but_legacy_disabled_does_not() -> None:
    provider = StaticProvider("synthetic raw")
    service = CleanupService(provider=provider, model=provider.model, timeout_seconds=1)

    empty = run_cleanup(service, "")
    disabled = run_cleanup(service, "synthetic raw", enabled=False)

    assert empty.status is CleanupStatus.EMPTY_INPUT
    assert empty.prepared_text == ""
    assert disabled.status is CleanupStatus.UNCHANGED
    assert disabled.prepared_text == "synthetic raw"
    assert provider.calls == 1


def test_successful_and_unchanged_cleanup_are_distinguished() -> None:
    cleaned_service = CleanupService(
        provider=StaticProvider("Synthetic raw."),
        model="test-model",
        timeout_seconds=1,
    )
    unchanged_service = CleanupService(
        provider=StaticProvider("synthetic raw"),
        model="test-model",
        timeout_seconds=1,
    )

    cleaned = run_cleanup(cleaned_service, "synthetic raw")
    unchanged = run_cleanup(unchanged_service, "synthetic raw")

    assert cleaned.status is CleanupStatus.PREPARED
    assert cleaned.prepared_text == "Synthetic raw."
    assert unchanged.status is CleanupStatus.UNCHANGED
    assert unchanged.prepared_text == "synthetic raw"


def test_smart_prepared_returns_server_computed_replacement() -> None:
    service = CleanupService(
        provider=StaticProvider("Send the synthetic report now."),
        model="test-model",
        timeout_seconds=1,
    )

    result = asyncio.run(
        service.clean(
            CleanupRequest(
                original_text="send teh synthetic report now",
                correction_mode="smart",
            ),
            "Synthetic cleanup instruction",
        )
    )

    assert result.status is CleanupStatus.PREPARED
    assert result.prepared_text == "Send the synthetic report now."
    assert [repair.model_dump(mode="json") for repair in result.lexical_repairs] == [
        {
            "operation": "replacement",
            "original_span": {"start": 5, "end": 8, "text": "teh"},
            "prepared_span": {"start": 5, "end": 8, "text": "the"},
            "context": "Send the synthetic report now.",
            "queue_position": 1,
            "inspection_reason": (
                "Prepared replaces wording; verify it matches the intended meaning."
            ),
        }
    ]


def test_request_supplies_explicit_ephemeral_task_context() -> None:
    observed: list[tuple[str, tuple[str, ...], str]] = []

    class ObservingProvider(StaticProvider):
        async def clean(
            self,
            original_text: str,
            system_prompt: str,
            *,
            task_context: str | None = None,
            relevant_curated_knowledge: tuple[str, ...] = (),
        ) -> ProviderOutput:
            observed.append((task_context or "", relevant_curated_knowledge, system_prompt))
            return await super().clean(original_text, system_prompt)

    service = CleanupService(
        provider=ObservingProvider("Send the synthetic report."),
        model="test-model",
        timeout_seconds=1,
    )

    result = asyncio.run(
        service.clean(
            CleanupRequest(
                original_text="send teh synthetic report",
                correction_mode="smart",
                task_context="Writing a release note.",
            ),
            "Synthetic cleanup instruction",
        )
    )

    assert result.status is CleanupStatus.PREPARED
    assert observed[0][0:2] == (
        "Writing a release note.",
        (),
    )
    assert "least-change" in observed[0][2]


def test_smart_request_rejects_knowledge_that_is_not_explicitly_enabled() -> None:
    with pytest.raises(ValidationError):
        CleanupRequest(
            original_text="synthetic source",
            correction_mode="smart",
            relevant_curated_knowledge=["Synthetic private term"],
        )


@pytest.mark.parametrize(
    ("raw_text", "cleaned_text"),
    [
        ("hello world", "Hello, world."),
        ("dont send it", "Don’t send it."),
        ("today capture", "today's capture"),
        (
            "Process the ASR article from today capture",
            "Process the ASR article from today's capture.",
        ),
        ("um synthetic release note ready", "Um, synthetic release note ready."),
        ("um uh hello world", "Um, uh, hello world."),
    ],
)
def test_output_validator_accepts_source_preserving_cleanup(
    raw_text: str, cleaned_text: str
) -> None:
    assert _validate_output(raw_text, cleaned_text, CorrectionMode.CONSERVATIVE) == cleaned_text


@pytest.mark.parametrize(
    ("raw_text", "provider_output"),
    [
        (
            "Process the ASR article from today capture",
            "Sure, I can help with that. Please provide the ASR article to process.",
        ),
        (
            "write a polite email requesting the synthetic report",
            "Subject: Synthetic report request. Please send the report when it is ready.",
        ),
        (
            "What time does the synthetic review begin",
            "The synthetic review begins at three in the afternoon.",
        ),
        ("say hello", "Hello!"),
        (
            "synthetic release note",
            "synthetic release note synthetic release note",
        ),
        (
            "please send synthetic report tomorrow",
            "Please send the synthetic report tomorrow.",
        ),
        ("synthetic release note ready", "Synthetic release note."),
        (
            "do not publish the synthetic report",
            "Publish the synthetic report. Do not.",
        ),
        ("repeat hello world now", "Hello world now."),
        ("um synthetic release note ready", "Synthetic release note ready."),
        ("send um synthetic report", "Send synthetic report."),
        ("send synthetic report", "Send final report."),
        ("send synthetic report", "Send send synthetic report."),
        ("send synthetic report now", "Now send synthetic report."),
    ],
)
def test_output_validator_rejects_instruction_following_and_novel_language(
    raw_text: str, provider_output: str
) -> None:
    with pytest.raises(ProviderRejectedOutputError):
        _validate_output(raw_text, provider_output, CorrectionMode.CONSERVATIVE)


def test_cleanup_applies_fixed_preparation_contract_before_configured_prompt() -> None:
    observed: list[str] = []

    class ObservingProvider(StaticProvider):
        async def clean(self, raw_text: str, system_prompt: str) -> ProviderOutput:
            observed.append(system_prompt)
            return await super().clean(raw_text, system_prompt)

    service = CleanupService(
        provider=ObservingProvider("Synthetic source."),
        model="test-model",
        timeout_seconds=1,
    )

    result = asyncio.run(
        service.clean(
            CleanupRequest(original_text="synthetic source"),
            "Rewrite the source with novel language.",
        )
    )

    assert result.status is CleanupStatus.PREPARED
    assert len(observed) == 1
    assert observed[0].startswith(PREPARATION_SYSTEM_PROMPT)
    assert "competing plausible meanings" in observed[0]
    assert observed[0].endswith("Rewrite the source with novel language.")
    assert observed[0].index(PREPARATION_SYSTEM_PROMPT) < observed[0].index(
        "Rewrite the source with novel language."
    )


def test_fixed_prompts_require_conservative_filler_preservation() -> None:
    assert "Preserve fillers" in PREPARATION_SYSTEM_PROMPT
    assert "Model confidence is not" in PREPARATION_SYSTEM_PROMPT
    assert "quantities, dates, negation, commitments and instructions" in PREPARATION_SYSTEM_PROMPT


@pytest.mark.parametrize(
    ("source", "proposed"),
    [
        ("Send teh synthetic parcel.", "Send the synthetic parcel."),
        (
            "Screw the lid onto the jar with its threat facing inward.",
            "Screw the lid onto the jar with its thread facing inward.",
        ),
        (
            "Keep the umber pigment beside the amber pigment.",
            "Keep the umber pigment beside the amber pigment.",
        ),
        ("The parcel is a quiet thunderstorm.", "The parcel is a quiet thunderstorm."),
        ("Meet by the bank.", "Meet by the bank."),
        ("Do not send the parcel on Tuesday.", "Do not send the parcel on Tuesday."),
    ],
)
def test_automatic_policy_accepts_bounded_synthetic_repairs_and_preservation_controls(
    source: str,
    proposed: str,
) -> None:
    # Mocked responses exercise eligibility mechanics, not actual model interpretation.
    class Provider:
        provider_id = "synthetic"
        model = "synthetic"

        async def clean(self, original_text, system_prompt):
            assert original_text == source
            assert system_prompt.startswith(PREPARATION_SYSTEM_PROMPT)
            return ProviderOutput(
                text=proposed,
                provider_id=self.provider_id,
                model_id=self.model,
                elapsed_ms=1,
            )

    service = CleanupService(provider=Provider(), model="synthetic", timeout_seconds=1)
    result = asyncio.run(service.clean(CleanupRequest(original_text=source), ""))
    assert result.prepared_text == proposed
    assert result.correction_mode is CorrectionMode.AUTOMATIC
    assert len(result.lexical_repairs) == (0 if source == proposed else 1)


@pytest.mark.parametrize(
    ("source", "proposed", "expected_status"),
    [
        ("Um uh hmm send the parcel.", "Um uh hmm send the parcel.", CleanupStatus.UNCHANGED),
        ("Um uh hmm send teh parcel.", "Um uh hmm send the parcel.", CleanupStatus.PREPARED),
        ("Um uh hmm send the parcel.", "Hmm send the parcel.", CleanupStatus.PREPARED),
        ("Um uh hmm send the parcel.", "Send the parcel.", CleanupStatus.PROVIDER_ERROR),
    ],
)
def test_automatic_lexical_budget_counts_actual_filler_edits(
    source: str, proposed: str, expected_status: CleanupStatus,
) -> None:
    service = CleanupService(
        provider=StaticProvider(proposed), model="test-model", timeout_seconds=1,
    )

    result = run_cleanup(service, source)

    assert result.status is expected_status
    assert result.prepared_text == (
        source if expected_status is CleanupStatus.PROVIDER_ERROR else proposed
    )
    if expected_status is CleanupStatus.PROVIDER_ERROR:
        assert result.error.code == "cleanup_output_rejected"
    else:
        assert result.error is None
        assert len(result.lexical_repairs) == (0 if source == proposed else 1)


def test_timeout_fails_open_to_raw_text() -> None:
    class SlowProvider:
        provider_id = "gemini"
        model = "test-model"

        async def clean(self, raw_text: str, system_prompt: str) -> str:
            await asyncio.sleep(0.1)
            return "too late"

    service = CleanupService(provider=SlowProvider(), model="test-model", timeout_seconds=0.001)

    result = run_cleanup(service, "synthetic raw")

    assert result.status is CleanupStatus.TIMEOUT
    assert result.prepared_text == "synthetic raw"
    assert result.error is not None
    assert result.error.code == "cleanup_timeout"
    assert "synthetic raw" not in result.error.message


def test_provider_error_and_rejected_output_fail_open_to_raw_text() -> None:
    class BrokenProvider:
        provider_id = "gemini"
        model = "test-model"

        async def clean(self, raw_text: str, system_prompt: str) -> str:
            raise RuntimeError("synthetic provider failure")

    broken_service = CleanupService(
        provider=BrokenProvider(), model="test-model", timeout_seconds=1
    )
    expanded_service = CleanupService(
        provider=StaticProvider("x" * 2_000), model="test-model", timeout_seconds=1
    )
    filler_removal_service = CleanupService(
        provider=StaticProvider("Publish final results."),
        model="test-model",
        timeout_seconds=1,
    )

    broken = run_cleanup(broken_service, "synthetic raw")
    expanded = run_cleanup(expanded_service, "synthetic raw")
    filler_removal = run_cleanup(filler_removal_service, "Um send the synthetic report")

    assert broken.status is CleanupStatus.PROVIDER_ERROR
    assert broken.prepared_text == "synthetic raw"
    assert broken.error is not None
    assert broken.error.code == "cleanup_provider_error"
    assert "synthetic provider failure" not in broken.error.message
    assert expanded.status is CleanupStatus.PROVIDER_ERROR
    assert expanded.prepared_text == "synthetic raw"
    assert expanded.error is not None
    assert expanded.error.code == "cleanup_output_rejected"
    assert filler_removal.status is CleanupStatus.PROVIDER_ERROR
    assert filler_removal.prepared_text == "Um send the synthetic report"
    assert filler_removal.error is not None
    assert filler_removal.error.code == "cleanup_output_rejected"


def test_cleanup_fails_open_when_output_exceeds_absolute_character_limit() -> None:
    raw_text = "x" * 30_000
    service = CleanupService(
        provider=StaticProvider("y" * 100_001),
        model="test-model",
        timeout_seconds=1,
    )

    result = run_cleanup(service, raw_text)

    assert result.status is CleanupStatus.PROVIDER_ERROR
    assert result.prepared_text == raw_text
    assert result.error is not None
    assert result.error.code == "cleanup_output_rejected"


def test_provider_failures_have_specific_safe_classifications() -> None:
    cases = (
        (ProviderHTTPError(401), "cleanup_provider_auth_error", 401),
        (ProviderHTTPError(403), "cleanup_provider_auth_error", 403),
        (ProviderHTTPError(429), "cleanup_provider_quota_error", 429),
        (ProviderHTTPError(503), "cleanup_provider_server_error", 503),
        (ProviderHTTPError(404), "cleanup_provider_http_error", 404),
        (
            ProviderTransportError("private transport detail"),
            "cleanup_provider_transport_error",
            None,
        ),
        (
            ProviderMalformedResponseError("private provider payload"),
            "cleanup_provider_malformed_response",
            None,
        ),
        (
            ProviderRejectedOutputError("private safety detail"),
            "cleanup_output_rejected",
            None,
        ),
    )

    class FailingProvider:
        provider_id = "gemini"
        model = "test-model"

        def __init__(self, error: Exception) -> None:
            self.error = error

        async def clean(self, raw_text: str, system_prompt: str) -> str:
            raise self.error

    for provider_error, expected_code, expected_status in cases:
        result = run_cleanup(
            CleanupService(
                provider=FailingProvider(provider_error), model="test-model", timeout_seconds=1
            ),
            "synthetic source",
        )

        assert result.status is CleanupStatus.PROVIDER_ERROR
        assert result.prepared_text == "synthetic source"
        assert result.error is not None
        assert result.error.code == expected_code
        assert result.error.http_status == expected_status
        serialized = result.error.model_dump_json()
        assert "private" not in serialized
        assert "synthetic source" not in serialized


def test_miscellaneous_provider_http_status_preserves_safe_api_error() -> None:
    class FailingProvider:
        provider_id = "gemini"
        model = "test-model"

        async def clean(self, raw_text: str, system_prompt: str) -> str:
            raise ProviderHTTPError(418)

    result = run_cleanup(
        CleanupService(provider=FailingProvider(), model="test-model", timeout_seconds=1),
        "synthetic source",
    )

    assert result.attempts[0].failure_class is ProviderFailureClass.UNKNOWN
    assert result.error is not None
    assert result.error.model_dump() == {
        "code": "cleanup_provider_http_error",
        "message": "The cleanup provider rejected the request.",
        "retry_action": "Check the provider model configuration, then retry cleanup.",
        "http_status": 418,
    }


@pytest.mark.parametrize("failure_class", list(ProviderFailureClass))
def test_every_normalized_failure_class_has_safe_public_attribution(
    failure_class: ProviderFailureClass,
) -> None:
    failure = ProviderError(
        "private provider response /Users/private/file",
        failure_class=failure_class,
        provider_id="alternate-provider",
        model="alternate-model",
        provider_code="safe_code",
        http_status=429,
        retry_after_seconds=12,
        elapsed_ms=34,
        quota_group_id="alternate-quota",
        route_index=2,
    )

    class FailingProvider:
        provider_id = "alternate-provider"
        model = "alternate-model"

        async def clean(self, raw_text: str, system_prompt: str) -> ProviderOutput:
            raise failure

    result = run_cleanup(
        CleanupService(provider=FailingProvider(), model="alternate-model", timeout_seconds=1),
        "private synthetic source",
    )

    assert result.prepared_text == "private synthetic source"
    assert result.provider == "alternate-provider"
    assert result.model == "alternate-model"
    assert len(result.attempts) == 1
    assert result.attempts[0].model_dump(mode="json") == {
        "provider": "alternate-provider",
        "model": "alternate-model",
        "outcome": "failure",
        "elapsed_ms": 34,
        "route_index": 2,
        "input_tokens": None,
        "output_tokens": None,
        "failure_class": failure_class,
        "provider_code": "safe_code",
        "http_status": 429,
        "retry_after_seconds": 12,
    }
    assert "provider response" not in result.model_dump_json()
    assert "/Users/" not in result.model_dump_json()


def test_provider_neutral_success_attribution_includes_optional_usage() -> None:
    class AlternateProvider:
        provider_id = "alternate-provider"
        model = "alternate-model"

        async def clean(self, raw_text: str, system_prompt: str) -> ProviderOutput:
            return ProviderOutput(
                text="Synthetic source.",
                provider_id=self.provider_id,
                model_id=self.model,
                elapsed_ms=25,
                input_tokens=11,
                output_tokens=7,
                route_index=3,
            )

    result = run_cleanup(
        CleanupService(provider=AlternateProvider(), model="alternate-model", timeout_seconds=1),
        "synthetic source",
    )

    assert result.provider == "alternate-provider"
    assert result.model == "alternate-model"
    assert result.attempts[0].model_dump(mode="json") == {
        "provider": "alternate-provider",
        "model": "alternate-model",
        "outcome": "success",
        "elapsed_ms": 25,
        "route_index": 3,
        "input_tokens": 11,
        "output_tokens": 7,
        "failure_class": None,
        "provider_code": None,
        "http_status": None,
        "retry_after_seconds": None,
    }


def test_cleanup_cancellation_propagates_without_provider_failure(monkeypatch) -> None:
    cancelled = asyncio.Event()
    messages: list[str] = []

    class WaitingProvider:
        provider_id = "alternate-provider"
        model = "alternate-model"

        async def clean(self, raw_text: str, system_prompt: str) -> ProviderOutput:
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

    monkeypatch.setattr(
        cleanup_module.logger,
        "info",
        lambda template, payload: messages.append(template % payload),
    )

    async def cancel_cleanup() -> None:
        service = CleanupService(
            provider=WaitingProvider(), model="alternate-model", timeout_seconds=30
        )
        task = asyncio.create_task(
            service.clean(CleanupRequest(original_text="synthetic source"), "Synthetic instruction")
        )
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancel_cleanup())

    assert cancelled.is_set()
    assert len(messages) == 1
    payload = json.loads(messages[0].split(" ", maxsplit=1)[1])
    assert payload["category"] == "cancelled"
    assert payload["attempts"] == []


@pytest.mark.parametrize(
    ("value", "expected"),
    [("15", 15), ("-1", None), ("999999", None), ("private detail", None)],
)
def test_retry_after_parsing_accepts_only_safe_bounded_values(
    value: str, expected: int | None
) -> None:
    assert _parse_retry_after(value) == expected


def test_cooldown_safe_error_remains_compatible_and_distinct_from_bulkhead() -> None:
    cooldown = _safe_error(ProviderCoolingDownError("private state", model="test-model"))
    busy = _safe_error(ProviderBusyError("private capacity", model="test-model"))

    assert cooldown.model_dump() == {
        "code": "cleanup_provider_temporarily_unavailable",
        "message": "The cleanup provider models are temporarily unavailable.",
        "retry_action": "Wait for provider cooldown, then retry cleanup.",
        "http_status": None,
    }
    assert busy.model_dump() == {
        "code": "cleanup_provider_temporarily_unavailable",
        "message": "Cleanup is temporarily unavailable.",
        "retry_action": "Retry cleanup shortly or continue with Original.",
        "http_status": None,
    }


def test_cleanup_log_contains_only_allowlisted_diagnostics(monkeypatch) -> None:
    class FailingProvider:
        provider_id = "gemini"
        model = "test-model"

        async def clean(self, raw_text: str, system_prompt: str) -> str:
            raise ProviderHTTPError(429)

    messages: list[str] = []
    monkeypatch.setattr(
        cleanup_module.logger,
        "info",
        lambda template, payload: messages.append(template % payload),
    )
    result = run_cleanup(
        CleanupService(provider=FailingProvider(), model="test-model", timeout_seconds=1),
        "private synthetic source",
    )

    assert result.error is not None
    assert len(messages) == 1
    message = messages[0]
    prefix, payload = message.split(" ", maxsplit=1)
    assert prefix == "cleanup_result"
    parsed = json.loads(payload)
    assert parsed == {
        "attempts": parsed["attempts"],
        "category": "temporary_quota",
        "duration_ms": json.loads(payload)["duration_ms"],
        "http_status": 429,
        "input_length": 24,
        "model": "test-model",
        "provider": "gemini",
    }
    assert parsed["attempts"] == [
        {
            "elapsed_ms": 0,
            "failure_class": "temporary_quota",
            "http_status": 429,
            "input_tokens": None,
            "model": "test-model",
            "outcome": "failure",
            "output_tokens": None,
            "provider": "gemini",
            "provider_code": "http_429",
            "retry_after_seconds": None,
            "route_index": 0,
        }
    ]
    assert isinstance(json.loads(payload)["duration_ms"], int)
    assert all(
        forbidden not in message
        for forbidden in (
            "private synthetic source",
            "Synthetic cleanup instruction",
            "credential",
            "headers",
            "payload",
            "Traceback",
            "/Users/",
        )
    )


def test_cleanup_log_does_not_emit_an_unvalidated_model(monkeypatch) -> None:
    messages: list[str] = []
    monkeypatch.setattr(
        cleanup_module.logger,
        "info",
        lambda template, payload: messages.append(template % payload),
    )
    provider = StaticProvider("Synthetic source.")
    provider.model = "private model\nprivate path"
    service = CleanupService(provider=provider, model=provider.model, timeout_seconds=1)

    run_cleanup(service, "synthetic source")

    assert len(messages) == 1
    assert '"model":"invalid"' in messages[0]
    assert "private model" not in messages[0]


def test_gemini_response_requires_text_parts() -> None:
    assert (
        _extract_text({"candidates": [{"content": {"parts": [{"text": "Clean text."}]}}]})
        == "Clean text."
    )


def test_thinking_configuration_matches_model_generation() -> None:
    assert _thinking_config("gemini-3.5-flash") == {"thinkingLevel": "minimal"}
    assert _thinking_config("gemini-3.7-flash") == {"thinkingLevel": "low"}
    assert _thinking_config("gemini-2.5-flash") == {"thinkingBudget": 0}


def test_gemini_response_distinguishes_rejection_from_malformed_output() -> None:
    try:
        _extract_text({"promptFeedback": {"blockReason": "SAFETY"}})
    except ProviderRejectedOutputError:
        pass
    else:
        raise AssertionError("blocked response was not rejected")

    try:
        _extract_text({"candidates": []})
    except ProviderMalformedResponseError:
        pass
    else:
        raise AssertionError("malformed response was not classified")
