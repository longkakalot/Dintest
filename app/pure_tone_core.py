"""Air conduction only. Relative output until device/headphones are calibrated."""
import io, math, wave, struct
FREQUENCIES=[250,500,1000,2000,4000,8000]
SEQUENCE=[1000,2000,4000,8000,500,250]
class Threshold:
 """Initial seek + descending bracket + repeated 5-dB ascending runs.
 Only genuinely ascending presentations count toward threshold.
 A minimum of three ascending presentations and two positive responses
 at the same level are required; the response rate must be >= 50%.
 """
 def __init__(self,maximum=60):
  self.maximum=maximum;self.level=40;self.phase='seek'
  self.counts={};self.n=0;self.ever=False;self.finished=None
  self.history=[]
 def answer(self,heard):
  if self.finished is not None:raise ValueError('Ngưỡng đã xác định; cần chuyển tần số')
  if not isinstance(heard,bool):raise ValueError('Đáp ứng phải là Nghe hoặc Không nghe')
  level=self.level;phase=self.phase;self.n+=1;self.ever|=heard
  self.history.append({'level':level,'phase':phase,'heard':heard})
  if phase=='up':
   positive,total=self.counts.get(level,[0,0])
   positive+=int(heard);total+=1;self.counts[level]=[positive,total]
   if heard and total>=3 and positive>=2 and positive/total>=.5:
    self.finished={'threshold':level,'nr':False,'floor':level==-10}
    return self.finished
  if self.n>=70:
   self.finished={'threshold':None,'nr':False,'inconclusive':True};return self.finished
  if phase=='seek':
   if heard:
    self.phase='down';self.level=max(-10,level-10)
   elif level==self.maximum:
    self.finished={'threshold':level,'nr':True};return self.finished
   else:self.level=min(self.maximum,level+10)
  elif heard:
   # Each positive response starts a fresh descending bracket.
   self.phase='down';self.level=max(-10,level-10)
   if level-10< -10:self.phase='up'  # floor-bound result is flagged explicitly
  else:
   # First miss in the descending bracket starts the ascending search.
   self.phase='up'
   if level==self.maximum:
    self.finished={'threshold':None,'nr':False,'inconclusive':True};return self.finished
   self.level=min(self.maximum,level+5)
  return None

def stimulus(path,ear,level,maximum):
 if ear not in ('R','L') or not -10<=level<=maximum<=60:raise ValueError('Mức phát không hợp lệ')
 with wave.open(str(path),'rb') as w:
  if w.getnchannels()!=1 or w.getsampwidth()!=2:raise ValueError('Cần WAV mono 16 bit')
  rate=w.getframerate();raw=w.readframes(w.getnframes());samples=struct.unpack('<'+'h'*(len(raw)//2),raw)
 peak=max(abs(v) for v in samples)
 if not peak:raise ValueError('File âm thanh rỗng')
 # Relative reference: 40 -> -26 dBFS peak; 60 -> -6 dBFS peak.
 # Uncalibrated: this digital mapping does not establish dB HL.
 amplitude=32767*10**((-26+level-40)/20);out=bytearray();ramp=rate*.025
 for i,s in enumerate(samples):
  edge=max(0,min(1,i/ramp,(len(samples)-1-i)/ramp));v=round(s/peak*amplitude*edge)
  out.extend(struct.pack('<hh',0 if ear=='R' else v,v if ear=='R' else 0))
 b=io.BytesIO()
 with wave.open(b,'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(rate);w.writeframes(out)
 return b.getvalue()

def audiogram(rows):
 W,H=660,653;left,right,top,bottom=58,624,50,579
 x=lambda f:left+FREQUENCIES.index(f)*(right-left)/5
 y=lambda db:top+(db+10)*(bottom-top)/130
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Thính lực đồ đường khí mức tương đối" style="width:100%;height:auto;background:white;border-radius:16px"><text x="58" y="30" font-size="22" font-weight="700" fill="#12304a">dB (mức tương đối)</text>']
 # Keep the full axis; shade output levels outside the application range.
 parts.append(f'<rect x="{left}" y="{y(60)}" width="{right-left}" height="{bottom-y(60)}" fill="#eef0f3"/>')
 for db in range(-10,121,10):parts.append(f'<path d="M {left} {y(db)} H {right}" stroke="#dbe7f2"/><text x="40" y="{y(db)+5}" text-anchor="end" font-size="22" font-weight="700" fill="#12304a">{db}</text>')
 for f in FREQUENCIES:parts.append(f'<path d="M {x(f)} {top} V {bottom}" stroke="#dbe7f2"/><text x="{x(f)}" y="620" text-anchor="middle" font-size="23" font-weight="700" fill="#12304a">{f}</text>')
 parts.append(f'<rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" stroke="#7896ae" fill="none"/>')
 parts.append(f'<path d="M {left} {y(60)} H {right}" stroke="#7b5260" stroke-width="2" stroke-dasharray="9 6"/>')
 parts.append(f'<text x="{(left+right)/2}" y="{y(95)}" text-anchor="middle" font-size="21" font-weight="600" fill="#65717f">Ngoài phạm vi đo của ứng dụng</text>')
 for ear,color in [('R','#d52f3d'),('L','#2164c7')]:
  rr=sorted([r for r in rows if r['ear']==ear and not r['retest'] and r.get('threshold') is not None],key=lambda r:r['freq'])
  for i,r in enumerate(rr):
   xx,yy=x(r['freq']),y(r['threshold'])
   if i and not r['nr'] and not rr[i-1]['nr']:parts.append(f'<path d="M {x(rr[i-1]["freq"])} {y(rr[i-1]["threshold"])} L {xx} {yy}" stroke="{color}" stroke-width="2" fill="none"/>')
   # Air conduction: right O red, left X blue.
   if ear=='L':parts.append(f'<path d="M {xx-7} {yy-7} L {xx+7} {yy+7} M {xx-7} {yy+7} L {xx+7} {yy-7}" stroke="{color}" stroke-width="3"/>')
   else:parts.append(f'<circle cx="{xx}" cy="{yy}" r="7" stroke="{color}" stroke-width="3" fill="none"/>')
   if r['nr']:
    overlap = any(other['ear'] != ear and other.get('nr') and not other.get('retest')
                  and other['freq'] == r['freq'] and other['threshold'] == r['threshold'] for other in rows)
    ax = xx + ((-5 if ear == 'R' else 5) if overlap else 0)
    parts.append(f'<path d="M {ax} {yy+6} v 21 m -5 -6 l 5 6 l 5 -6" stroke="{color}" stroke-width="3" fill="none"/>')
 parts.append('</svg>');return ''.join(parts)
