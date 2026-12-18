"""Builds the demo catalog JSON (titles, seasons, episodes, genres) used by the client's demo mode."""
import json, random, re, sys
from catalog import T, G, FIRST, LAST

OUT = sys.argv[1]
TODAY = '2026-12-18'
STREAMS = [
    'https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8',
    'https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8',
    'https://devstreaming-cdn.apple.com/videos/streaming/examples/img_bipbop_adv_example_ts/master.m3u8',
]
EP_WORDS = ['Arrival', 'The Offer', 'Low Tide', 'Paper Trail', 'Crossing', 'Blind Spot', 'Homecoming', 'The Long Night', 'Fault Lines',
            'Second Chances', 'Smoke', 'Open Water', 'Echoes', 'The Ledger', 'Breaking Point', 'First Light', 'Old Debts', 'Countdown', 'Ashes', 'Finale']

def slugify(s): return re.sub(r'[^a-z0-9]+', '-', s.lower().replace('’', '')).strip('-')

def oid(n): return f'{n:024x}'

for i, t in enumerate(T): t['slug'] = slugify(t['title'])



rnd = random.Random(42)
people = {}
def person(name):
    if name not in people: people[name] = {'id': oid(0x9000 + len(people)), 'name': name, 'profileUrl': ''}
    return people[name]

titles, details, seasons_out, episodes_out = [], {}, {}, {}
for i, t in enumerate(T):
    upcoming = t['date'] > TODAY
    base = f'demo/'
    card = {
        'id': oid(0x1000 + i), 'type': t['type'], 'tmdbId': 900000 + i, 'tmdbType': 'movie' if t['type'] == 'movie' else 'tv',
        'slug': t['slug'], 'title': t['title'], 'originalTitle': t['title'], 'tagline': t['tagline'], 'overview': t['overview'],
        'genres': [{'id': oid(0x500 + G[g][0]), 'name': G[g][1], 'slug': g} for g in t['genres']],
        'countries': [t['country']], 'languages': [t['lang']], 'releaseDate': t['date'] + 'T00:00:00.000Z', 'year': int(t['date'][:4]),
        'runtime': t['runtime'] or None, 'rating': t['rating'], 'voteCount': t['votes'], 'popularity': t['pop'],
        'posterUrl': f'{base}posters/{t["slug"]}.jpg', 'backdropUrl': f'{base}backdrops/{t["slug"]}.jpg', 'trailerKey': '',
        'numberOfSeasons': t.get('seasons', 0) if t['type'] != 'movie' else 0,
        'numberOfEpisodes': t.get('seasons', 0) * t.get('eps', 0) if t['type'] != 'movie' else 0,
        'isFree': t['free'], 'hasVideo': not upcoming, 'isPublished': True,
        'viewCount': 0 if upcoming else int(t['pop'] * 137 + rnd.random() * 900),
        'createdAt': '2026-11-01T00:00:00.000Z', 'updatedAt': '2026-12-01T00:00:00.000Z',
        'awards': [t['award']] if t.get('award') else [], 'keywords': t.get('keywords', ''),
        'videoUrl': STREAMS[i % 3],
    }
    titles.append(card)
    names = rnd.sample([f'{f} {l}' for f in FIRST for l in LAST], 9)
    chars = rnd.sample(['Asha', 'Detective Rao', 'Maya', 'The Captain', 'Kunal', 'Dr. Ellis', 'Inspector Bhatt', 'Leela', 'Farhan', 'Grace', 'Vikram', 'Nisha', 'Mr. Sen', 'Iris', 'Old Man', 'Jai'], 7)
    cast = [{'person': person(names[k]), 'character': chars[k] if t['type'] != 'reality' else 'Self', 'order': k} for k in range(7)]
    lead = person(names[7]); writer = person(names[8])
    job = 'Director' if t['type'] == 'movie' else 'Creator'
    det = dict(card)
    det.update({'cast': cast, 'crew': [{'person': lead, 'job': job}, {'person': writer, 'job': 'Writer'}],
                'director': [dict(lead, job=job)], 'directors': [dict(lead, job='Director')] if t['type'] == 'movie' else [],
                'creators': [dict(lead, job='Creator')] if t['type'] != 'movie' else [], 'writers': [dict(writer, job='Writer')],
                'inList': False, 'seasons': []})
    if t['type'] != 'movie':
        y = int(t['date'][:4])
        for sn in range(1, t.get('seasons', 1) + 1):
            sid = oid(0x20000 + i * 100 + sn)
            season = {'id': sid, 'title': card['id'], 'seasonNumber': sn, 'name': f'Season {sn}',
                      'overview': t['overview'] if sn == 1 else f'Season {sn} of {t["title"]}.', 'posterUrl': card['posterUrl'],
                      'airDate': f'{y + sn - 1}{t["date"][4:]}T00:00:00.000Z', 'episodeCount': t['eps']}
            det['seasons'].append(season)
            eps = []
            for en in range(1, t['eps'] + 1):
                name = EP_WORDS[(i * 3 + sn * 5 + en) % len(EP_WORDS)]
                eps.append({'id': oid(0x300000 + i * 10000 + sn * 100 + en), 'title': card['id'], 'season': sid, 'seasonNumber': sn,
                            'episodeNumber': en, 'name': name, 'overview': f'Episode {en} of season {sn}. {t["tagline"]}',
                            'stillUrl': card['backdropUrl'], 'airDate': season['airDate'], 'runtime': t['runtime'] or 45,
                            'isFree': t['free'] or (sn == 1 and en == 1), 'hasVideo': not upcoming, 'videoUrl': STREAMS[(i + en) % 3]})
            episodes_out[f'{card["id"]}:{sn}'] = {'season': season, 'episodes': eps}
    details[t['slug']] = det

json.dump({'titles': titles, 'details': details, 'episodes': episodes_out,
           'genres': [{'id': oid(0x500 + v[0]), 'tmdbId': v[0], 'name': v[1], 'slug': k} for k, v in G.items()]},
          open(f'{OUT}/demo-data.json', 'w'), ensure_ascii=False)
print('titles', len(titles), 'people', len(people))
