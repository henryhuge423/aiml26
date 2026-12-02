"""Acquire low-resolution interpretations before allocating remaining native reads."""
import numpy as np


def allocate_feedback(initial_gain,direct_native_gain,post_gain,reads,native_packets):
    """Each upgraded case costs two calls; post_gain is evaluated only on probes."""
    initial_gain=np.asarray(initial_gain)
    direct_native_gain=np.asarray(direct_native_gain)
    n=len(initial_gain)
    if not 0<=native_packets<=reads<=n:raise ValueError('invalid call/packet counts')
    probe_count=reads-native_packets
    probes=np.argsort(-initial_gain,kind='stable')[:probe_count]
    gain=direct_native_gain.copy()
    if len(probes):gain[probes]=post_gain(probes)
    native=np.argsort(-gain,kind='stable')[:native_packets]
    state=np.zeros(n,dtype=np.int8)
    state[probes]=1
    state[native]+=2
    calls=np.asarray([0,1,1,2])[state].sum()
    packets=(state>=2).sum()
    assert calls==reads and packets==native_packets
    return state,probes,gain


def feedback_inputs(features,primary,low_probability,low_raw):
    p=np.asarray(low_probability)
    q=np.asarray(primary)
    raw=np.clip(low_raw,1e-5,1-1e-5)
    return np.c_[features,np.log(raw/(1-raw)),p,p-q,np.abs(2*p-1),((p>.5)!=(q>.5)).astype(float)]
