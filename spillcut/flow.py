"""Dinic residual flow, including safe addition of new directed arcs."""
from collections import deque
from dataclasses import dataclass


@dataclass
class Edge:
    dest: int
    reverse: int
    capacity: int


class Flow:
    def __init__(self, nodes):
        self.edges = [[] for _ in range(nodes)]
        self.value = 0
        self.phases = 0
        self._forward = []

    def add(self, source, dest, capacity):
        self._forward.append((source, len(self.edges[source])))
        forward = Edge(dest, len(self.edges[dest]), capacity)
        backward = Edge(source, len(self.edges[source]), 0)
        self.edges[source].append(forward)
        self.edges[dest].append(backward)

    def clear_flow(self):
        """Keep the topology and reset to zero flow for the study ablation."""
        for source, index in self._forward:
            arc = self.edges[source][index]
            reverse = self.edges[arc.dest][arc.reverse]
            arc.capacity += reverse.capacity
            reverse.capacity = 0
        self.value = 0

    def run(self, source, sink):
        while True:
            level = [-1]*len(self.edges)
            level[source] = 0
            queue = deque([source])
            while queue:
                u = queue.popleft()
                for edge in self.edges[u]:
                    if edge.capacity > 0 and level[edge.dest] == -1:
                        level[edge.dest] = level[u]+1
                        queue.append(edge.dest)
            if level[sink] == -1:
                break
            self.phases += 1
            cursor = [0]*len(level)
            while True:
                increase = self._augment(source, sink, level, cursor)
                if not increase:
                    break
                self.value += increase
        return self.value

    def _augment(self, source, sink, level, cursor):
        # Iterative blocking-flow DFS, so long narrow corridors cannot overflow
        # Python's recursion limit. A dead-end edge is advanced permanently
        # within its current level graph.
        nodes = [source]
        arc = []
        while nodes:
            u = nodes[-1]
            if u == sink:
                amount = min(self.edges[v][e].capacity for v, e in arc)
                for v, e in arc:
                    edge = self.edges[v][e]
                    edge.capacity -= amount
                    self.edges[edge.dest][edge.reverse].capacity += amount
                return amount
            while cursor[u] < len(self.edges[u]):
                edge = self.edges[u][cursor[u]]
                if edge.capacity and level[edge.dest] == level[u]+1:
                    arc.append((u,cursor[u]))
                    nodes.append(edge.dest)
                    break
                cursor[u] += 1
            else:
                nodes.pop()
                if arc:
                    previous, _ = arc.pop()
                    cursor[previous] += 1
        return 0

    def reachable(self, source):
        seen = {source}
        queue = deque([source])
        while queue:
            for edge in self.edges[queue.popleft()]:
                if edge.capacity and edge.dest not in seen:
                    seen.add(edge.dest)
                    queue.append(edge.dest)
        return seen
