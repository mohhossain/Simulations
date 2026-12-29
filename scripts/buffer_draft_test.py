"""One controlled media-upload test: create drafts only on three verified channels."""
import base64
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request
from verify_buffer import graphql

EXPECTED = {
    'instagram': 'https://instagram.com/vortheory',
    'tiktok': 'https://tiktok.com/@vortheory',
    'youtube': 'https://www.youtube.com/channel/UCEYzV5MJK3yVlalYLH-9ELw',
}
CAPTION = ('Can randomness calculate pi? We sample one million uniformly random points. '
           'The fraction inside the unit circle, multiplied by four, estimates pi. '
           'An actual seeded numerical experiment; every 20th point is displayed. '
           '#Vortheory #Mathematics #MonteCarlo #Simulation')


def channels(key):
    orgs = graphql(key, '{ account { organizations { id } } }')['account']['organizations']
    matches = []
    for org in orgs:
        data = graphql(key, '''query C($org: OrganizationId!) {
          channels(input:{organizationId:$org}) {
            id service externalLink isDisconnected isLocked isQueuePaused allowedActions
          }
        }''', {'org': org['id']})['channels']
        target = [c for c in data if EXPECTED.get(c['service']) == c['externalLink']]
        if len(target) == 3 and {c['service'] for c in target} == set(EXPECTED):
            matches.append((org['id'], target))
    if len(matches) != 1:
        raise RuntimeError('Channel identity mismatch; nothing uploaded')
    org, target = matches[0]
    for c in target:
        if c['isDisconnected'] or c['isLocked'] or c['isQueuePaused'] or 'scheduleUpdates' not in c['allowedActions']:
            raise RuntimeError('Channel not ready; nothing uploaded')
    return org, target


def upload(key, org, video):
    data = video.read_bytes()
    if not data or len(data) > 100 * 1024 * 1024:
        raise RuntimeError('Video outside single-upload size limit')
    def b64(s): return base64.b64encode(s.encode()).decode('ascii')
    request = urllib.request.Request('https://uploads.buffer.com/uploads', data=data, headers={
        'Authorization': 'Bearer ' + key, 'Tus-Resumable': '1.0.0',
        'Content-Type': 'application/offset+octet-stream', 'Upload-Length': str(len(data)),
        'Upload-Metadata': f'filename {b64(video.name)},organizationId {b64(org)}',
    })
    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.load(response)
    if result.get('status') != 'ready' or result.get('type') != 'video' or not result.get('id'):
        raise RuntimeError('Buffer video asset not ready')
    print('Video asset uploaded and ready; no public post created.')
    return result['id']


def draft(key, channel, asset_id):
    service = channel['service']
    metadata = {
        'instagram': {'type': 'reel', 'shouldShareToFeed': True},
        'youtube': {'type': 'short', 'title': 'Can randomness calculate pi?', 'categoryId': '28', 'privacy': 'private', 'madeForKids': False, 'notifySubscribers': False},
        'tiktok': {},
    }
    inputs = {'channelId': channel['id'], 'text': CAPTION, 'mode': 'addToQueue',
        'schedulingType': 'automatic', 'saveToDraft': True, 'needsApproval': False,
        'aiAssisted': True, 'assets': [{'video': {'id': asset_id}}],
        'metadata': {service: metadata[service]}}
    result = graphql(key, '''mutation Draft($input: CreatePostInput!) {
      createPost(input: $input) {
        __typename
        ... on PostActionSuccess { post { id status } }
      }
    }''', {'input': inputs})['createPost']
    if result['__typename'] != 'PostActionSuccess' or result['post']['status'] != 'draft':
        raise RuntimeError(f'{service}: draft not confirmed ({result["__typename"]})')
    print(f'{service}: draft creation verified; not scheduled or published.')


if __name__ == '__main__':
    try:
        key = os.environ['BUFFER_API_KEY']
        org, target = channels(key)
        asset = upload(key, org, Path(sys.argv[1]))
        for channel in target:
            draft(key, channel, asset)
    except urllib.error.HTTPError as e:
        sys.exit(f'Buffer media request returned HTTP {e.code}; inspect permissions before retrying.')
    except RuntimeError as e:
        sys.exit(str(e))
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        sys.exit('Buffer draft test failed; check existing drafts before retrying.')
