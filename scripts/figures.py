"""Read a course's optional, data-only sequence of diagrams."""
from html import escape
import re
import records


def panel(root, topic):
    if not re.fullmatch('[a-z][a-z0-9-]{0,47}',topic):return ''
    folder=root/'figures'
    path=folder/(topic+'.json')
    if not path.is_file():return ''
    try:
        if not path.resolve().is_relative_to(root.resolve()) or path.stat().st_size>256000:
            raise ValueError
        data=records.load(path)
        def text(s):
            if not isinstance(s,str) or not s.strip():raise ValueError
            return escape(s)
        title=text(data['title'])
        tabs=[];groups=[]
        if not 1<=len(data['tracks'])<=8:raise ValueError
        for i,track in enumerate(data['tracks']):
            label=text(track['label'])
            tabs.append(f'<button type="button" data-track="{i}" aria-pressed="{str(i==0).lower()}">{label}</button>')
            frames=track['frames']
            if not 1<=len(frames)<=50:raise ValueError
            slides=[]
            for j,frame in enumerate(frames):
                caption=text(frame['caption']);nodes=frame['nodes']
                if not 1<=len(nodes)<=40:raise ValueError
                shapes=[];edges=[]
                for x,y,name,color in nodes:
                    if not (18<=x<=402 and 18<=y<=202 and color in ('idle','focus','done','wait')):raise ValueError
                    shapes.append(f'<g class="{color}" transform="translate({int(x)} {int(y)})"><circle r="17"/><text y="5">{text(name)}</text></g>')
                for a,b in frame.get('edges',[]):
                    x,y=nodes[a][:2];u,v=nodes[b][:2]
                    length=((u-x)**2+(v-y)**2)**.5
                    if length<=35:raise ValueError
                    dx,dy=(u-x)/length,(v-y)/length
                    arrow=' marker-end="url(#tip)"' if frame.get('directed') else ''
                    edges.append(f'<line x1="{x+18*dx:.1f}" y1="{y+18*dy:.1f}" x2="{u-19*dx:.1f}" y2="{v-19*dy:.1f}"{arrow}/>')
                svg='<svg viewBox="0 0 420 220" aria-hidden="true">'+''.join(edges+shapes)+'</svg>'
                state=text(frame['state'])
                slides.append(f'<div class="stage" {"hidden" if j else ""}>{svg}<strong>{state}</strong><div>{caption}</div></div>')
            groups.append(f'<div class="track" {"hidden" if i else ""}>{"".join(slides)}</div>')
        switch=''.join(tabs) if len(tabs)>1 else ''
        return f'''<figure class="lesson" hidden aria-label="{title}"><figcaption>分步图解　{title}</figcaption>
        <svg width="0" height="0" style="position:absolute"><defs><marker id="tip" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0L6 3L0 6Z" fill="#60728f"/></marker></defs></svg>
        <div class="switches">{switch}</div><div aria-live="polite">{''.join(groups)}</div>
        <div class="steps"><button type="button" data-go="start">重置</button><output></output><button type="button" data-go="back">上一步</button><button type="button" data-go="next">下一步</button></div></figure>'''
    except (OSError,ValueError,TypeError,AttributeError,IndexError,KeyError):
        return '<small>分步图解数据不完整，请检查 figures 目录。</small>'
