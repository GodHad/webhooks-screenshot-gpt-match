import hmac


def verify_secret(received: str, expected: str) -> bool:
    return hmac.compare_digest(received, expected)

