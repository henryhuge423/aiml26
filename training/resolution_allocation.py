"""Plan expensive reads and requests for genuinely additional pixels separately."""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


def allocate_resolution(gains, reads, native_requests):
    """Exact maximum predicted gain with fixed call and native-packet counts.

    Columns are [low, native]. Every photograph is read at most once. The
    constraint matrix is a bipartite incidence matrix, so its LP vertices are
    integral. No local-reader output is used by this planning operation.
    """
    gains=np.asarray(gains,dtype=float)
    n=len(gains)
    if gains.shape!=(n,2) or not np.isfinite(gains).all():raise ValueError('finite N x 2 gains required')
    if not 0<=native_requests<=reads<=n:raise ValueError('invalid resource capacities')
    if reads==0:return np.zeros(n,dtype=np.int8)
    variables=np.arange(2*n)
    case=np.repeat(np.arange(n),2)
    upper=coo_matrix((np.ones(2*n),(case,variables)),shape=(n,2*n)).tocsr()
    equality=coo_matrix((np.r_[np.ones(2*n),np.ones(n)],
        (np.r_[np.zeros(2*n,dtype=int),np.ones(n,dtype=int)],np.r_[variables,2*np.arange(n)+1])),shape=(2,2*n)).tocsr()
    result=linprog(-gains.ravel(),A_ub=upper,b_ub=np.ones(n),A_eq=equality,
        b_eq=np.array([reads,native_requests]),bounds=(0,1),method='highs')
    if not result.success:raise RuntimeError(result.message)
    assignment=np.rint(result.x).astype(np.int8).reshape(n,2)
    if np.max(np.abs(result.x-np.rint(result.x)))>1e-5:raise RuntimeError('nonintegral assignment')
    if assignment.sum()!=reads or assignment[:,1].sum()!=native_requests or (assignment.sum(1)>1).any():
        raise RuntimeError('resource mismatch')
    return assignment[:,0]+2*assignment[:,1]


def staged_resolution(gains,reads,native_requests,case_rank=None,native_rank=None):
    gains=np.asarray(gains)
    n=len(gains)
    if case_rank is None:case_rank=gains.max(1)
    cases=np.argsort(-np.asarray(case_rank),kind='stable')[:reads]
    if native_rank is None:native_rank=gains[:,1]-gains[:,0]
    native=cases[np.argsort(-np.asarray(native_rank)[cases],kind='stable')[:native_requests]]
    state=np.zeros(n,dtype=np.int8)
    state[cases]=1
    state[native]=2
    return state
