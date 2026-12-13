from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[2]


def test_serverless_pilot_contract_declares_canonical_envelopes_and_states():
    contract = yaml.safe_load((ROOT / "contracts/serverless_pilot.yaml").read_text())

    assert contract["filePurposes"] == ["master", "assistant-projection", "assistant-requests"]
    assert contract["requestStates"] == ["QUEUED", "SUBMITTED", "APPROVED", "REJECTED", "STALE", "REVOKED"]
    assert set(contract["schemas"]) >= {
        "WorkspaceManifest", "AssistantProjection", "MutationRequest", "MutationDecision", "PilotKeyMetadata",
    }
    for schema in contract["schemas"].values():
        assert "passphrase" not in str(schema).lower()
        assert "privatekey" not in str(schema).lower()


def test_serverless_pilot_contract_requires_encrypted_payloads():
    contract = yaml.safe_load((ROOT / "contracts/serverless_pilot.yaml").read_text())

    assert contract["encryption"]["algorithm"] == "AES-256-GCM"
    assert contract["encryption"]["requestKeyWrapping"] == "RSA-OAEP-SHA-256"
    assert contract["encryption"]["signatures"] == "DEFERRED"
