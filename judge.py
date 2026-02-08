from parseLLmOutput import parse_llm_output, GeneratedPair
from llm import LLM
from typing import List
import json


class Judge:
    def __init__(self, primary_model, prompt, llm: LLM):
        self.model = primary_model
        self.prompt = prompt
        self.llm = llm

    def judge(self, input, llm_output):
        output = parse_llm_output(llm_output)
        print(f"judge recieved {len(output)} results")
        prompt, missing_generations = self.construct_judge_prompt(input, output)
        return self._judge(prompt, missing_generations)

    def judge_repeat(self, input, llm_output, ok_ids: set):
        output = parse_llm_output(llm_output)
        print(f"judge recieved {len(output)} results")
        if len(output) == 0:
            print(f"0 wynikow: {llm_output}")
        prompt, missing_generations = self.construct_judge_prompt_again(
            input, output, ok_ids
        )
        return self._judge(prompt, missing_generations)

    def _judge(self, prompt, missing_generations):
        odp = self.llm.ask(self.model, self.prompt, prompt)
        odp = odp.strip()
        if odp == "OK" or odp == "":
            print("Judge verdict: everything OK")
            return []
        verdict = parse_llm_output(odp)
        print(f"Judge verdict: Found {len(verdict)} issues")
        prompts_to_repeat = []
        for i, e in enumerate(verdict):
            id, reason = e
            prompts_to_repeat.append((int(id), reason))
        for i, e in enumerate(missing_generations):
            prompts_to_repeat.append(e)
        if len(missing_generations) != 0:
            print(
                f"Added {len(missing_generations)} to judge verdict from failed parsing"
            )
        return prompts_to_repeat

    def construct_judge_prompt(
        self, input_context: dict, output: List[GeneratedPair]
    ) -> str:
        judge_map = {}
        incorrect_labels = []

        output_lookup = {uid: label for uid, label in output}
        for id in input_context.keys():
            context = input_context[id]
            generated_label = output_lookup.get(int(id))
            if not generated_label:
                incorrect_labels.append((id, "Nie wygenerowano żadnej etykiety"))
            else:
                judge_map[str(id)] = {"context": context, "label": generated_label}
        print(f"Judge will ask for {len(judge_map.keys())} events")
        return json.dumps(judge_map, indent=2, ensure_ascii=False), incorrect_labels

    def construct_judge_prompt_again(
        self, input_context: dict, output: List[GeneratedPair], ok_ids: set
    ) -> str:
        judge_map = {}
        incorrect_labels = []

        output_lookup = {uid: label for uid, label in output}
        for id in input_context.keys():
            if int(id) in ok_ids:
                continue
            context = input_context[id]
            generated_label = output_lookup.get(int(id))
            if not generated_label:
                incorrect_labels.append((id, "Nie wygenerowano żadnej etykiety"))
            else:
                judge_map[str(id)] = {"context": context, "label": generated_label}
        print(f"Judge(repeat) will ask for {len(judge_map.keys())} events")
        return json.dumps(judge_map, indent=2, ensure_ascii=False), incorrect_labels
