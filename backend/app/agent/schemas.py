from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Search(Arguments):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=10)


class Read(Arguments):
    file_id: str = Field(pattern="^[0-9a-f]{32}$")
    start_line: int = Field(1, ge=1, le=10000000)
    end_line: int = Field(200, ge=1, le=10000000)


class Calculate(Arguments):
    expression: str = Field(min_length=1, max_length=200)


class Format(Arguments):
    text: str = Field(min_length=1, max_length=4000)
    format: Literal["bullet_list", "numbered_list", "markdown_table", "summary"]


class Message(Arguments):
    content: str = Field(min_length=1, max_length=4000)
