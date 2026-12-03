"""Bounded diagnostics for the two public identification blocks only."""
def describe(raw, address, pointer, signature, length):
    prefix=raw[:16]
    known=[f'{s.decode()}@{prefix.find(s)}' for s in
           (b'RT64',b'RCAP',b'RS64',b'RC64',b'CP63',b'RFC1',b'RFC2',b'OR64') if s in prefix]
    return (f'device=0x{address:02X} register=0x{pointer:04X} '
            f'expected={signature.decode()} length={len(raw)} expected_length={length} '
            f'first16={prefix.hex(" ")} all_zero={bool(raw) and not any(raw)} '
            f'all_ff={bool(raw) and all(b==255 for b in raw)} '
            f'known_signatures={",".join(known) or "none"}')


def decode_identification(raw, address, pointer, decoder):
    allowed={(0x2a,0x1180):(b'RCAP',16),(0x2b,0x1200):(b'RT64',128)}
    signature,length=allowed[address,pointer]
    try:
        return decoder(raw)
    except ValueError as exc:
        raise ValueError(f'{exc}; {describe(raw,address,pointer,signature,length)}') from exc
