import os
import sys


def components_of(adj, active):
    comps = []
    rest = active
    while rest:
        lsb = rest & -rest
        comp = lsb
        stack = lsb
        rest ^= lsb
        while stack:
            b = stack & -stack
            stack ^= b
            nb = adj[b.bit_length() - 1] & rest
            while nb:
                b2 = nb & -nb
                nb ^= b2
                rest ^= b2
                comp |= b2
                stack |= b2
        comps.append(comp)
    return comps


def bipartite_matching(adj, comp):
    # Maximum matching size when the induced subgraph is bipartite, else None.
    # By Koenig's theorem the matching size is the minimum vertex cover size.
    color = [-1] * 40
    left = []
    m = comp
    while m:
        b = m & -m
        m ^= b
        s = b.bit_length() - 1
        if color[s] >= 0:
            continue
        color[s] = 0
        stack = [s]
        while stack:
            v = stack.pop()
            cv = color[v] ^ 1
            nb = adj[v] & comp
            while nb:
                bb = nb & -nb
                nb ^= bb
                u = bb.bit_length() - 1
                cu = color[u]
                if cu < 0:
                    color[u] = cv
                    stack.append(u)
                elif cu != cv:
                    return None
    m = comp
    while m:
        b = m & -m
        m ^= b
        v = b.bit_length() - 1
        if color[v] == 0:
            left.append(v)
    left.sort(key=lambda v: (adj[v] & comp).bit_count())
    match_r = [-1] * 40
    seen = [0] * 40
    stamp = [0]

    def try_k(v):
        nb = adj[v] & comp
        while nb:
            b = nb & -nb
            nb ^= b
            u = b.bit_length() - 1
            if seen[u] == stamp[0]:
                continue
            seen[u] = stamp[0]
            if match_r[u] < 0 or try_k(match_r[u]):
                match_r[u] = v
                return True
        return False

    res = 0
    for v in left:
        stamp[0] += 1
        if try_k(v):
            res += 1
    return res


def clique_alpha(cadj, full):
    # Maximum clique of the complement graph (= maximum independent set of G)
    # by Tomita-style branch and bound with greedy colouring bounds on bitmasks.
    # Vertices are relabelled so index order is complement-degree descending,
    # which makes the plain greedy clique below a strong first lower bound.
    cand = full
    bc = 0
    m = full
    while m:
        b = m & -m
        m ^= b
        v = b.bit_length() - 1
        if (cand >> v) & 1:
            bc += 1
            cand &= cadj[v]

    def expand(P, depth):
        nonlocal bc
        classes = []
        p = P
        while p:
            q = p
            cls = 0
            while q:
                b = q & -q
                cls |= b
                q &= ~cadj[b.bit_length() - 1]
                q &= ~b
                p &= ~b
            classes.append(cls)
        pcur = P
        for ci in range(len(classes) - 1, -1, -1):
            if depth + ci + 1 <= bc:
                return
            cls = classes[ci]
            while cls:
                b = cls & -cls
                cls &= ~b
                new_p = pcur & cadj[b.bit_length() - 1]
                if new_p:
                    expand(new_p, depth + 1)
                elif depth + 1 > bc:
                    bc = depth + 1
                pcur &= ~b

    expand(full, 0)
    return bc


def solve_component(adj, comp):
    # Relabel vertices: degree in G ascending (complement degree descending),
    # ties broken by triangle count descending. This ordering makes the greedy
    # colouring bound in the clique search much stronger.
    verts = []
    m = comp
    while m:
        b = m & -m
        m ^= b
        verts.append(b.bit_length() - 1)

    def order_key(v):
        nb = adj[v] & comp
        tri = 0
        mm = nb
        while mm:
            b = mm & -mm
            mm ^= b
            tri += (adj[v] & adj[b.bit_length() - 1] & comp).bit_count()
        return (nb.bit_count(), -tri)

    verts.sort(key=order_key)
    n = len(verts)
    idx = {v: i for i, v in enumerate(verts)}
    full = (1 << n) - 1
    cadj = [0] * n
    for v in verts:
        mask = 0
        mm = adj[v] & comp
        while mm:
            b = mm & -mm
            mm ^= b
            mask |= 1 << idx[b.bit_length() - 1]
        cadj[idx[v]] = full & ~mask & ~(1 << idx[v])
    return n - clique_alpha(cadj, full)


def solve_graph(n, adj):
    active = 0
    for v in range(n):
        if adj[v]:
            active |= 1 << v
    if not active:
        return 0
    total = 0
    for comp in components_of(adj, active):
        bm = bipartite_matching(adj, comp)
        if bm is not None:
            total += bm
        else:
            total += solve_component(adj, comp)
    return total


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    data = None
    out_name = None
    try:
        names = [x for x in os.listdir(in_dir) if x.endswith(".in")]
    except OSError:
        names = []
    if names:
        names.sort()
        fname = names[0]
        with open(os.path.join(in_dir, fname), "rb") as f:
            data = f.read()
        out_name = fname[:-3] + ".out"
    else:
        data = sys.stdin.buffer.read()
    nums = list(map(int, data.split()))
    if not nums:
        return
    t = nums[0]
    pos = 1
    out = []
    for _ in range(t):
        n = nums[pos]
        mm = nums[pos + 1]
        pos += 2
        adj = [0] * n
        for _e in range(mm):
            u = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if u != v:
                adj[u] |= 1 << v
                adj[v] |= 1 << u
        out.append(str(solve_graph(n, adj)))
    text = "\n".join(out) + ("\n" if out else "")
    if out_name is not None:
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            pass
        with open(os.path.join(out_dir, out_name), "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
