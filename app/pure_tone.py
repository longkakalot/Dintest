from pathlib import Path
import base64,uuid
import streamlit as st
import streamlit.components.v1 as components
from child_mode import uses_child_interface
from pure_tone_core import Threshold,SEQUENCE,FREQUENCIES,stimulus,audiogram
ROOT=Path(__file__).resolve().parent
player=components.declare_component('tone_mobile_v10',path=str(ROOT/'player_tone_mobile_v10'))
def baseline_audio():
 return {str(f):f'audio/{f}.wav' for f in FREQUENCIES}
def validate_snapshot(snapshot):
 expected=[]
 for ear in ('R','L'):
  results = {}
  schedule = list(range(len(SEQUENCE)))
  cursor = 0
  engine = Threshold(60)
  for h in [h for h in snapshot['history'] if h['ear']==ear]:
   if cursor >= len(schedule):
    raise ValueError('Chuỗi đáp ứng vượt số lượt đo')
   index = schedule[cursor]
   freq = SEQUENCE[index]
   if h['index']!=index or h['frequency']!=freq or h['level']!=engine.level or h['phase']!=engine.phase or not isinstance(h['heard'],bool):
    raise ValueError('Chuỗi đáp ứng không hợp lệ')
   result = engine.answer(h['heard'])
   if result is None:
    continue
   results[freq] = {'ear':ear,'freq':freq,'retest':False,**result}
   cursor += 1
   if cursor == len(SEQUENCE):
    schedule.extend(i for i,f in enumerate(SEQUENCE)
                    if results[f]['threshold'] is None and not results[f]['nr'])
   engine = Threshold(60)
  expected.extend(results.values())
 def order(r):return (r['ear'],r['freq'],r['retest'])
 if sorted(expected,key=order)!=sorted(snapshot['rows'],key=order):raise ValueError('Kết quả chưa khớp chuỗi đáp ứng')
 return expected

def render_pure_tone():
 ss=st.session_state
 for k,v in {'pt_running':False,'pt_v8_session':uuid.uuid4().hex,'pt_v8_seq':0,'pt_v8_snapshot':None}.items():
  if k not in ss:ss[k]=v
 from screening_results import all_frequencies_measured, tone_results
 if ss.get('pt_result_ready', False):
  if ss.get('pt_show_result'):
   tone_results(ss.get('pt_rows', []))
  return
 child_mode = uses_child_interface(ss.get('age'))
 chart = audiogram([])
 try:
  with st.container(key='tone-player'):
   value = player(child_mode=child_mode, confirmed=True,session=ss.pt_v8_session,seq=ss.pt_v8_seq,snapshot=ss.pt_v8_snapshot,chart=chart,audio=baseline_audio(),key='pt_mobile_v10',default=None)
 except Exception as exc:st.error(f'Không tạo được âm thanh: {exc}');return
 if value and value.get('session')==ss.pt_v8_session and isinstance(value.get('seq'),int) and value['seq']>ss.pt_v8_seq:
  try:
   snapshot=value['snapshot'];rows=validate_snapshot(snapshot)
   if value.get('action')=='back':ss.pt_back_requested=True
   ss.pt_v8_snapshot=snapshot;ss.pt_v8_seq=value['seq'];ss.pt_running=snapshot['running'];ss.pt_rows=rows;ss.pt_history=snapshot['history']
   if (value.get('action') == 'result' or (child_mode and not value.get('action'))) and not ss.pt_running and all_frequencies_measured(rows):
    ss.pt_show_result = not child_mode
    ss.pt_result_ready = True
    st.rerun()
  except (ValueError,KeyError,TypeError) as exc:st.error(f'Không xác nhận được đáp ứng: {exc}')
