"""本地知识检索和简化 DXF 工具；无 API 密钥也能运行。"""
from pathlib import Path
from collections import Counter
import json, math, re, uuid
import ezdxf

ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE = ROOT / 'data/knowledge'
DRAWINGS = ROOT / 'data/drawings'
OUTPUT = ROOT / 'output'
DRAWINGS.mkdir(parents=True, exist_ok=True)
OUTPUT.mkdir(parents=True, exist_ok=True)

def tokenize(text):
    text = text.lower()
    words = re.findall(r'[a-z0-9]+(?:\.[0-9]+)?', text)
    for s in re.findall(r'[\u4e00-\u9fff]+', text):
        words += list(s) + [s[i:i+2] for i in range(len(s)-1)]
    return words

def chunks():
    result = []
    for path in sorted(KNOWLEDGE.glob('*.md')):
        for para in path.read_text(encoding='utf-8').split('\n\n'):
            m = re.match(r'\[(DOC-\d+)\]\s*(.+)', para.strip(), re.S)
            if m: result.append({'id': m.group(1), 'source': path.name, 'text': m.group(2).strip()})
    return result

def search(query, k=3):
    docs = chunks(); qt = Counter(tokenize(query)); terms = [Counter(tokenize(d['text'])) for d in docs]
    lengths = [sum(t.values()) for t in terms]; avg = sum(lengths) / max(len(lengths), 1)
    results=[]
    for d, counts, length in zip(docs, terms, lengths):
        score=0.0
        for term, qf in qt.items():
            df=sum(term in x for x in terms); f=counts[term]
            if f: score += qf*math.log(1+(len(docs)-df+0.5)/(df+0.5))*f*2.2/(f+1.2*(0.25+0.75*length/max(avg,1)))
        if score > 0: results.append({**d, 'score': round(score, 3)})
    return sorted(results, key=lambda x:x['score'], reverse=True)[:max(1,min(k,5))]

def create_dxf(path, width, height, offset, diameter):
    validate(width, height, offset, diameter)
    doc=ezdxf.new('R2010'); doc.units=4
    for layer in ('OUTLINE','HOLES'):
        if layer not in doc.layers: doc.layers.new(layer)
    m=doc.modelspace()
    m.add_lwpolyline([(0,0),(width,0),(width,height),(0,height)], close=True, dxfattribs={'layer':'OUTLINE'})
    for x,y in [(offset,offset),(width-offset,offset),(width-offset,height-offset),(offset,height-offset)]:
        m.add_circle((x,y),diameter/2,dxfattribs={'layer':'HOLES'})
    doc.saveas(path)

def validate(width,height,offset,diameter):
    vals = (width,height,offset,diameter)
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in vals): raise ValueError('参数必须为有限数值')
    if not (0 < width <= 2000 and 0 < height <= 2000 and 0 < diameter <= 100 and offset > 0): raise ValueError('尺寸超出演示范围')
    if offset >= min(width,height)/2: raise ValueError('offset 必须小于宽、高的一半')
    if offset-diameter/2 < 5: raise ValueError('孔边距小于 5 mm，不符合演示规则')

def sample():
    path=DRAWINGS/'panel_sample.dxf'
    if not path.exists(): create_dxf(path,200,150,20,6)
    return path

def inspect_dxf(path):
    doc=ezdxf.readfile(path); m=doc.modelspace()
    outlines=[e for e in m.query('LWPOLYLINE') if e.dxf.layer=='OUTLINE']
    holes=[e for e in m.query('CIRCLE') if e.dxf.layer=='HOLES']
    if len(outlines)!=1 or not outlines[0].closed: raise ValueError('需要一个闭合的 OUTLINE 多段线')
    points=[(float(p[0]),float(p[1])) for p in outlines[0].get_points()]
    xs=[p[0] for p in points]; ys=[p[1] for p in points]
    if len(points)!=4 or set(points)!={(min(xs),min(ys)),(max(xs),min(ys)),(max(xs),max(ys)),(min(xs),max(ys))} or min(xs)!=0 or min(ys)!=0: raise ValueError('仅支持左下角为原点的矩形轮廓')
    if doc.units != 4: raise ValueError('仅支持单位为毫米的 DXF')
    return {'file':Path(path).name,'units':'mm','width':max(xs),'height':max(ys),'holes':[{'x':round(float(c.dxf.center.x),3),'y':round(float(c.dxf.center.y),3),'diameter':round(float(c.dxf.radius)*2,3)} for c in holes]}

def proposal(offset,diameter):
    info=inspect_dxf(sample()); validate(info['width'],info['height'],offset,diameter)
    return {'width':info['width'],'height':info['height'],'offset':offset,'diameter':diameter,'edge_clearance':round(offset-diameter/2,3),'source':info['file'],'rule':'DOC-03','note':'演示规则，需工程师审核'}

def export(p):
    path=OUTPUT/('panel_'+uuid.uuid4().hex[:12]+'.dxf')
    create_dxf(path,p['width'],p['height'],p['offset'],p['diameter'])
    return path
