"""Percent-encoding helpers for the two GamePigeon encoding layers.

Layer 1 - the ``data=`` URL parameter (OUTER).
    The ciphertext is placed into ``data:?ver=N&data=<ciphertext>``. Any char
    that would break query parsing is percent-escaped. We escape the structural
    set ``% & = ? #`` and leave everything else literal. The receiver runs a
    standard URL decode, so this always recovers the exact ciphertext.

    NOTE: the app's own escaping is content-dependent and NOT reproducible with a
    static rule (it sometimes escapes ',', ':' and sometimes not). Byte-identical
    reproduction of a capture is therefore neither achievable nor required — only
    decode-correctness is, which this guarantees.

Layer 2 - the ``replay=`` value inside the decrypted plaintext query (INNER).
    The replay uses ``&`` ``#`` ``|`` as structural separators, which collide
    with the outer query, so inside the plaintext they are stored as
    ``%26`` ``%23`` ``%7C`` respectively. ':' and ',' stay literal.
"""

# ---- Layer 1: data= parameter ------------------------------------------------

_OUTER = {"%": "%25", "&": "%26", "=": "%3D", "?": "%3F", "#": "%23"}


def data_encode(ciphertext: str) -> str:
    """Encode ciphertext for the ``data=`` query parameter (decode-correct)."""
    out = ciphertext.replace("%", "%25")  # must be first
    for ch, esc in _OUTER.items():
        if ch == "%":
            continue
        out = out.replace(ch, esc)
    return out


def data_decode(value: str) -> str:
    """Inverse of :func:`data_encode`. Also handles captures with extra escapes."""
    from urllib.parse import unquote

    return unquote(value)


# ---- Layer 2: replay= value --------------------------------------------------

_INNER_ENC = (("&", "%26"), ("#", "%23"), ("|", "%7C"))


def replay_encode(readable: str) -> str:
    """Readable replay ('&d:..#..|..') -> plaintext-query form ('%26d:..%23..%7C..')."""
    out = readable
    for ch, esc in _INNER_ENC:
        out = out.replace(ch, esc)
    return out


def replay_decode(stored: str) -> str:
    """Inverse of :func:`replay_encode`."""
    out = stored
    for ch, esc in _INNER_ENC:
        out = out.replace(esc, ch)
    return out
