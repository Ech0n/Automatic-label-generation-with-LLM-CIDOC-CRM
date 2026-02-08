from config import Settings
from rdflib import Graph, RDF, URIRef,  RDFS
import numpy as np

def loadGraph(fileName):
    g = Graph()
    g.parse(fileName)
    return g


def find_nodes_without_label(g: Graph, settings: Settings):
    no_label_classes = []
    for x in settings.noLabelNodesClasses:
        no_label_classes.append(settings.cidoc_namesapce[x])
    nodes = set()
    for a in no_label_classes:
        for s in g.subjects(RDF.type, a):
            if str(g.value(s, RDFS.label)) != str(s.fragment):
                continue
            nodes.add(s)

    nodes = list(nodes)
    print(f"Found {len(nodes)} nodes without label")
    return nodes


def create_relations_map(g : Graph, nodes):
    def clean_uri(uri: URIRef):
        t = uri.split("/")[-1]
        if uri.fragment != "":
            t = uri.fragment
        t = t.lstrip("NP1234567890i").replace("_", " ").strip()
        return t

    def get_best_label(node):
        all_labels = list(g.objects(node, RDFS.label))

        if not all_labels:
            return None

        valid_labels = []

        node_str = str(node)
        for l in all_labels:
            l_str = str(l)

            if len(l_str) > 10 and len(node_str) > 10:
                if node_str[-12:] == l_str[-12:]:
                    continue

            if (
                l_str[0] == "E" and (l_str[3] == "_" or l_str[2] == "_")
            ) or l_str.startswith("http"):
                continue

            valid_labels.append(l)

        if not valid_labels:
            return None

        pl_labels = [l for l in valid_labels if getattr(l, "language", "") == "pl"]
        if pl_labels:
            return max(pl_labels, key=lambda x: len(str(x)))

        return max(valid_labels, key=lambda x: len(str(x)))

    def build_neighbour_value_list(g : Graph, neighboors):
        nrbrs = []
        for n, p in neighboors:
            typ = g.value(n, RDF.type)
            if typ is None:
                continue

            best_label = get_best_label(n)

            if best_label is None:
                continue

            nrbrs.append(
                (clean_uri(p), str(best_label), getattr(best_label, "language", ""))
            )

        return nrbrs

    relationsMap = dict()
    for activity in nodes:
        neighboors = []
        for s, p, o in g.triples((None, None, activity)):
            neighboors.append((s, p))
        for s, p, o in g.triples((activity, None, None)):
            neighboors.append((o, p))
        relationsMap[activity] = build_neighbour_value_list(g, neighboors)

    return relationsMap


def buildIndexMapForRelations(relations):
    indexMap = {}
    i = 0
    for uri in relations.keys():
        indexMap[i] = uri
        i += 1
    return indexMap


def printRelationStatistics(relations):
    avg = np.mean([len(a) for a in relations.values()])
    maximum = np.max([len(a) for a in relations.values()])
    minimum = np.min([len(a) for a in relations.values()])
    print(
        f"Avergae relations for single node: {avg:.2f}, Maximum relations for single node: {maximum}, Minium relations for single node: {minimum}"
    )
