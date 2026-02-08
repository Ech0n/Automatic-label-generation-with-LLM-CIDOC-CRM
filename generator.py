from parseLLmOutput import parse_llm_output, GeneratedPair
from llm import LLM
from typing import List
import json
from transformers import AutoTokenizer
from judge import Judge

class LabelGenerator:
    def __init__(
        self,
        generation_model,
        judge: Judge,
        activities,
        indexes,
        generation_prompt,
        regeneration_prompt,
        tokenizer,
        llm : LLM,
        prompt_token_limit=1000,
        dev_max_prompts=None,
        max_regeneration_attempts=2,
    ):
        self.max_regens = max_regeneration_attempts
        self.generation_model = generation_model
        self.judge = judge
        self.relations = activities
        self.indexes = indexes
        self.max_prompts = dev_max_prompts
        self.token_limit = prompt_token_limit
        self.generation_prompt = generation_prompt
        self.regeneration_prompt = regeneration_prompt
        self.llm = llm
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer)
        self.system_prompt_tokens = len(self.tokenizer.encode(self.generation_prompt))

    def generate_labels(self):
        prompts, context_maps = self._generate_prompts()
        results = {}
        uncorrected_labels = []
        self.ok_ids = set()
        print(f"Rozpoczynam przetwarzanie. Wygenerowano {len(prompts)} promptów...")
        if self.max_prompts is not None:
            print(
                f"parametr dev_max_prompts ustawiony, przetwarzam tylko {self.max_prompts} z {len(prompts)} promptów"
            )
            prompts = prompts[: self.max_prompts]
        for i, prompt in enumerate(prompts):
            print(f"Przetwarzam serie promptów {i + 1}/{len(prompts)}")
            result = ""
            result_parsed = []
            for k in range(2):
                result_parsed
                result = self.llm.ask(self.generation_model, self.generation_prompt, prompt)
                try:
                    result_parsed = parse_llm_output(result)
                    break
                except Exception:
                    print("Nie czytelna odpowiedz od llm probuje jeszcze raz")
            verdict = self.judge.judge(context_maps[i], result)
            ok_results = self.filter_ok_results(result, verdict)
            self.assing_results_to_map(results, ok_results)
            repeat_loop = len(verdict) != 0
            cur_prompt = prompt
            j = 0
            while repeat_loop:
                cur_prompt = self._generate_repeat_prompts(
                    verdict, context_maps[i], result_parsed
                )
                result = self.llm.ask(
                    self.generation_model, self.regeneration_prompt, cur_prompt
                )
                verdict = self.judge.judge_repeat(context_maps[i], result, self.ok_ids)
                ok_results = self.filter_ok_results(result, verdict)
                self.assing_results_to_map(results, ok_results)
                if j >= self.max_regens:
                    print("Reached max regenerations without imporvments")
                    for a in verdict:
                        uncorrected_labels.append(a)
                    ok_results = self.filter_ok_results(result, [])

                    self.assing_results_to_map(results, ok_results)
                    repeat_loop = False
                elif len(verdict) == 0 or len(ok_results) == len(verdict):
                    repeat_loop = False
                else:
                    result_parsed = parse_llm_output(result)
                j += 1

        return results, uncorrected_labels

    def assing_results_to_map(self, map, ok_results: list[GeneratedPair]):
        for result in ok_results:
            map[result[0]] = result[1]
            self.ok_ids.add(int(result[0]))

    def filter_ok_results(self, result, verdict):
        nok_ids = [pair[0] for pair in verdict]
        pairs = parse_llm_output(result)
        output = []
        for id, label in pairs:
            if id not in nok_ids:
                output.append((id, label))
        return output

    def _generate_repeat_prompts(
        self,
        rejection_list: list[tuple[int, str]],
        activities: dict,
        generated_pairs: list[tuple[int, str]],
    ) -> str:
        repeat_items = []
        bad_label_map = {uid: label for uid, label in generated_pairs}
        for node_id, reason in rejection_list:
            if str(node_id) not in activities.keys():
                print(
                    f"Warning: ID {node_id} found in rejection list but missing in context map."
                )

                continue
            if int(node_id) in self.ok_ids:
                print(f"id: {node_id} already ok skiupping regeneration")
                continue
            item = {
                str(node_id): {
                    "context": activities[str(node_id)],
                    "previous_label": bad_label_map.get(node_id, "[MISSING LABEL]"),
                    "reason": reason,
                }
            }
            repeat_items.append(item)
        print(f"prompts to repeat: {len(repeat_items)}")
        return json.dumps(repeat_items, indent=2, ensure_ascii=False)

    def generate_activity_map(self, activity) -> dict:
        activity_map = {}

        for n in activity:
            typ = str(n[0])
            label = str(n[1]).strip("[]--")

            if typ in activity_map:
                activity_map[typ] += f", {label}"
            else:
                activity_map[typ] = label

        return activity_map

    def _generate_prompts(self):
        prompts = []
        current_batch = []
        context_maps = []

        base_overhead = len(self.tokenizer.encode("[]")) + self.system_prompt_tokens
        current_tokens = base_overhead

        SAFE_LIMIT = self.token_limit - 50

        for i, e in enumerate(self.indexes.keys()):
            activity_map = self.generate_activity_map(self.relations[self.indexes[e]])

            item = {
                str(e): activity_map,
            }

            item_json_str = json.dumps(item, ensure_ascii=False, indent=2)
            item_tokens = len(self.tokenizer.encode(item_json_str))

            separator_tokens = len(self.tokenizer.encode(", ")) if current_batch else 0

            if current_tokens + separator_tokens + item_tokens > SAFE_LIMIT:
                full_json_prompt = json.dumps(
                    current_batch, ensure_ascii=False, indent=2
                )
                prompts.append(full_json_prompt)
                fixed_a = {}
                for x in current_batch:
                    fixed_a.update(x)
                context_maps.append(fixed_a)
                current_batch = [item]
                current_tokens = base_overhead + item_tokens
            else:
                current_batch.append(item)
                current_tokens += separator_tokens + item_tokens
        if len(current_batch) > 0:
            prompts.append(json.dumps(current_batch, ensure_ascii=False, indent=2))
            fixed_a = {}
            for x in current_batch:
                fixed_a.update(x)
            context_maps.append(fixed_a)
        return prompts, context_maps
