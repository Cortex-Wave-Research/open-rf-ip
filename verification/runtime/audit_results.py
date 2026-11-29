"""Cross-check CPU bus-derived starts against confirmed host command tuples."""
import json
from pathlib import Path


def audit(result):
    assert result['result'] == 'PASS'
    expected, seen = [], set()
    for response in result['command_responses']:
        key = (response['session'], response['sequence'])
        if response['error'] or response['state'] != 4 or key in seen:
            continue
        seen.add(key)
        if response['opcode'] not in (3, 6):
            continue
        config = response['config']
        step = config[3] - (1 << 32) if config[3] & (1 << 31) else config[3]
        expected.append([config[2], step, config[4], bool(config[5])])
    assert result['configurations'] == expected, (result['configurations'], expected)
    assert result['starts'] == len(expected)
    assert result['all_iq_flag_mismatches'] == 0 and result['legacy_capture_exact']
    assert result['exact_samples'] > 1024
    return {'result': 'PASS', 'starts_checked': len(expected),
            'exact_samples': result['exact_samples']}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('results', type=Path, nargs='+')
    args = parser.parse_args()
    records = [json.loads(path.read_text()) for path in args.results]
    for path, record in zip(args.results, records):
        print(path, audit(record))
    if len(records) > 1:
        # Awaiting clock-task shutdown may retire one final idle edge compared
        # with the earlier cancellation harness. Never normalize waveform data,
        # command results, counts, resets or configuration transitions.
        functional = [{k: v for k, v in record.items() if k != 'cycles'}
                      for record in records]
        assert all(record == functional[0] for record in functional[1:])
        cycles = [record['cycles'] for record in records]
        assert max(cycles) - min(cycles) <= 1, cycles
        print('Cross-simulator numerical results and command responses: IDENTICAL')
        print('Observed cycle counts (at most one final idle teardown edge):', cycles)
