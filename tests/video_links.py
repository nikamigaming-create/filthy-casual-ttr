"""Gate local playtest links by reviewed file content. No movie is changed."""
from pathlib import Path
from html import escape, unescape
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import argparse
import hashlib
import json
import re

OUT=Path(__file__).resolve().parents[1]/'outputs'
HERE=OUT/'FC-QA-Terminal'
CORE=OUT/'FC-Core-1.3.1'
REPORT=HERE/'Video-review.json'
DECISIONS=HERE/'Video-decisions.json'
PAGES={HERE/filename for filename in ('Start.html','Field-report.html','Local.html','Reach.html',
                                      'Wall-cues.html','PoolVR.html','Garage.html','Prizes.html')}
PAGES.add(CORE/'Start.html')
MEDIA=('.mp4','.mov','.webm','.gif','.mkv','.avi','.m4v','.wmv')
HREF=re.compile(r'<a\b(?P<before>[^<>]*?)\bhref="(?P<url>[^"]*)"(?P<after>[^<>]*)>',re.I)
VIDEO=re.compile(r'<video\b(?P<before>[^<>]*?)\bsrc="(?P<url>[^"]*)"(?P<after>[^<>]*)>.*?</video>',re.I|re.S)
STYLE="""<style id="fc-video-style">
.fc-still{background:#132722;border:1px solid #527368;border-left:4px solid #dab26d;
padding:clamp(18px,4vw,42px);margin:10px 0;align-self:center;text-align:left;
max-width:100%;overflow-wrap:anywhere;color:#e4eaca;font:16px/1.5 system-ui,sans-serif}
.fc-still strong{display:block;color:#ffd68f;margin:0 0 .6em;font-size:1.12em}
.fc-still a,.fc-review a{color:#bde99b;text-decoration:underline;text-underline-offset:.18em}
.fc-review{display:flex;flex-wrap:wrap;gap:.2em .8em;font-size:.96rem;
align-items:baseline;margin:1em 0;line-height:1.5;overflow-wrap:anywhere}
a[data-fc-url]{opacity:.89;text-decoration-style:dotted}
.fc-wait{color:#ffc787;font-size:.92em}
</style>"""


def row_id(key):
    return 'clip-'+hashlib.sha256(key.encode('utf-8')).hexdigest()[:20]


def read(file):
    if file.resolve()!=file:raise ValueError('Redirected review file')
    return json.loads(file.read_bytes()) if file.is_file() else {}


def path_for(page,url):
    parsed=urlsplit(unescape(url))
    raw=unquote(parsed.path)
    if parsed.scheme or parsed.netloc or not raw.lower().endswith(MEDIA):return None
    p=page.parent/raw
    if p.resolve()!=p or not any(p.is_relative_to(base) for base in (CORE,HERE)):
        raise ValueError('Expected a clip inside the current local report')
    return p


class Review:
    def __init__(self):
        self.report={r['file']:r for r in read(REPORT).get('videos',[])}
        self.decisions=read(DECISIONS)
        self.results={}

    def status(self,path):
        if path in self.results:return self.results[path]
        key=path.relative_to(OUT).as_posix()
        row=self.report.get(key,{})
        decision=self.decisions.get(key,{})
        state='Pending'
        target=''
        note='This recording is waiting for picture review.'
        if row and row.get('active'):
            target='#'+row_id(key)
            state=row['state']
            note=row.get('note') or note
            if state=='Reviewed':
                if (decision.get('state')!='Reviewed' or row.get('frames',0)<3
                        or any(not row.get(key) or row[key].get('sha256')!=row.get('sha256')
                               or set(row[key].get('eyes',{}))!=set(row.get('eyes',{}))
                               or any(row[key].get(k)!=row.get(k) for k in ('width','height','frames','fps'))
                               for key in ('fine','bands'))
                        or ('dark band' in row.get('flags',[]) and
                            row['bands'].get('version')!=decision.get('bandReview'))
                        or (any(flag in row.get('flags',[]) for flag in ('thin border','narrow detail'))
                            and row['fine'].get('version')!=decision.get('fineReview'))
                        or not row.get('eyes') or row.get('sha256')!=decision.get('sha256')
                        or decision.get('note')!=row.get('note')):
                    state='Pending'
                    note='This recording needs a matching review.'
                elif path.is_file() and path.resolve()==path:
                    with path.open('rb') as f:
                        current=hashlib.file_digest(f,'sha256').hexdigest()
                    if current!=row['sha256']:
                        state='Changed'
                        note='The file has changed since review.'
        if not path.is_file() or path.resolve()!=path:
            state='Missing'
            note='The reviewed recording is unavailable.'
        self.results[path]=(state,target,note)
        return self.results[path]


def review_page(page):
    return ('../FC-QA-Terminal/' if page.parent==CORE else '')+'Video-review.html'


def update(page,html,review=None):
    """Reversible for generated pages. Never write a new playable URL on a hold."""
    if page not in PAGES or page.resolve()!=page:raise ValueError('Unexpected report location')
    r=review or Review()
    report=review_page(page)
    def player(m):
        path=path_for(page,m['url'])
        if path is None:raise ValueError('Unexpected embedded video')
        state,fragment,note=r.status(path)
        if state=='Reviewed':return m[0]
        # Keep the existing id if the chapter script uses it. No source is
        # assigned to the hidden element, including a nested <source>.
        attrs=f'{m["before"]}data-fc-video="{m["url"]}"{m["after"]}'
        title='Recording on hold' if state=='Hold' else 'Picture review pending'
        return (f'<video{attrs} hidden style="display:none"></video>'
                f'<div class="fc-still"><strong>{title}</strong>{escape(note)} '
                f'<a href="{report+fragment}">View picture review</a></div><!--fc-player-->')
    def anchor(m):
        path=path_for(page,m['url'])
        if path is None:return m[0]
        state,fragment,note=r.status(path)
        if state=='Reviewed':return m[0]
        label='Hold' if state=='Hold' else 'Review'
        return (f'<a{m["before"]}href="{report+fragment}"{m["after"]} data-fc-url="{m["url"]}">'
                f'<span class="fc-wait">{label} · </span>')
    # Refresh decisions on existing documents as well as on the initial render.
    html=re.sub(r'<a([^<>]*?)\bhref="[^"]*"([^<>]*) data-fc-url="([^"]*)"><span class="fc-wait">[^<]*</span>',
                r'<a\1href="\3"\2>',html)
    html=re.sub(r'<video([^<>]*)data-fc-video="([^"]*)"([^<>]*) hidden style="display:none"></video>'
                r'<div class="fc-still">.*?<!--fc-player-->',r'<video\1src="\2"\3></video>',html,flags=re.S)
    html=HREF.sub(anchor,VIDEO.sub(player,html))
    if '<div class="fc-still">' in html:
        html=html.replace('Watch the field test','Field test recording')
    if 'id="fc-video-style"' not in html and ('data-fc-' in html or '.mp4' in html):
        html=html.replace('</head>',STYLE+'</head>',1)
    if 'class="fc-review"' not in html and ('data-fc-' in html or '.mp4' in html):
        nav=(f'<div class="fc-review"><a href="{report}">Video review</a>'
              '<span>Links marked Hold or Review open the findings.</span></div>')
        html=re.sub(r'</h1>',lambda m:m[0]+nav,html,count=1)
    validate(page,html,r)
    return html


class Check(HTMLParser):
    def __init__(self,page,review):
        super().__init__()
        self.page=page
        self.review=review
        self.watch=0
        self.gated=0

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ('a','video','source','iframe','embed','object'):
            if 'autoplay' in a:raise ValueError('Playback must be deliberate')
            if 'data-fc-url' in a or 'data-fc-video' in a:self.gated+=1
            for k in ('href','src','data'):
                url=a.get(k) or ''
                if not unquote(urlsplit(url).path).lower().endswith(MEDIA):continue
                path=path_for(self.page,url)
                if path is None or self.review.status(path)[0]!='Reviewed':
                    raise ValueError(('Unreviewed movie linked',self.page.name,url))
                self.watch+=1


def validate(page,body,review):
    parser=Check(page,review)
    parser.feed(body)
    parser.close()
    return parser.watch,parser.gated


def enforce(publish):
    review=Review()
    for page in sorted(PAGES):
        if not page.is_file():continue
        body=page.read_text('utf-8')
        if publish:
            new=update(page,body,review)
            if new!=body:
                tmp=page.with_suffix('.gated')
                if tmp.exists() or tmp.resolve()!=tmp:raise ValueError('Review staging busy')
                try:
                    tmp.write_text(new,encoding='utf-8',newline='\n')
                    tmp.replace(page)
                finally:tmp.unlink(missing_ok=True)
                body=page.read_text('utf-8')
        safe,pending=validate(page,body,review)
        print(page.relative_to(OUT),'playable',safe,'held or pending',pending)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--publish',action='store_true')
    enforce(cli.parse_args().publish)
