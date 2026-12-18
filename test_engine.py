"""Run: python -m unittest -v test_engine. Tests execute the actual C binary."""
import unittest,random,heapq
from c_engine import run
class EngineTests(unittest.TestCase):
    def test_rank_search_and_ties(self):
        items=[dict(severity=5,people=100,sources=4,verified=True,imageEvidence=True),dict(severity=0,people=0,sources=0),dict(severity=5,people=100,sources=4,verified=True,imageEvidence=True)]
        r=run(dict(op='rank',incidents=items,target=2))
        self.assertEqual([x['index'] for x in r['ranked']],[0,2,1]);self.assertEqual(r['ranked'][0]['score'],100)
        self.assertEqual((r['hashLookup'],r['binaryLookup']),(2,2));self.assertEqual(r['bstOrder'],[0,1,2])
        items[0]['id']='Z';items[1]['id']='A';items[2]['id']='M'
        found=run(dict(op='rank',incidents=items,target='M'))
        self.assertEqual(found['hashLookup'],2);self.assertEqual(found['binaryLookup'],2);self.assertEqual(found['bstOrder'],[1,2,0])
        self.assertEqual(run(dict(op='rank',incidents=[],target=-1))['ranked'],[])
    def test_route_and_resource_selection(self):
        graph=dict(nodes=4,edges=[dict(u=0,v=1,len=1,seg='a'),dict(u=1,v=2,len=1,seg='b'),dict(u=0,v=2,len=5,seg='c')],blocked=[])
        self.assertEqual(run(dict(op='route',start=0,end=2,**graph))['path'],[0,1,2])
        self.assertEqual(run(dict(op='route',start=0,end=2,**dict(graph,blocked=['b'])))['distKm'],5)
        self.assertIsNone(run(dict(op='route',start=0,end=3,**graph)))
        self.assertEqual(run(dict(op='route',start=0,end=0,**graph))['path'],[0])
        r=run(dict(op='select',end=2,resources=[dict(node=3),dict(node=0),dict(node=1)],**graph))
        self.assertEqual(r['index'],2)
        self.assertEqual(run(dict(op='select',end=2,resources=[dict(node=3)],**graph))['index'],-1)
    def test_random_graphs_against_reference(self):
        rng=random.Random(9)
        for _ in range(30):
            n=8;edges=[dict(u=i,v=j,len=rng.randint(1,20),seg=f'{i}-{j}') for i in range(n) for j in range(i+1,n) if rng.random()<.35]
            blocked=[e['seg'] for e in edges if rng.random()<.2];adj=[[] for _ in range(n)]
            for e in edges:
                if e['seg'] not in blocked:adj[e['u']].append((e['v'],e['len']));adj[e['v']].append((e['u'],e['len']))
            dist=[float('inf')]*n;dist[0]=0;q=[(0,0)]
            while q:
                d,u=heapq.heappop(q)
                if d!=dist[u]:continue
                for v,w in adj[u]:
                    if d+w<dist[v]:dist[v]=d+w;heapq.heappush(q,(d+w,v))
            r=run(dict(op='route',nodes=n,edges=edges,blocked=blocked,start=0,end=n-1))
            self.assertEqual(None if r is None else r['distKm'],None if dist[-1]==float('inf') else dist[-1])
    def test_stack_and_validation(self):
        self.assertEqual(run(dict(op='history',count=4)),[3,2,1,0])
        self.assertEqual(run(dict(op='stations',nodes=3,count=8)),[0,1,2,0,1,2,0,1])
        with self.assertRaises(ValueError):run(dict(op='route',nodes=2,edges=[],start=-1,end=1))
if __name__=='__main__':unittest.main()
