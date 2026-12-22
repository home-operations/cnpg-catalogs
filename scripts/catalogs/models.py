"""The source files' models, and the JSON schemas generated from them."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    ValidationInfo,
    model_validator,
)
from pydantic.json_schema import GenerateJsonSchema

type Document = dict[str, Any]


@dataclass(frozen=True, order=True)
class Target:
    """A PostgreSQL major on one OS, which is one image in one catalog."""

    major: int
    os: str

    def __str__(self) -> str:
        return f"PostgreSQL {self.major} on {self.os}"


def _unique(values: list[str]) -> list[str]:
    if duplicates := sorted(value for value, count in Counter(values).items() if count > 1):
        raise ValueError(f"lists {', '.join(duplicates)} more than once")
    return values


UniqueStrings = Annotated[
    list[str], AfterValidator(_unique), Field(json_schema_extra={"uniqueItems": True})
]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Image(_Model):
    major: int = Field(ge=10)
    os: UniqueStrings = Field(
        min_length=1,
        description="Debian releases this image is for. "
        "Listing one claims the image is ABI-compatible with it.",
    )
    image: str = Field(
        pattern=r"^[^\s:@]+:[^\s@]+@sha256:[a-f0-9]{64}$",
        description="Image reference with both a tag and a digest. Renovate updates both.",
    )

    def targets(self) -> list[Target]:
        return [Target(self.major, os) for os in self.os]


class ExtensionImage(Image):
    major: int = Field(ge=18, description="Image volume extensions need PostgreSQL 18 or later.")


class EnvVar(_Model):
    name: str
    value: str


class E2E(_Model):
    own_cluster: bool = Field(
        False,
        description="true runs the extension in its own Cluster, "
        "for an extension that disrupts PostgreSQL by design.",
    )
    sql: str = Field(
        "",
        min_length=1,
        description="A psql script that runs as the superuser in the Database, "
        "after it has created the extensions. It stops at the first error.",
    )


class _Source(_Model):
    """A source file. Validate it with `context={"file": <path in the repository>}`."""

    _file: Path = PrivateAttr()

    # Declared by each subclass instead, so that images comes last in the schemas.
    if TYPE_CHECKING:
        images: Sequence[Image]

    @model_validator(mode="after")
    def _set_file(self, info: ValidationInfo) -> Self:
        self._file = info.context["file"]
        return self

    @property
    def file(self) -> Path:
        return self._file

    def targets(self) -> list[Target]:
        return [target for image in self.images for target in image.targets()]

    def runs_on(self, target: Target) -> bool:
        return target in self.targets()

    def image_for(self, target: Target) -> Image:
        return next(image for image in self.images if target in image.targets())


class PostgreSQL(_Source):
    model_config = ConfigDict(title="PostgreSQL base images")

    images: list[Image]


class Extension(_Source):
    """The catalog entry's name is the filename."""

    model_config = ConfigDict(title="PostgreSQL extension")

    sql_name: str = Field(
        "", min_length=1, description="The name CREATE EXTENSION takes, if it isn't the filename."
    )
    shared_preload_libraries: UniqueStrings = Field(
        default_factory=list,
        min_length=1,
        description="Libraries a Cluster has to preload to use this extension.",
    )
    required_extensions: UniqueStrings = Field(
        default_factory=list,
        min_length=1,
        description="Extensions this one depends on, by filename.",
    )
    ld_library_path: list[str] = Field(
        default_factory=list, min_length=1, description="Copied to the catalog entry."
    )
    env: list[EnvVar] = Field(
        default_factory=list, min_length=1, description="Copied to the catalog entry."
    )
    postgresql_parameters: dict[str, str] = Field(
        default_factory=dict,
        min_length=1,
        description="PostgreSQL parameters a Cluster has to set to use this extension.",
    )
    create_extension: bool = Field(
        True,
        description="false for an extension that a Database can't create, like an output plugin.",
    )
    e2e: E2E = Field(default_factory=E2E, description="How the e2e test runs it.")
    images: list[ExtensionImage]

    @model_validator(mode="after")
    def _default_sql_name(self) -> Self:
        if "sql_name" not in self.model_fields_set:
            self.sql_name = self.name
        return self

    @property
    def name(self) -> str:
        return self.file.stem

    def catalog_entry(self, target: Target) -> Document:
        return {
            "name": self.name,
            "image": {"reference": self.image_for(target).image},
            **self.model_dump(include={"ld_library_path", "env"}, exclude_unset=True),
        }


class _SchemaGenerator(GenerateJsonSchema):
    """Leaves out field titles, which repeat the field names, and defaults, which the
    descriptions cover: sql_name's is only a placeholder, which its validator replaces with the
    filename."""

    def default_schema(self, schema: Any) -> Any:
        return self.generate_inner(schema["schema"])

    def field_title_should_be_set(self, schema: Any) -> bool:
        return False


def json_schema(model: type[BaseModel]) -> Document:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$comment": "Generated from scripts/catalogs/models.py by `mise run generate`. DO NOT EDIT.",
        **model.model_json_schema(schema_generator=_SchemaGenerator),
    }


SCHEMAS = {"postgresql.json": PostgreSQL, "extension.json": Extension}
