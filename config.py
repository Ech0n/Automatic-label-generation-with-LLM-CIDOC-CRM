from enum import Enum
from rdflib import Namespace
import yaml

class Settings:
    def __init__(self, data: dict):
        try:
            self.generation_model = Model(data["generation_model"])
            self.judge_model = Model(data["judge_model"])
            self.generation_tokenizer = getTokenizerForModel(self.generation_model)
            self.judge_tokenizer = getTokenizerForModel(self.judge_model)
            self.generation_model_name = getModelName(self.generation_model)
            self.judge_model_name = getModelName(self.judge_model)
            self.cidoc_namesapce = Namespace(data["cidoc_namespace"])
            self.noLabelNodesClasses = data["empty_label_nodes_classes"]
            self.generation_prompt_token_limit = int(data["generation_prompt_token_limit"])
            self.max_regeneration_limit = int(data["max_regeneration_limit"]) - 1
        except ValueError as e:
            raise ValueError(f"Invalid config value: {e}")

    def __repr__(self):
        return f"gen model: {self.generation_model}, judge model: {self.judge_model}\ncidoc namespace: {self.cidoc_namesapce}, empty label nodes classes: {self.noLabelNodesClasses}"

def load_settings() -> Settings:
    with open("./config.yml") as f:
        data = yaml.safe_load(f)
    return Settings(data)


class Model(Enum):
    LLAMA70B = "llama70b"
    KIMIV2 = "kimiv2"
    GPTOSS120B = "gptoss120b"
    LLAMA8B = "llama8b"


def getModelName(model: Model):
    LLAMA70B = "llama-3.3-70b-versatile"
    KIMIV2 = "moonshotai/kimi-k2-instruct"
    GPTOSS120B = "openai/gpt-oss-120b"
    LLAMA8B = "llama-3.1-8b-instant"
    if model == Model.GPTOSS120B:
        return GPTOSS120B
    elif model == Model.KIMIV2:
        return KIMIV2
    elif model == Model.LLAMA70B:
        return LLAMA70B
    elif model == Model.LLAMA8B:
        return LLAMA8B


def getTokenizerForModel(model: Model):
    GPT4TOKENIZER = "Xenova/gpt-4"  # gptoss120b i kimiv2
    LLAMATOKENIZER = "NousResearch/Meta-Llama-3-8B"  # llama70b i llama8b
    if model == Model.GPTOSS120B or model == Model.KIMIV2:
        return GPT4TOKENIZER
    else:
        return LLAMATOKENIZER
