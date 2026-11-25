import json
from pydantic import BaseModel, Field
from typing import Any, Tuple, Optional


def relation_key(relation) -> str:
    """efkg: JSON key of a (subject, predicate, object) triple, used in Graph.relation_sources."""
    return json.dumps(list(relation), ensure_ascii=False)


def merge_sources(target: dict[str, set[str]], key: str, ids) -> None:
    """efkg: add chunk ids to target[key]."""
    target.setdefault(key, set()).update(ids)


# ~~~ DATA STRUCTURES ~~~
class Graph(BaseModel):
    entities: set[str] = Field(
        ..., description="All entities including additional ones from response"
    )
    edges: set[str] = Field(..., description="All edges")
    relations: set[Tuple[str, str, str]] = Field(
        ..., description="List of (subject, predicate, object) triples"
    )
    entity_clusters: Optional[dict[str, set[str]]] = None
    edge_clusters: Optional[dict[str, set[str]]] = None

    entity_metadata: dict[str, set[str]] | None = None

    # efkg: provenance. Ids of the input chunks each entity / relation was extracted from
    # (only filled when generate() is called with pre-chunked input, `chunks=`). Carried through
    # deduplication: merged entities / relations get the union of the ids.
    # relation_sources is keyed by relation_key((subject, predicate, object)).
    entity_sources: dict[str, set[str]] | None = None
    relation_sources: dict[str, set[str]] | None = None

    @staticmethod
    def from_file(file_path: str) -> "Graph":
        """
        Load the graph from a file.
        Fix graph entities and edges for missing ones defined in relations.
        """
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            graph = Graph.model_validate(data)

        # Fix graph entities and edges
        for relation in graph.relations:
            if relation[0] not in graph.entities:
                graph.entities.add(relation[0])
            if relation[1] not in graph.edges:
                graph.edges.add(relation[1])
            if relation[2] not in graph.entities:
                graph.entities.add(relation[2])

        return graph

    def to_file(self, file_path: str):
        """
        Save the graph to a file.
        """
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(self.model_dump_json(indent=2))

    def stats(self, name: Optional[str] = None):
        """
        Print the stats of the graph.
        """
        print(
            f"{name or 'Graph'} with:\n\t{len(self.entities)} entities\n\t{len(self.edges)} edges\n\t{len(self.relations)} relations"
        )
