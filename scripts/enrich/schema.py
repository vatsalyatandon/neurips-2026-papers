"""JSON schemas for every generated artifact."""

PAPER_TYPES = ["method", "benchmark_or_dataset", "theory", "application", "position", "other"]
INSTITUTION_TYPES = ["academia", "industry", "government", "non-profit", "unknown"]

PAPER_OUTPUT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["one_liner", "plain_summary", "tags", "paper_type"],
    "properties": {
        "one_liner": {"type": "string", "minLength": 8, "maxLength": 220},
        "plain_summary": {
            "type": "array", "minItems": 3, "maxItems": 4,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["text", "sources"],
                "properties": {
                    "text": {"type": "string", "minLength": 10},
                    "sources": {"type": "array", "minItems": 1, "maxItems": 4,
                                "items": {"type": "integer", "minimum": 0}},
                },
            },
        },
        "tags": {"type": "array", "minItems": 3, "maxItems": 5,
                 "items": {"type": "string", "minLength": 2, "maxLength": 40}},
        "paper_type": {"type": "string", "enum": PAPER_TYPES},
    },
}

AFFILIATION_OUTPUT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["items"],
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["index", "canonical", "type", "country"],
                "properties": {
                    "index": {"type": "integer", "minimum": 0},
                    "canonical": {"type": "string"},
                    "type": {"type": "string", "enum": INSTITUTION_TYPES},
                    "country": {"type": "string"},
                },
            },
        }
    },
}

LABEL_OUTPUT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["label", "description"],
    "properties": {
        "label": {"type": "string", "minLength": 2, "maxLength": 60},
        "description": {"type": "string", "minLength": 10, "maxLength": 240},
    },
}

BRIEF_OUTPUT = {
    "type": "object",
    "additionalProperties": False,
    "required": ["brief"],
    "properties": {"brief": {"type": "string", "minLength": 400, "maxLength": 2200}},
}

# Artifact schemas (used by validate.py)
PAPER_RECORD = {
    "type": "object",
    "required": ["id", "abstract_sha256", "one_liner", "plain_summary", "tags",
                 "paper_type", "institutions", "neighbours"],
    "properties": {
        "id": {"type": "integer"},
        "abstract_sha256": {"type": "string"},
        "one_liner": {"type": ["string", "null"]},
        "plain_summary": {"type": ["array", "null"]},
        "tags": {"type": ["array", "null"]},
        "paper_type": {"type": ["string", "null"]},
        "institutions": {"type": "array"},
        "neighbours": {"type": "array", "items": {"type": "integer"}},
        "model": {"type": "string"},
        "prompt_version": {"type": "string"},
    },
}

CLUSTERS = {
    "type": "object",
    "required": ["themes", "topics", "papers"],
    "properties": {
        "themes": {"type": "array", "minItems": 12, "maxItems": 20},
        "topics": {"type": "array", "minItems": 120, "maxItems": 200},
        "papers": {"type": "object"},
    },
}

META = {
    "type": "object",
    "required": ["embedding", "clustering"],
    "properties": {"embedding": {"type": "object"}, "clustering": {"type": "object"}},
}
