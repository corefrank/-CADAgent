import json
from app.core import search
CASES=[('底板尺寸宽和高是多少','DOC-01'),('四个安装孔建议偏移和孔径','DOC-02'),('孔边距离边缘至少多少','DOC-03'),('修改图纸前后需要哪些步骤','DOC-04'),('DXF 圆孔使用什么图层','DOC-05'),('实际电气设计是否能直接使用此案例','DOC-01'),('孔心边距 offset 和圆孔半径怎么计算','DOC-03'),('确认提案后会覆盖原始图纸吗','DOC-04')]
if __name__=='__main__':
 rows=[]
 for query,expected in CASES:
  ids=[x['id'] for x in search(query,3)]; rows.append({'query':query,'expected':expected,'top3':ids,'hit':expected in ids})
 print(json.dumps({'metric':'Hit@3','hits':sum(r['hit'] for r in rows),'total':len(rows),'cases':rows,'note':'人工构造同域小样本，仅评估检索命中。'},ensure_ascii=False,indent=2))
