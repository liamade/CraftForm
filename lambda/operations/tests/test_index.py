import base64
import json
from typing import Any

import index
import pytest
from nacl.signing import SigningKey

# generate a signing key and its corresponding public key for testing purposes
signing_key = SigningKey.generate()
public_key = signing_key.verify_key.encode().hex()  # hex because index.py does bytes.fromhex()
# this is the public key that index.py will use to verify signatures


# any string works, nothing validates it -- it's only here because it's part of what gets signed
timestamp = "what a save!"




def fake_event(body: dict[str, Any], is_base64: bool = False) -> dict[str, Any]:

    # dump ONCE and reuse the string. the signature covers these exact bytes, so calling
    # json.dumps twice risks two different strings and a 401 with nothing to explain it
    raw = json.dumps(body)

    # index.py verifies timestamp + body concatenated, so sign the exact same thing
    signature = signing_key.sign((timestamp + raw).encode()).signature.hex()

    return {
        "headers": {
            "x-signature-ed25519": signature,
            "x-signature-timestamp": timestamp,
        },
        # api gateway hands lambda a str either way -- base64 only scrambles what's inside it
        "body": base64.b64encode(raw.encode()).decode() if is_base64 else raw,
        "isBase64Encoded": is_base64,
    }


def monkey_discord_public_key():
    return public_key


def monkey_handle(subcommand, options, body):
    return ["stinky", subcommand, type(body)]


# route/command mapping for testing purposes
test_commands_valid = [
    ("server", "handle", 2, {"options": [{"name": "liamade"}]}, ["stinky", "liamade", dict]),
    ("update", "handle", 2, {}, ["stinky", None, dict]),
    ("template", "handle", 2, {"options": [{"name": "liamade"}]}, ["stinky", "liamade", dict]),
    ("region", "handle", 2, {"options": [{"name": "liamade"}]}, ["stinky", "liamade", dict]),
    ("region", "handle", 3, {"custom_id": "region:liamade"}, ["stinky", "liamade", dict]),
    ("server", "handle", 3, {"custom_id": "server:liamade"}, ["stinky", "liamade", dict])
]


@pytest.mark.parametrize("command, function, discord_type, extra_data, expected", test_commands_valid)
def test_command_routes_valid(command, function, discord_type, extra_data, expected, monkeypatch):

    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    module = getattr(index, command)
    monkeypatch.setattr(module, function, monkey_handle)

    event = fake_event({"type": discord_type, "data": {"name": command, **extra_data}})

    assert index.handler(event, None) == expected




def monkey_patch_pong():
    return "made it"


def test_pong(monkeypatch):

    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    monkeypatch.setattr(index.responses, "pong", monkey_patch_pong)
    assert index.handler(fake_event({"type": 1, "data": {"name": "pong"}}), None) == "made it"


def monkey_patch_autocomplete(options):
    return options


def test_autocomplete_route_valid(monkeypatch):
    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    monkeypatch.setattr(index.server, "autocomplete", monkey_patch_autocomplete)
    assert index.handler(fake_event({"type": 4, "data": {"name": "server", "options": "words"}}), None) == "words"



def monkey_patch_plain_message(message):
    return "made it"


test_type_invalid = [2,3,5]

@pytest.mark.parametrize("discord_type", test_type_invalid)
def test_no_subcommand(monkeypatch, discord_type):
    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    monkeypatch.setattr(index.responses, "plain_message", monkey_patch_plain_message)
    assert index.handler(fake_event({"type": discord_type, "data": {"name": "server", "options": []}}), None) == "made it"

def test_unknown_command(monkeypatch):
    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    monkeypatch.setattr(index.responses, "plain_message", monkey_patch_plain_message)
    assert index.handler(fake_event({"type": 2, "data": {"name": "choogus"}}), None) == "made it"

def test_autocomplete_route_invalid(monkeypatch):
    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    monkeypatch.setattr(index.responses, "autocomplete", monkey_patch_autocomplete)
    assert index.handler(fake_event({"type": 4, "data": {"name": "server", "options": []}}), None) == []

def test_autocomplete_route_no_options(monkeypatch):
    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    monkeypatch.setattr(index.responses, "autocomplete", monkey_patch_autocomplete)
    assert index.handler(fake_event({"type": 4, "data": {"name": "server"}}), None) == []
    
def test_autocomplete_route_unkown_command(monkeypatch):
    monkeypatch.setattr(index.ssm, "get_discord_public_key", monkey_discord_public_key)
    monkeypatch.setattr(index.responses, "autocomplete", monkey_patch_autocomplete)
    assert index.handler(fake_event({"type": 4, "data": {"name": "unknown", "options": []}}), None) == []

