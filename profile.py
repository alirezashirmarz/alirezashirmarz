"""Render public GitHub commit activity for the profile."""
import json
import subprocess
from collections import Counter
from datetime import date, timedelta
from html import escape
from pathlib import Path
from urllib.parse import urlencode

USER = 'alirezashirmarz'
today = date.today()
start = today - timedelta(days=89)


def api(path):
    return json.loads(subprocess.check_output(['gh', 'api', path]))


def collect():
    counts = Counter()
    languages = Counter()
    seen = set()
    for owner in (USER, 'dcomp-leris'):
        query = f'author:{USER} user:{owner} is:public author-date:{start}..{today}'
        for page in range(1, 11):
            result = api('search/commits?' + urlencode(dict(q=query, page=page,
                         sort='author-date', order='desc', per_page=100)))
            if result['incomplete_results'] or result['total_count'] > 1000:
                raise RuntimeError('Incomplete commit search')
            for item in result['items']:
                repo = item['repository']
                name = repo['full_name']
                key = (name, item['sha'])
                if (repo['private'] or name.split('/')[0] != owner or
                        name in (USER+'/'+USER, USER+'/'+USER+'.github.io') or key in seen):
                    continue
                seen.add(key)
                counts[name] += 1
            if page * 100 >= result['total_count']:
                break
    for name in counts:
        repo = api('repos/' + name)
        if repo['private'] or repo['full_name'] != name:
            raise RuntimeError('Repository visibility or name changed')
        languages[repo['language'] or 'Unclassified'] += 1
    return counts, languages


def render(counts, languages):
    if not counts:
        raise RuntimeError('No public activity returned')
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 254" width="840" height="254">',
           '<rect width="840" height="254" rx="16" fill="#101e32"/>',
           '<g font-family="DejaVu Sans, sans-serif">']
    def label(x, y, value, size=15, color='#eef6ff', weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{escape(str(value))}</text>')

    label(26, 34, 'PUBLIC ACTIVITY   /   90 DAYS', 14, '#69e5ca', 700)
    label(565, 34, f'{start:%d %b %Y}  –  {today:%d %b %Y}', 15, '#c0d1e5')
    label(26, 71, f'{sum(counts.values())} commits  ·  {len(counts)} repositories', 21, weight=700)
    label(512, 71, 'Primary language by repo', 19, weight=700)
    for x, data, width, color in [(26, counts, 145, '#57dec3'), (512, languages, 83, '#ada3fc')]:
        for i, (key, value) in enumerate(data.most_common(5)):
            y = 104 + 31*i
            title = key.split('/')[-1]
            limit = 26 if x == 26 else 16
            label(x, y, title if len(title)<=limit else title[:limit-1]+'…')
            left = x + (255 if x == 26 else 163)
            for length, fill in [(width, '#283c55'), (max(3, width*value/max(data.values())), color)]:
                svg.append(f'<rect x="{left}" y="{y-10}" width="{length:.2f}" height="9" rx="4" fill="{fill}"/>')
            label(left+width+10, y, value, 15, color, 700)
    Path('activity.svg').write_text('\n'.join(svg + ['</g></svg>']))
    path = Path('README.md')
    intro = path.read_text().split('<!-- activity -->')[0]
    links = '　·　'.join(f'[{n.split("/")[-1]}](https://github.com/{n})' for n in list(counts)[:5])
    alt = ', '.join(f'{k}: {v}' for k,v in counts.most_common(5)+languages.most_common(5))
    path.write_text(intro + '<!-- activity -->\n' + f'![{alt}](activity.svg)\n\n'
                    + '**Recently active**　 ' + links + '\n\n'
                    + '<sub>Top five by my public commits and by repository count · Personal and LERIS projects · Profile and website excluded</sub>\n')


if __name__ == '__main__':
    render(*collect())
