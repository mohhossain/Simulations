"""Read-only Buffer authentication and channel preflight; never print credentials."""
import json
import os
import sys
import urllib.error
import urllib.request

ENDPOINT = 'https://api.buffer.com'
SERVICES = {'instagram', 'tiktok', 'youtube'}


def graphql(key, query, variables=None):
    payload = json.dumps({'query': query, 'variables': variables or {}}).encode()
    request = urllib.request.Request(ENDPOINT, data=payload, headers={
        'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json',
    })
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f'Buffer returned HTTP {exc.code}') from None
    except (OSError, ValueError):
        raise RuntimeError('Buffer request failed or returned invalid JSON') from None
    if result.get('errors') or not result.get('data'):
        raise RuntimeError('Buffer GraphQL request failed; check key scopes and API access')
    return result['data']


def inspect(key):
    organizations = graphql(key, '{ account { organizations { id } } }')['account']['organizations']
    matches = []
    for org in organizations:
        channels = graphql(key, '''query Channels($org: OrganizationId!) {
            channels(input: {organizationId: $org}) {
                name displayName service type externalLink isDisconnected isLocked isQueuePaused allowedActions
            }
        }''', {'org': org['id']})['channels']
        relevant = [ch for ch in channels if ch['service'].lower() in SERVICES]
        if {ch['service'].lower() for ch in relevant} == SERVICES:
            matches.append(relevant)
    if len(matches) != 1:
        raise RuntimeError('Expected exactly one organization containing all three services; manual selection required')
    channels = matches[0]
    if len(channels) != 3:
        raise RuntimeError('Expected exactly one channel per service; manual selection required')
    for ch in sorted(channels, key=lambda x: x['service']):
        print(json.dumps({k: ch.get(k) for k in ('service', 'name', 'displayName', 'externalLink', 'type', 'isDisconnected', 'isLocked', 'isQueuePaused', 'allowedActions')}, ensure_ascii=True))
    if any(ch['isDisconnected'] or ch['isLocked'] or ch['isQueuePaused'] for ch in channels):
        raise RuntimeError('At least one matched channel is disconnected, locked or paused')
    if any(ch['service'].lower() == 'instagram' and ch['type'].lower() == 'profile' for ch in channels):
        raise RuntimeError('Instagram personal profiles support notification publishing only')
    print('Read-only preflight passed. Confirm these public handles before any publishing test.')


if __name__ == '__main__':
    key = os.environ.get('BUFFER_API_KEY', '').strip()
    if not key:
        sys.exit('BUFFER_API_KEY is missing; set it as an encrypted GitHub Actions secret.')
    try:
        inspect(key)
    except (RuntimeError, KeyError, TypeError, AttributeError):
        # Do not include arbitrary response bodies, exception traces, or credentials in public CI logs.
        sys.exit('Buffer preflight failed. Confirm API scopes, connection state and organization selection.')
