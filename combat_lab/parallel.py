"""Ordered multi-process trial execution with results identical to the sequential order.

Each trial depends only on its immutable prepared case, seed and index. Children
rebuild the same prepared plan, run contiguous index chunks, and the coordinator
adds results strictly in index order, so aggregates, checkpoints and simulation
digests match single-process execution. Cancellation and heartbeats stay in the
coordinator through the existing `pulse` callback.
"""
from collections import deque
from concurrent.futures import ProcessPoolExecutor,wait
from hashlib import sha256
import importlib
import json
import math
import multiprocessing

_POOL=None
_PROCESSES=1
_CACHE={}


def configure(processes):
    """Enable a shared pool for the worker; 1 keeps the exact sequential path."""
    global _POOL,_PROCESSES
    shutdown()
    _PROCESSES=max(1,int(processes))
    if _PROCESSES>1:_POOL=ProcessPoolExecutor(max_workers=_PROCESSES,mp_context=multiprocessing.get_context('spawn'))


def shutdown():
    global _POOL,_PROCESSES
    if _POOL is not None:_POOL.shutdown(wait=True,cancel_futures=True)
    _POOL=None;_PROCESSES=1


def processes():return _PROCESSES


def _key(module,plan):
    return module,sha256(json.dumps(plan,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def _cached(key,build):
    if key not in _CACHE:
        _CACHE.clear();_CACHE[key]=build()
    return _CACHE[key]


def _prepared(module,plan,case,indices):
    """Child entry point for prepare/trial engines: rebuild the prepared plan once."""
    mod=importlib.import_module(module);row=_cached(_key(module,plan),lambda:mod.prepare(plan)[0])[case]
    return [mod.trial(row['template'],row['data'],plan['seed'],i,plan['max_rounds'],i<plan['trace_trials'],lambda:True) for i in indices]


def _research(plan,task,indices):
    """Child entry point for research-1 matchups: rebuild the expanded plan once."""
    from .research_jobs import expand_plan,encounter
    variants,tasks,receipts,_=_cached(_key('research',plan),lambda:expand_plan(plan))
    t=tasks[task];rules={v['label']:v['ruleset'] for v in variants};fighters=[receipts[(t['variant'],t['level'],n)] for n in t['names']]
    return [encounter(fighters,rules[t['variant']],t['seed'],i,plan['max_rounds'],i<plan.get('trace_trials',0),lambda:True) for i in indices]


class Scheduler:
    """Ordered results for several segments (cases/matchups) of one immutable plan.

    Chunks are submitted ahead in segment order, at most two per process, so the
    pool stays busy across segment boundaries. Consumers read one segment at a
    time and receive (index, result) strictly in index order. Chunk sizes divide
    or are multiples of the 16-trial checkpoint batch, so resumed segments align.
    """
    def __init__(self,runner,args,keys,stop,chunk):
        self.runner=runner;self.args=args;self.stop=stop;self.order={k:n for n,k in enumerate(keys)}
        self.queue=deque((k,list(range(i,min(i+chunk,stop)))) for k in keys for i in range(0,stop,chunk))
        self.futures={}

    def _drop(self,key,inclusive):
        """Discard speculative work for earlier (or also this) segment, e.g. resumed or finished."""
        limit=self.order[key]+(1 if inclusive else 0)
        for k in [k for k in self.futures if self.order[k[0]]<limit]:self.futures.pop(k)[1].cancel()
        while self.queue and self.order[self.queue[0][0]]<limit:self.queue.popleft()

    def _fill(self):
        while self.queue and len(self.futures)<_PROCESSES*2:
            key,indices=self.queue.popleft()
            self.futures[(key,indices[0])]=(indices,_POOL.submit(self.runner,*self.args,key,indices))

    def run(self,key,start,local,pulse):
        if _POOL is None:
            for index in range(start,self.stop):yield index,local(index)
            return
        self._drop(key,False)
        try:
            while True:
                self._fill()
                mine=sorted(k for k in self.futures if k[0]==key)
                if not mine:
                    if any(k==key for k,_ in self.queue):continue
                    self._drop(key,True);return
                indices,future=self.futures[mine[0]]
                while not future.done():
                    wait([future],timeout=.1)
                    if not pulse():
                        self.close();yield max(start,indices[0]),None;return
                del self.futures[mine[0]]
                for index,result in zip(indices,future.result()):
                    if index>=start:yield index,result
        except BaseException:
            self.close();raise

    def close(self):
        for _,f in self.futures.values():f.cancel()
        self.futures.clear();self.queue.clear()


def prepared(module,plan,rows,chunk=4):
    """Scheduler for engines exposing prepare(plan) and trial(...); one segment per case."""
    return Scheduler(_prepared,(module,plan),range(len(rows)),plan['trials'],chunk)


def trials(scheduler,module,plan,case,row,start,pulse):
    """Ordered trials for one prepared case; the local path is the original sequential call."""
    trial=importlib.import_module(module).trial
    local=lambda i:trial(row['template'],row['data'],plan['seed'],i,plan['max_rounds'],i<plan['trace_trials'],pulse)
    return scheduler.run(case,start,local,pulse)
