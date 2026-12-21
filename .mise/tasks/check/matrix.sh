#!/usr/bin/env bash
#MISE description="Fail if a major and OS are listed twice in one file, or an extension has no base image or required extension for them"
set -euo pipefail

errors=$(yq --no-doc '
    filename as $file
    | [load("postgresql.yaml").images[] | .major as $major | .os[] | "PostgreSQL " + ($major | tostring) + " on " + .] as $base
    | [.images[] | .major as $major | .os[] | "PostgreSQL " + ($major | tostring) + " on " + .] as $entries
    | (
        (
            $entries | group_by(.) | .[] | select(length > 1)
            | $file + ": " + .[0] + " is listed more than once"
        ),
        (
            $entries[] | select($file != "postgresql.yaml") | select(. as $entry | $base | any_c(. == $entry) | not)
            | $file + ": " + . + " has no base image in postgresql.yaml"
        ),
        (
            (.required_extensions // [])[] as $required ireduce ([]; . + [
                [load("extensions/" + $required + ".yaml").images[] | .major as $major | .os[] | "PostgreSQL " + ($major | tostring) + " on " + .] as $available
                | $entries[] | select(. as $entry | $available | any_c(. == $entry) | not)
                | $file + ": " + . + " needs " + $required + ", which has no image for it"
            ])
            | .[]
        )
    )
' postgresql.yaml extensions/*.yaml)

if [[ -n $errors ]]; then
    echo "$errors" >&2
    exit 1
fi
