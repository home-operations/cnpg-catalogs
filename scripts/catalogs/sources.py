"""Load the source files, and check them against each other."""

from collections import Counter
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

from catalogs.models import Extension, PostgreSQL, Target


class SourceError(Exception):
    """The source files are invalid. The message has one error per line."""


@dataclass(frozen=True)
class Sources:
    postgresql: PostgreSQL
    extensions: dict[str, Extension]

    def oses(self) -> list[str]:
        return sorted({target.os for target in self.postgresql.targets()})

    def targets(self, os: str) -> list[Target]:
        return sorted(target for target in self.postgresql.targets() if target.os == os)

    def extensions_for(self, target: Target) -> list[Extension]:
        return [extension for extension in self.extensions.values() if extension.runs_on(target)]


def load_sources(root: Path) -> Sources:
    errors: list[str] = []
    postgresql = _load(PostgreSQL, root, Path("postgresql.yaml"), errors)
    extensions = {
        path.stem: _load(Extension, root, path.relative_to(root), errors)
        for path in sorted((root / "extensions").glob("*.yaml"))
    }
    # Errors across files would only follow from these, so they wait until every file is valid.
    if errors or postgresql is None:
        raise SourceError("\n".join(errors))
    sources = Sources(
        postgresql, {name: extension for name, extension in extensions.items() if extension}
    )
    if errors := _errors_across_files(sources):
        raise SourceError("\n".join(errors))
    return sources


def _load[M: BaseModel](model: type[M], root: Path, file: Path, errors: list[str]) -> M | None:
    try:
        return model.model_validate(
            yaml.safe_load((root / file).read_text()), context={"file": file}
        )
    except yaml.YAMLError as e:
        errors.append(f"{file}: {e}")
    except ValidationError as e:
        for error in e.errors():
            location = ".".join(map(str, error["loc"])) or "document"
            errors.append(f"{file}: {location}: {error['msg']}")
    return None


def _errors_across_files(sources: Sources) -> list[str]:
    errors = []
    for source in [sources.postgresql, *sources.extensions.values()]:
        for target, count in Counter(source.targets()).items():
            if count > 1:
                errors.append(f"{source.file}: {target} is listed more than once")
    for extension in sources.extensions.values():
        for target in extension.targets():
            if not sources.postgresql.runs_on(target):
                errors.append(f"{extension.file}: {target} has no base image in postgresql.yaml")
        for name in extension.required_extensions:
            required = sources.extensions.get(name)
            if required is None:
                errors.append(f"{extension.file}: requires {name}, which isn't in extensions/")
                continue
            for target in extension.targets():
                if not required.runs_on(target):
                    errors.append(
                        f"{extension.file}: {target} needs {name}, which has no image for it"
                    )
    try:
        dependencies = {name: e.required_extensions for name, e in sources.extensions.items()}
        TopologicalSorter(dependencies).prepare()
    except CycleError as e:
        errors.append(f"extensions/: required_extensions form a cycle: {' -> '.join(e.args[1])}")
    return errors
