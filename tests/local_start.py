"""Publish a local, offline MO2 handoff only for a kit matched to a running game."""
from pathlib import Path
from html import escape
from urllib.parse import quote

from local_playtest_kit import KIT, LIVE, OUT, RECEIPT, inputs, need, read, sha, verify

PAGE = OUT / 'Local.html'


def render(receipt, match):
    need(match.get('source') == 'Local ZIP' and match['archive'] == receipt['sha256'] and match['game'] == receipt['game'] and
         match['plugins'] == receipt['order'] and match['native'] == receipt['native'] and
         match['files'] == receipt['members'] and match['pid'] > 0 and
         0 < match['frames'][0] < match['frames'][1], 'Different game or kit')
    def rows(names):
        return ''.join('<li>'+escape(s)+'</li>' for s in names)
    template = (Path(__file__).with_name('local_start.html')
                .read_text(encoding='utf-8'))
    data = {'kit':quote(KIT.name),'size':f"{receipt['length'] / 2**20:.1f}",
            'identity':receipt['sha256'],'host':receipt['game']['hostSha'],
            'masters':rows(receipt['prerequisites']),'order':rows(receipt['order']),
            'total':f"{match['files']:,}",'pid':str(match['pid']),
            'first':str(match['frames'][0]),'last':str(match['frames'][1])}
    for name, value in data.items():
        token = '@'+name+'@'
        need(token in template, 'Missing value', name)
        template = template.replace(token, value)
    from video_links import update
    return update(PAGE,template)


def main():
    files, receipt = inputs()
    verify(KIT, files)
    receipt.update(sha256=sha(KIT), length=KIT.stat().st_size)
    need(receipt == read(RECEIPT), 'Kit changed')
    html = render(receipt, read(LIVE))
    temp = PAGE.with_suffix('.pending.html')
    need(not temp.exists() and temp.resolve() == temp and PAGE.resolve() == PAGE, 'Busy page')
    try:
        temp.write_text(html, encoding='utf-8')
        temp.replace(PAGE)
    finally:
        temp.unlink(missing_ok=True)
    print('Verified', KIT.name, 'and wrote', PAGE.name)


if __name__ == '__main__':
    main()
