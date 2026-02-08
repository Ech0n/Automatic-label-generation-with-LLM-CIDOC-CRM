from rdflib import Graph,  URIRef, Literal, RDFS
import os
from dotenv import load_dotenv
from llm import LLM
from config import load_settings, Settings
from graph import (
    loadGraph,
    find_nodes_without_label,
    create_relations_map,
    printRelationStatistics,
    buildIndexMapForRelations,
)
from judge import Judge
from generator import LabelGenerator

load_dotenv()
api_key = os.getenv("API_KEY")
fileName = os.getenv("GRAPH_FILENAME")

with open("./prompts/judge.prompt.txt", "r", encoding="utf-8") as f:
    judge_prompt = f.read()
with open("./prompts/generation.prompt.txt", "r", encoding="utf-8") as f:
    generation_prompt = f.read()
with open("./prompts/regeneration.prompt.txt", "r", encoding="utf-8") as f:
    regeneration_prompt = f.read()


settings = load_settings()
print(f"Loaded config: \n{settings}")


def save_labels_to_graph(g: Graph, labels):
    output_file = "output_graph.rdf"
    for id, label in labels.items():
        uri = indexMap[id]
        subject = URIRef(uri)

        g.remove((subject, RDFS.label, None))
        g.add((subject, RDFS.label, Literal(label, lang="pl")))

    g.serialize(destination=output_file, format="xml")


def show_errors(errors, labels, relationMap):
    print("Wypisuje etykiety których nie udało się dobrze wygenerować")
    for id, reason in errors:
        uri = indexMap[id]
        print(f"- uri: {uri}")
        print(f"    ostateczny powód odrzucenia etykiety: {reason}")
        print(f"    etykieta: {labels[id]}")
        print("     relacje:")
        for relation in relationMap[uri]:
            print(f"    - {relation[0]}: {relation[1]}")


if __name__ == "__main__":
    g = loadGraph(fileName)
    emptyNodes = find_nodes_without_label(g, settings)
    relationsMap = create_relations_map(g, emptyNodes)
    printRelationStatistics(relationsMap)
    indexMap = buildIndexMapForRelations(relationsMap)

    llm = LLM(api_key)
    judge = Judge(settings.judge_model_name, judge_prompt, llm)
    label_generator = LabelGenerator(
        settings.generation_model_name,
        judge,
        relationsMap,
        indexMap,
        generation_prompt,
        regeneration_prompt,
        settings.generation_tokenizer,
        llm,
        prompt_token_limit=settings.generation_prompt_token_limit,
        max_regeneration_attempts=settings.max_regeneration_limit,
        dev_max_prompts=None
    )

    labels, needs_correction = label_generator.generate_labels()
    save_labels_to_graph(g, labels)
    show_errors(needs_correction, labels, relationsMap)