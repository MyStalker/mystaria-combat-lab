"""Bounded JSON expression interpreter. No eval, imports, object access or I/O."""
import math
from hashlib import sha256
from .engine import canonical

LANGUAGE = 'expressions-1'
MAX_DEPTH, MAX_NODES, MAX_STEPS, MAX_VALUE = 32, 512, 4096, 1e12
ARITY = {'add':(2,32),'mul':(2,32),'sub':(2,2),'div':(2,2),'mod':(2,2),
    'pow':(2,2),'min':(1,32),'max':(1,32),'clamp':(3,3),'floor':(1,1),
    'ceil':(1,1),'trunc':(1,1),'round':(1,1),'abs':(1,1),'sqrt':(1,1),
    'log':(1,1),'exp':(1,1),'lt':(2,2),'le':(2,2),'eq':(2,2),
    'ne':(2,2),'ge':(2,2),'gt':(2,2),'and':(2,32),'or':(2,32),
    'not':(1,1),'if':(3,3),'random':(2,2)}


def fail(path, expected):
    raise ValueError(f'{path}: expected {expected}')


def finite(x, path='$'):
    if type(x) not in (int,float,bool) or not math.isfinite(x) or abs(x)>MAX_VALUE:
        fail(path, f'finite numeric/Boolean result with magnitude <= {MAX_VALUE:g}')
    return x


def validate(expr, allowed, path='$', random=False):
    refs, nodes = set(), [0]
    def walk(e, p, depth):
        nodes[0]+=1
        if depth>MAX_DEPTH or nodes[0]>MAX_NODES: fail(p,'bounded expression depth/nodes')
        if type(e) in (int,float,bool): finite(e,p); return
        if not isinstance(e,dict): fail(p,'number, Boolean, {ref}, or documented operation object')
        if set(e)=={'ref'}:
            if not isinstance(e['ref'],str) or e['ref'] not in allowed: fail(p+'.ref','declared permitted reference')
            refs.add(e['ref']); return
        op=e.get('op')
        if op in ARITY:
            if set(e)!={'op','args'}: fail(p,'only op and args')
            args=e['args'];lo,hi=ARITY[op]
            if not isinstance(args,list) or not lo<=len(args)<=hi: fail(p+'.args',f'{lo}..{hi} operands')
            if op in ('div','mod') and type(args[1]) in (int,float) and args[1]==0:fail(p,'nonzero divisor')
            if op=='random' and not random: fail(p,'random only in seeded combat event context')
            for i,a in enumerate(args): walk(a,f'{p}.args[{i}]',depth+1)
        elif op in ('marginal','curve','lookup'):
            expected={'op','value','bands'} if op=='marginal' else {'op','value','points'}
            if op=='lookup': expected.add('default')
            if set(e)!=expected: fail(p,'fields '+str(sorted(expected)))
            walk(e['value'],p+'.value',depth+1)
            table=e['bands' if op=='marginal' else 'points']
            if not isinstance(table,list) or not 1<=len(table)<=32: fail(p,'1..32 table rows')
            last=0 if op=='marginal' else -MAX_VALUE
            for i,row in enumerate(table):
                if not isinstance(row,list) or len(row)!=2: fail(p,f'table row {i}: [threshold, value]')
                x,y=row
                if op=='marginal' and x is None:
                    if i!=len(table)-1: fail(p,'unbounded marginal band last')
                else:
                    finite(x,p)
                    if type(x) is bool or x<=last: fail(p,'strictly increasing thresholds')
                    last=x
                walk(y,f'{p}.table[{i}][1]',depth+1)
            if op=='marginal' and table[-1][0] is not None: fail(p,'final marginal band threshold null')
            if op=='lookup': walk(e['default'],p+'.default',depth+1)
        else: fail(p+'.op','operation from '+', '.join(sorted([*ARITY,'marginal','curve','lookup'])))
    walk(expr,path,0)
    if not refs and not random:
        Evaluator({}).evaluate(expr,path)
    return refs


class Evaluator:
    def __init__(self, context, formulas=None, seed=None, steps=MAX_STEPS,budget=None):
        self.context=dict(context);self.formulas=formulas or {};self.seed=seed
        self.budget=budget
        self.remaining=steps;self.cache={};self.stack=[];self.trace=[];self.draw=0

    def evaluate(self,e,path='$'):
        self.remaining-=1
        if self.budget is not None:
            self.budget[0]-=1
            if self.budget[0]<0:fail(path,'within shared construction execution budget')
        if self.remaining<0: fail(path,'expression execution within step budget')
        if type(e) in (int,float,bool): return finite(e,path)
        if not isinstance(e,dict): fail(path,'validated expression')
        if 'ref' in e:
            ref=e['ref']
            if ref.startswith('formula.'):
                return self.named(ref[8:])
            if ref not in self.context: fail(path+'.ref','defined variable '+str(ref))
            return finite(self.context[ref],path)
        op=e['op']
        if op=='if': return self.evaluate(e['args'][1 if self.evaluate(e['args'][0],path) else 2],path)
        if op in ('and','or'):
            values=(bool(self.evaluate(x,path)) for x in e['args'])
            return all(values) if op=='and' else any(values)
        if op in ('marginal','curve','lookup'):
            x=self.evaluate(e['value'],path)
            rows=e.get('bands',e.get('points'))
            if op=='marginal':
                if x<0: fail(path,'nonnegative marginal input')
                result=0;start=0
                for end,rate in rows:
                    amount=max(0,(x if end is None else min(x,end))-start)
                    result+=amount*self.evaluate(rate,path)
                    if end is None or x<=end: break
                    start=end
            elif op=='lookup':
                found=next((y for key,y in rows if key==x),e['default'])
                result=self.evaluate(found,path)
            else:
                if x<=rows[0][0]: result=self.evaluate(rows[0][1],path)
                elif x>=rows[-1][0]: result=self.evaluate(rows[-1][1],path)
                else:
                    for (a,y),(b,z) in zip(rows,rows[1:]):
                        if a<=x<=b:
                            v,w=self.evaluate(y,path),self.evaluate(z,path)
                            result=v+(w-v)*(x-a)/(b-a);break
            return finite(result,path)
        a=[self.evaluate(x,path) for x in e['args']]
        try:
            if op=='add': r=sum(a)
            elif op=='mul': r=math.prod(a)
            elif op=='sub': r=a[0]-a[1]
            elif op=='div': r=a[0]/a[1]
            elif op=='mod': r=a[0]%a[1]
            elif op=='pow':
                if abs(a[1])>16: fail(path,'power exponent magnitude <=16')
                r=a[0]**a[1]
            elif op=='min': r=min(a)
            elif op=='max': r=max(a)
            elif op=='clamp':
                if a[1]>a[2]: fail(path,'clamp lower <= upper')
                r=max(a[1],min(a[0],a[2]))
            elif op=='floor': r=math.floor(a[0])
            elif op=='ceil': r=math.ceil(a[0])
            elif op=='trunc': r=math.trunc(a[0])
            elif op=='round': r=round(a[0])
            elif op=='abs': r=abs(a[0])
            elif op=='sqrt': r=math.sqrt(a[0])
            elif op=='log': r=math.log(a[0])
            elif op=='exp':
                if a[0]>27: fail(path,'exp argument <=27')
                r=math.exp(a[0])
            elif op=='lt': r=a[0]<a[1]
            elif op=='le': r=a[0]<=a[1]
            elif op=='eq': r=a[0]==a[1]
            elif op=='ne': r=a[0]!=a[1]
            elif op=='ge': r=a[0]>=a[1]
            elif op=='gt': r=a[0]>a[1]
            elif op=='not': r=not a[0]
            elif op=='random':
                if self.seed is None or a[0]>a[1]: fail(path,'seeded random and lower <= upper')
                digest=sha256(canonical([self.seed,self.draw]).encode()).digest();self.draw+=1
                r=a[0]+(a[1]-a[0])*int.from_bytes(digest[:8],'big')/2**64
            else: fail(path,'known operation')
            return finite(r,path)
        except (ArithmeticError,ValueError,TypeError) as error:
            fail(path,'valid numeric domain: '+str(error))

    def named(self,name):
        if name in self.cache: return self.cache[name]
        if name in self.stack: fail('$.formulas.'+name,'acyclic dependencies')
        if name not in self.formulas: fail('$.formulas.'+name,'defined named formula')
        self.stack.append(name)
        result=self.evaluate(self.formulas[name],'$.formulas.'+name)
        self.stack.pop();self.cache[name]=result
        self.trace.append(dict(formula=name,value=result,expression=self.formulas[name]))
        return result


def dependency_order(formulas, allowed):
    if not isinstance(formulas,dict) or not 1<=len(formulas)<=128: fail('$.formulas','1..128 formulas')
    permitted=set(allowed)|{'formula.'+n for n in formulas}
    edges={n:{r[8:] for r in validate(e,permitted,'$.formulas.'+n) if r.startswith('formula.')} for n,e in formulas.items()}
    ordered=[];active=set()
    def visit(n):
        if n in active: fail('$.formulas.'+n,'acyclic dependencies')
        if n in ordered:return
        active.add(n)
        for d in sorted(edges[n]):visit(d)
        active.remove(n);ordered.append(n)
    for n in sorted(formulas):visit(n)
    return ordered


def ref(name): return {'ref':name}
def op(name,*args): return {'op':name,'args':list(args)}
