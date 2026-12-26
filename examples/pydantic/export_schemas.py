"""Export two Pydantic v2 input schemas; no API or model calls are made."""
import argparse
import json
from pathlib import Path

from pydantic import BaseModel


class BeforeQuote(BaseModel):
    amount: int
    currency: str = "USD"


class AfterQuote(BaseModel):
    amount: int
    currency: str


def export(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for name, model in (("before", BeforeQuote), ("after", AfterQuote)):
        (destination / f"{name}.json").write_text(
            json.dumps(model.model_json_schema(), indent=2) + "\n", encoding="utf-8"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    export(parser.parse_args().output_dir)
