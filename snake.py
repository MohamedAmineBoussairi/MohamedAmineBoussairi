"""Generate a self-contained SVG from the public GitHub calendar."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

LEVELS = ['NONE', 'FIRST_QUARTILE', 'SECOND_QUARTILE', 'THIRD_QUARTILE', 'FOURTH_QUARTILE']


def calendar():
    query = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{weeks{contributionDays{weekday contributionLevel}}}
    }}}"""
    data = dict(query=query, variables=dict(login=os.environ['GITHUB_REPOSITORY_OWNER']))
    req = Request('https://api.github.com/graphql', json.dumps(data).encode(),
                  {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
                   'Content-Type': 'application/json'})
    with urlopen(req, timeout=30) as response:
        weeks = json.load(response)['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    if not weeks:
        raise ValueError('Empty calendar')
    return len(weeks), {(x, d['weekday']): LEVELS.index(d['contributionLevel'])
                        for x, w in enumerate(weeks) for d in w['contributionDays']}


def render(width, cells):
    # Sweep each active column from the closest occupied end.
    route = [(-1, 3)]
    for x in range(width):
        y = route[-1][1]
        route.append((x, y))
        rows = [r for r in range(7) if cells.get((x, r))]
        if rows:
            ends = sorted([min(rows), max(rows)], key=lambda r: abs(y-r))
            for target in ends:
                while target != y:
                    y += 1 if target > y else -1
                    route.append((x, y))
    route.extend((width+i, route[-1][1]) for i in range(10))
    steps = len(route)+14
    duration = round(steps*0.115, 2)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {18*width} 126">',
           '<title>GitHub contribution snake</title>',
           '<style>.base{fill:#e7edf2}@media(prefers-color-scheme:dark){.base{fill:#202b36}}</style>']
    for (x,y), level in cells.items():
        box = f'x="{18*x+2}" y="{18*y+2}" width="14" height="14" rx="3"'
        svg.append(f'<rect class="base" {box}/>')
        if level:
            color = ['','#9be9a8','#40c463','#30a14e','#216e39'][level]
            t = route.index((x,y))/steps
            svg.append(f'<rect {box} fill="{color}"><animate attributeName="opacity" values="1;0;1;1" calcMode="discrete" keyTimes="0;{t:.6f};0.97;1" dur="{duration}s" repeatCount="indefinite"/></rect>')
    for i, color in reversed(list(enumerate(['#249bff','#39adff','#53bcff','#74caff','#88d6ff','#a4e1ff']))):
        points = [route[0]]*i + route + [route[-1]]*(steps-len(route)-i)
        values = ';'.join(f'{x*18+9} {y*18+9}' for x,y in points)
        svg.append(f'<g transform="translate(-18 0)"><animateTransform attributeName="transform" type="translate" values="{values}" calcMode="discrete" dur="{duration}s" repeatCount="indefinite"/><rect x="-7" y="-7" width="14" height="14" rx="5" fill="{color}"/>')
        if not i:
            svg.append('<circle cx="2" cy="-3" r="1.5"/><circle cx="2" cy="3" r="1.5"/>')
        svg.append('</g>')
    return '\n'.join(svg+['</svg>'])


if __name__ == '__main__':
    Path('snake.svg').write_text(render(*calendar()), encoding='utf-8')
