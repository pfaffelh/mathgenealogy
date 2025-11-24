# pip install geneagrapher
# pip install pydot
# sudo apt-get install graphviz

import textwrap
import pydot
import re
import os
import json


FILENAME_ANCESTORS_DOT = "ancestors.dot"
FILENAME_ANCESTORS_JSON = "ancestors.json"
FILENAME_ANCESTORS_DOT_OUT = "ancestors_out.dot"
FILENAME_ANCESTORS_PDF = "ancestors.pdf"
FILENAME_DESCENDANTS_DOT = "descendants.dot"
FILENAME_DESCENDANTS_DOT_OUT = "descendants_out.dot"
FILENAME_DESCENDANTS_PDF = "descendants_out.pdf"

MAX_YEAR = 1676               # Die Filterregel: Knoten mit Jahr < 1676 werden entfernt

GET_DATA = False
WRAP_CHARS = 25
MAX_WIDTH=2

staff = [
    {"Name": "Criens", "Vorname": "David", "id": 284881},
    {"Name": "Eberlein", "Vorname": "Ernst", "id": 21024},
    {"Name": "Genovese", "Vorname": "Giuseppe", "id": 324031},
    {"Name": "Lerche", "Vorname": "Hans-Rudolph", "id": 21858},
    {"Name": "Pfaffelhuber", "Vorname": "Peter", "id": 157881},
    {"Name": "Rüschendorf", "Vorname": "Ludger", "id": 21515},
    {"Name": "Schmidt", "Vorname": "Thorsten", "id": 78399},
    {"Name": "Rohde", "Vorname": "Angelika", "id": 98847},
    {"Name": "Witting", "Vorname": "Hermann", "id": 21639},
    {"Name": "Hammerstein", "Vorname": "Ernst August von", "id": 152497}
]

highlight_ids = {str(s["id"]) for s in staff}

def extract_year(node):
    """Extrahiert eine vierstellige Zahl aus node.get_label(), falls vorhanden."""
    label = node.get_label()
    if label is None:
        return None

    # Anführungszeichen entfernen
    label = label.strip('"')

    # Suche nach einer vierstelligen Zahl im Bereich 1000–1999
    match = re.search(r"\b([1-2][0-9]{3})\b", label)
    if match:
        return int(match.group(1))
    return None

def wrap_label(label: str, width: int) -> str:
    """Zeilenumbruch für Node-Labels."""
    lines = label.split("\\n")
    wrapped = []
    for line in lines:
        wrapped.extend(textwrap.wrap(line, width=width))
    return "\\n".join(wrapped)

def find_node(graph, name):
    for node in graph.get_nodes():
        if node.get_name().strip('"') == str(name):
            return node
    return None

def remove_node_and_edges(graph, node):
    # Erst Vorfahr löschen
    for edge in graph.get_edges():
        if node != None and edge.get_destination() == node.get_name():
            remove_node_and_edges(graph, find_node(graph, edge.get_source()))

    # Knoten löschen (falls vorhanden)
    if node != None:
        print(f"Knoten {node.get_name()} wird entfernt.")
        graph.del_node(str(node.get_name()))

        # Alle Kanten löschen, die den Knoten betreffen
        edges_to_remove = []
        for edge in graph.get_edges():
            if edge.get_source() == node.get_name() or edge.get_destination() == node.get_name():
                edges_to_remove.append((edge.get_source(), edge.get_destination()))
        
        for src, dst in edges_to_remove:
            graph.del_edge(src, dst)

def make_gestrichelte_kanten(graph, gestrichelte_kanten):
    for edge in graph.get_edges():
         if (edge.get_source(), edge.get_destination()) in gestrichelte_kanten:
             edge.set_style("dashed")

if GET_DATA:
    command_anc = f"ggrapher -o {FILENAME_ANCESTORS_DOT} {" ".join([str(s["id"]) + ':a' for s in staff])}"
    os.system(command_anc)
    command_anc = f"ggrapher -f json -o {FILENAME_ANCESTORS_JSON} {" ".join([str(s["id"]) + ':a' for s in staff])}"
    print(command_anc)
    os.system(command_anc)

    command_desc = f"ggrapher -o {FILENAME_DESCENDANTS_DOT} {" ".join([str(s["id"]) + ':d' for s in staff])}"
    print(command_desc)
    os.system(command_desc)

# Ancestors

graphs = pydot.graph_from_dot_file(FILENAME_ANCESTORS_DOT)
graph = graphs[0]

with open(FILENAME_ANCESTORS_JSON, "r", encoding="utf-8") as f:
    data = json.load(f)
nodes = data["nodes"]

for node in graph.get_nodes():
    if (node.get_name()) in highlight_ids:
        node.set_fillcolor("lightblue")
        print(f"Node {node.get_label()} gekennzeichnet.")
        node.set_style("filled")
    node.set("shape", "box")
    node.set_penwidth(0)
    label = node.get_label()

    if label:
        # Anführungszeichen entfernen:
        clean = label.strip('"')

        # Text umbrechen
        new_label = wrap_label(clean, WRAP_CHARS)
        print(new_label)
        node.set_label(f'"{new_label}"')

    node.set("width", MAX_WIDTH)
    node.set("fixedsize", False)
    
    if extract_year(node) != None and extract_year(node) < MAX_YEAR:
        remove_node_and_edges(graph, node)

def mark_node(graph, node):
    if node:
        advisor_ids = nodes.get(node.get_name(), {}).get("advisors", [])
        if(advisor_ids != []):
            mark_node(graph, find_node(graph, advisor_ids[0]))
            node.set_penwidth(1)

for node_name in highlight_ids:
    node = find_node(graph, node_name)
    mark_node(graph, node)
for edge in graph.get_edges():
    edge.set("penwidth", "1")
    source_id = find_node(graph, edge.get_source()).get_name()
    destination_id = find_node(graph, edge.get_destination()).get_name()
    advisors_ids = nodes[str(destination_id)].get("advisors", [])
    if advisors_ids !=[]:
        if str(advisors_ids[0]) == str(source_id):
            edge.set_style("solid")
        else:
            edge.set_style("dashed")

graph.write(FILENAME_ANCESTORS_DOT_OUT)
  
command_anc_output = f"dot -Tpdf -Grankdir=TB  -Goverlap=false -Nstyle='rounded,filled' -Nfillcolor='#eef5ff' -Nfontsize=10 -Earrowsize=0.6  {FILENAME_ANCESTORS_DOT_OUT} > {FILENAME_ANCESTORS_PDF}"
print(command_anc_output)
os.system(command_anc_output)

