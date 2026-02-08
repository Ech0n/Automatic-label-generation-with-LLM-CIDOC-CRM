from typing import Tuple, List, TypeAlias
import json

Label: TypeAlias = str
ID: TypeAlias = int
GeneratedPair: TypeAlias = Tuple[ID, Label]


def parse_llm_output(text: str) -> list[tuple[str, str]]:
    clean_text = text.replace("```json", "").replace("```", "").strip()

    try:
        data = json.loads(clean_text)

        if isinstance(data, dict):
            results: List[GeneratedPair] = []
            for key in data.keys():
                label = str(data[key])
                node_id = int(key)
                results.append((node_id, label))
            return results
        elif isinstance(data, list):
            print("LLM zwrocil odpowiedz w zlym formacie, fallback parsing")
            print(f"sample entry: {data[0]}")
            results: List[GeneratedPair] = []
            for obj in data:
                if isinstance(obj, dict):
                    if len(obj.keys()) != 1:
                        print("Nie udalo sie z parsować odpowiedzi z LLM")
                        return []
                    node_id = list(obj.keys())[0]
                    label = str(obj[node_id])
                    results.append((int(node_id), label))
                elif isinstance(obj, list):
                    if len(obj) == 2:
                        results.append((obj[0], obj[1]))
                    else:
                        print("Nie udalo sie z parsować odpowiedzi z LLM")
                        return []

            return results

    except (json.JSONDecodeError, ValueError):
        print("ERROR WHILE DECODING LLM RESP")
        print(clean_text)
        return []
    return []
