<!-- nav -->

[🏠 Home](../README.md) · [💡 Findings](../catalog/generated/findings.md) · [🧩 Concepts & techniques](../catalog/generated/landscape.md) · [📚 Sources](../catalog/generated/sources.md) · [🗺️ Plan](../catalog/generated/plan.md) · **[📖 Guide](README.md)**

<!-- /nav -->

# 🤖 Calling LLMs: providers, model families and single-answer prompts

Every call to a language model in this repository goes through one client, `knowledge_graphs.llm.LLM`.

- **You choose** the provider (Ollama, MLX, OpenAI, Anthropic and others) and the model.
- **The client works out** how that provider spells each setting and how that model family is best prompted.
- **The provider is a plugin**, and **the prompts are YAML files**.
- **Each prompt asks for one value** (a label, a span copied from the text, a short name, yes/no, or a number) and never for JSON, because small local models answer one simple question far more reliably than they fill in a structure.

![One llm.ask() call in six steps: ask with a task and its inputs, pick the prompt file for the model family, resolve the sampling settings, rename them for the provider, send one request, parse exactly one value](images/llm-call.svg)

```python
from knowledge_graphs.llm import LLM

llm = LLM("ollama", "qwen3:1.7b-q4_K_M")          # or LLM("mlx", ...), LLM("anthropic", "claude-sonnet-4-5"), ...
answer = llm.ask(
    "relation_type",
    text="INCIDENT-1042 affected Recommendation API.",
    source="INCIDENT-1042",
    target="Recommendation API",
    relation_types=["AFFECTED", "OWNS"],
)
answer.value            # "AFFECTED", or None when the model answered NONE
answer.prompt           # "relation_type@1/qwen3": which prompt file was used
answer.dropped_params   # sampling parameters this provider/model could not take
```

To see exactly what a call would send, without sending it, and to list what is installed:

```bash
kg-llm plan --provider anthropic --model claude-sonnet-4-5 relation_type text="Ada works at Acme." source=Ada target=Acme relation_types=WORKS_AT,OWNS
kg-llm list
```

## 📄 Three kinds of YAML decide every call

- **Where:** `src/knowledge_graphs/resources/llm/`.
- **No repetition:** each kind holds only what varies along its own axis.

| File | Varies by | Holds |
|---|---|---|
| `providers/<provider>.yaml` | provider | which implementation runs it; base URL and API-key variable; how each canonical sampling parameter is **spelled** in that API; ranges; parameters that are always sent (`n: 1`, `candidateCount: 1`, `stream: false`) |
| `models/<family>.yaml` | model family | how model ids are recognised (`match`); whether the family has a system role; how to switch thinking off or strip it; the vendor's recommended sampling; parameters it rejects; per-provider extras |
| `prompts/<task>/<family>.yaml` | task × model family | the task's messages written the way that family is best prompted; the task's sampling; optional per-provider sampling. `default.yaml` serves every family without its own file |

### Canonical sampling parameters

- **The names:** `temperature`, `top_p`, `top_k`, `min_p`, `max_tokens`, `seed`, `stop`, `repeat_penalty`, `presence_penalty`, `frequency_penalty`, `context_window`.
- **Everywhere:** every YAML file uses these names, and a typo fails at load time.
- **Per provider:** a provider YAML maps each one to that API's spelling:

| canonical | Ollama | OpenAI | Anthropic | Gemini | Cohere | MLX | Transformers |
|---|---|---|---|---|---|---|---|
| `temperature` | `options.temperature` | `temperature` | `temperature` (0–1) | `generationConfig.temperature` | `temperature` | `sampler.temp` | `temperature` (0 = greedy) |
| `top_p` | `options.top_p` | `top_p` | `top_p` | `generationConfig.topP` | `p` | `sampler.top_p` | `top_p` |
| `top_k` | `options.top_k` | *dropped* | `top_k` | `generationConfig.topK` | `k` | `sampler.top_k` | `top_k` |
| `max_tokens` | `options.num_predict` | `max_completion_tokens` | `max_tokens` | `generationConfig.maxOutputTokens` | `max_tokens` | `max_tokens` | `max_new_tokens` |
| `seed` | `options.seed` | `seed` | *dropped* | `generationConfig.seed` | `seed` | `mx.random.seed` | `set_seed` |
| `stop` | `options.stop` | `stop` | `stop_sequences` | `generationConfig.stopSequences` | `stop_sequences` | cut after generation | cut after generation |

More spellings, each one line in that provider's YAML:

- Mistral's seed is `random_seed`;
- Bedrock sends `top_k` as `additionalModelRequestFields.top_k`;
- vLLM, Together, Fireworks, OpenRouter and the llama.cpp server also accept `top_k`, `min_p` and a repetition penalty.

### How the parameters for one call are resolved

From lowest to highest precedence:

1. provider `defaults`
2. model-family `sampling`
3. prompt `sampling`
4. prompt `providers.<provider>.sampling`
5. model-family `providers.<provider>.sampling`
6. `LLM(sampling=...)`
7. per-call `sampling=`
8. model-family `force`

Then:
- parameters the family rejects are removed (OpenAI reasoning models take no `temperature`);
- of each mutually exclusive group, only the first is kept (Claude takes `temperature` or `top_p`, not both);
- values are checked against the provider's ranges;
- every parameter is renamed for the provider, and anything the provider cannot take is dropped and listed in `Answer.dropped_params`. With `strict_params=True` it is an error instead.

### Model families shipped

| family | what is different |
|---|---|
| `qwen3` | thinking off: `/no_think` suffix, Ollama `think: false`, `enable_thinking: false` in the MLX/Transformers chat template; Qwen's non-thinking sampling; worked examples in the prompts of three tasks |
| `deepseek_r1` | no system role; reasoning stripped; answer read from the last line; `max_tokens` forced to 2048 |
| `openai_reasoning` (o1/o3/o4/GPT-5) | rejects temperature, top_p, penalties and stop; `max_tokens` forced to 4096 |
| `claude` | temperature and top_p are mutually exclusive; XML-tagged prompt files |
| `gemma` | no system role (folded into the user turn); Gemma 3 sampling |
| `gemini` (2.5+) | thinking tokens count against the output budget, so `max_tokens` is forced to 2048 |
| `llama3`, `qwen2_5`, `mistral`, `phi`, `gpt` | vendor-recommended sampling |
| `default` | everything else |

### Providers shipped

- **One implementation, several providers:** each implementation runs one or more providers.
- **A new OpenAI-compatible API** needs only a YAML file.

| implementation | providers |
|---|---|
| `ollama` | `ollama` |
| `mlx` (in-process, Apple Silicon) | `mlx` |
| `transformers` (in-process) | `transformers` |
| `llama_cpp` (in-process GGUF) | `llama_cpp` |
| `openai_chat` | `openai`, `azure_openai`, `groq`, `together`, `fireworks`, `mistral`, `deepseek`, `openrouter`, `xai`, `huggingface`, `vllm`, `lmstudio`, `llama_cpp_server` |
| `anthropic` | `anthropic` |
| `gemini` | `gemini` |
| `cohere` | `cohere` |
| `bedrock_converse` | `bedrock` |

| Topic | Rule |
|---|---|
| Downloads | in-process providers never download unless the provider YAML or `connection` sets `local_files_only: false` |
| A local model | point an in-process provider at it with `connection={"model_path": ...}`, or pass a local path as the model id |
| Installs | Ollama, MLX (on Apple Silicon), Transformers and every HTTP API work with the base install; Bedrock also needs `pip install boto3`, and in-process llama.cpp needs `pip install llama-cpp-python` |
| API keys | read from the environment variable named in the provider YAML (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `CO_API_KEY`, ...); never stored in YAML |

## 🎯 Single-answer prompts

A prompt's `output` block declares the one value it asks for:

| kind | the answer must be | example task |
|---|---|---|
| `label` | one of `choices` (an input list), matched ignoring case, spaces and underscores | `relation_statement`, `relation_type`, `entity_type` |
| `span` | text copied from the input named by `within`; returned exactly as written there | `next_entity` |
| `text` | one short line (`max_words`, `pattern`) | `entity_label`, `community_summary`, `answer_from_context` |
| `boolean` | yes / no | |
| `number` | one number within `min`/`max` | |
| `query` | one query or other code, on as many lines as it needs; a code fence around it is removed | `text_to_query` |

How a reply becomes one value:

1. **Cleaned:** `<think>` blocks and the family's `strip` patterns are removed, along with `Answer:` prefixes, bullets, quotes and code fences.
2. **Checked:** the rest must be one valid value of the declared kind. Any kind can be answered with the `none` token (default `NONE`), which becomes `Answer.value is None`.
3. **Corrected:** a reply that is still not one valid value gets a corrective turn ("Reply with exactly one of: …"), up to the prompt's `attempts`.
4. **Refused:** after the last attempt, the call raises `OutputError`.

One prompt, `entity_type`, makes an exception to step 4 with `unlisted: none` in its `output` block:

- **What it does:** if the model still names a type that is not among the choices, such as "Person" when it may only choose between places and organisations, that is read as "none of these". `Answer.value` is `None`, and `Answer.unlisted` keeps the name.
- **What it leaves alone:** a remark, a choice with words around it, and a copy of the mention still raise `OutputError`.
- **Why only there:** a statement or a relation that is not on the list may be a listed one in other words. [What was measured](improvement-plan.md#a-type-that-is-not-on-the-list-2026-12-23) covers types only.

A technique that needs several values asks several questions:

| technique | questions |
|---|---|
| `LLMGraphExtractor` | `next_entity` per sentence until NONE (or mentions from any entity extractor passed as `mention_extractor`) → `entity_type` per mention (types it named that are not allowed are counted in the batch's `types_not_allowed`) → `relation_statement` per pair of mentions sharing a sentence |
| `GlinerLLMRelationTypingExtractor` | GLiNER finds mentions → `relation_statement` per pair sharing a sentence |
| `LLMLabelProposalExtractor` | `entity_label` repeatedly, each time told which labels are already chosen, until NONE |

Why `relation_statement` and not `relation_type`:

| | `relation_type` | `relation_statement` |
|---|---|---|
| The question | "which type from A to B?", once per direction | every choice spelled out as a full statement ("Ada WORKS_AT Acme", "Acme WORKS_AT Ada", …) |
| Small local models | ignored the direction: `qwen3:1.7b` and `llama3.2:3b` gave the same type for A→B and B→A | kept it: 4/4 directed test pairs on `qwen3:1.7b`, against 3/6 before |
| Calls per pair | two | one |
| Use it when | the caller already knows the direction | the direction is part of the question |

A live check (local Ollama, packaged prompts, three short texts, five gold triples), with the mentions found by the model itself through `next_entity`:

| Model | Gold triples found | Wrong extra triples | Notes |
|---|---|---|---|
| `qwen3:8b` | 3/5 | 5 | typed every entity it found correctly; missed `Recommendation API` and `London` |
| `llama3.2:3b` | 1/5 | many | split names ("Acme", "Corp") and over-related |
| `qwen3:1.7b-q4_K_M` | 1/5 | 0 | found few mentions |

What follows from it:

- **For small local models,** pass `mention_extractor=` (GLiNER, gazetteer, regex) and let the LLM only type and relate: discovery is the weak step, not the single-answer format.
- **Evidence is never quoted by the model:** mentions are located in the source, and a relation's evidence is the source span from one mention to the other, so the graph cannot contain text the model invented.
- **The trade-off** is more and smaller calls; `max_entities` and `max_pairs` bound them.

## 🧩 Extending

- **Your own directory:** everything below works from a directory of your own, passed as `LLM(config_dirs=[...])` or listed in `KG_LLM_CONFIG_PATH`.
- **Overrides:** a file there overrides the packaged file of the same name.

- **Another OpenAI-compatible endpoint:** add `providers/<name>.yaml` with `implementation: openai_chat` and its parameter spellings.
- **A provider with its own API:** subclass `ProviderImplementation`, register it with `@provider_implementation("<name>")`, or expose it from a package in the `knowledge_graphs.llm_providers` entry-point group. Then add a provider YAML that names it.
- **A model family:** add `models/<family>.yaml` with `match` patterns and a `priority` above any family it overlaps, such as R1-Distill-Qwen over `qwen3`.
- **A prompt for a family:** add `prompts/<task>/<family>.yaml` with `extends: default`, and give only what differs (usually `messages`).
- **Measure it first:** worked examples can move a model's bias instead of its skill. Those that `entity_type` had for Qwen3 made it right 9 points more often when a type fits, and 74 points less often when none does, so they were [removed](improvement-plan.md#what-the-baselines-found).
- **A new task:** add `prompts/<task>/default.yaml` with `inputs`, one `output`, `sampling` and `messages`. `tests/test_llm_providers.py` renders every prompt for every family and fails on unfilled placeholders or on requests for JSON. Add sample inputs for the new task there.

## 🧪 Testing without a model

| Where | What answers | Details |
|---|---|---|
| The fast unit tier | `knowledge_graphs.llm.testing.scripted_llm(reply)` | resolves the real provider, model and prompt YAML but answers with a Python function; `by_task`, `task_of`, `field_value` and `sequence_reply` keep those functions short, and the calls it received, with their native parameters, are in `llm.implementation.calls` |
| The payload tests | a recording transport | `tests/test_llm_providers.py` pins each API's request shape |
| Everything else | the real model | the notebooks, the examples, the benchmarks and the real test tier (`make test-real`, default model `qwen3:1.7b-q4_K_M`, override with `KG_REAL_OLLAMA_MODEL`); if the model is not pulled, they stop with the `ollama pull` command to run |

## 👀 Seeing every call

At `KG_LOG_LEVEL=DEBUG` (or `--log-level DEBUG` on any CLI) each answer is logged with its prompt ref, provider, model, attempt and seconds, and each unparseable attempt is logged before the retry:

```
16:33:43 DEBUG   llm.client   next_entity@1/qwen3 -> 'Alan Turing' in 0.92s  provider=ollama model=qwen3:1.7b-q4_K_M attempt=1
16:33:43 DEBUG   llm.client   relation_statement@1/default -> None in 0.09s  provider=ollama model=qwen3:1.7b-q4_K_M attempt=1
```

- **`-> None`** is the model answering NONE.
- **The rest of the logging setup** is in [troubleshooting.md](troubleshooting.md).

<!-- pager -->

---

← [🗂️ Repository map](repo-map.md) · ↑ [📖 Guide](README.md) · [🧪 Testing](testing.md) →

<!-- /pager -->
