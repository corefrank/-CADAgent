import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from app import core, agent
class Tests(unittest.TestCase):
 def test_retrieve(self): self.assertIn('DOC-03',[x['id'] for x in core.search('孔边距至少 5 mm',3)])
 def test_dxf(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a.dxf'; core.create_dxf(p,200,150,25,8); x=core.inspect_dxf(p)
   self.assertEqual((x['width'],x['height'],len(x['holes'])),(200,150,4)); self.assertEqual(x['holes'][0],{'x':25,'y':25,'diameter':8})
 def test_bad_geometry(self):
  for a in [(200,150,6,8),(200,150,75,6),(200,150,float('nan'),6)]:
   with self.assertRaises(ValueError): core.validate(*a)
 def test_agent_loop(self):
  seen=[]
  def fake(payload):
   seen.append(payload)
   if len(seen)==1: return {'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'x','type':'function','function':{'name':'propose_holes','arguments':'{"offset":25,"diameter":8}'}}]}}]}
   return {'choices':[{'message':{'role':'assistant','content':'等待确认'}}]}
  pending={}
  with patch.dict(os.environ,{'OPENROUTER_API_KEY':'test'}): r=agent.run('修改孔位',pending,caller=fake)
  self.assertEqual(len(pending),1); self.assertEqual(seen[1]['messages'][-1]['role'],'tool'); self.assertEqual(r['trace'][0]['result']['edge_clearance'],21)
 def test_block_unknown(self):
  calls=[]
  def fake(payload):
   calls.append(1)
   if len(calls)==1: return {'choices':[{'message':{'role':'assistant','tool_calls':[{'id':'x','type':'function','function':{'name':'shell','arguments':'{}'}}]}}]}
   return {'choices':[{'message':{'role':'assistant','content':'已阻止'}}]}
  with patch.dict(os.environ,{'OPENROUTER_API_KEY':'test'}): r=agent.run('test',{},caller=fake)
  self.assertIn('白名单',r['trace'][0]['result']['error'])
if __name__=='__main__': unittest.main()
