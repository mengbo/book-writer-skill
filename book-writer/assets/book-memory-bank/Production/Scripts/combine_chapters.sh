#!/usr/bin/env bash
#
# Combine chapter files into Manuscript/COMBINED.md.
#
# Reading order: Prologue, Chapter 1..N (InterludeN follows ChapterN), Epilogue.
# Names may use spaces, underscores, or hyphens: Chapter01.md, chapter-1.md,
# "Chapter 1 - The Road.md". Old copies such as Chapter01_old.md are skipped.
#
# Usage: combine_chapters.sh [--strict]
#   --strict  Stop if any chapter still contains a [NEED RESEARCH] flag.
#
# Exit codes: 0 success, 1 assembly error, 2 bad usage, 3 open research flags.
# The previous COMBINED.md is only replaced after a complete, successful build.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
CHAPTERS_DIR="$PROJECT_ROOT/Chapters"
MANUSCRIPT_DIR="$PROJECT_ROOT/Manuscript"
OUTPUT_FILE="$MANUSCRIPT_DIR/COMBINED.md"
FRONT_MATTER_FILE="$PROJECT_ROOT/Front_Matter.md"
BACK_MATTER_FILE="$PROJECT_ROOT/Back_Matter.md"
PAGE_BREAK="<div style='page-break-before: always;'></div>"
FLAG='[NEED RESEARCH'

STRICT=0
for arg in "$@"; do
    case "$arg" in
        --strict) STRICT=1 ;;
        -h|--help) sed -n '3,13p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $arg (try --help)" >&2; exit 2 ;;
    esac
done

info() { echo "$1"; }
warn() { echo "Warning: $1" >&2; }
die() { echo "Error: $1" >&2; exit 1; }

# Prints the Arabic value of a Chinese numeral (一, 二十三, 一百零五), or fails.
cn_num() {
    local text tokens token total=0 section=0 number=0 unit last_digit=0
    text="$(printf '%s' "$1" | sed \
        -e 's/零/ 0 /g' -e 's/〇/ 0 /g' -e 's/一/ 1 /g' -e 's/二/ 2 /g' -e 's/两/ 2 /g' \
        -e 's/三/ 3 /g' -e 's/四/ 4 /g' -e 's/五/ 5 /g' -e 's/六/ 6 /g' -e 's/七/ 7 /g' \
        -e 's/八/ 8 /g' -e 's/九/ 9 /g' -e 's/十/ U10 /g' -e 's/百/ U100 /g' \
        -e 's/千/ U1000 /g' -e 's/万/ U10000 /g')"
    for token in $text; do
        case "$token" in
            0|1|2|3|4|5|6|7|8|9)
                if [ "$last_digit" = 1 ] && [ "$number" != 0 ]; then return 1; fi
                number=$((token)); last_digit=1 ;;
            U10|U100|U1000)
                unit="${token#U}"
                if [ "$number" -eq 0 ]; then number=1; fi
                section=$((section + number * unit)); number=0; last_digit=0 ;;
            U10000)
                if [ "$number" -eq 0 ]; then number=1; fi
                total=$((total + (section + number) * 10000)); section=0; number=0; last_digit=0 ;;
            *) return 1 ;;
        esac
    done
    printf '%s' $((total + section + number))
}

# Prints "section number order" for a recognized name, "retired" for an old
# copy, and nothing for a file that is not part of the book.
classify() {
    local stem rest section number order cn
    stem="$(printf '%s' "$1" | tr '[:upper:]' '[:lower:]')"
    if [[ "$stem" =~ ^prologue(.*)$ ]]; then
        section=0; number=0; order=0; rest="${BASH_REMATCH[1]}"
    elif [[ "$stem" =~ ^(序章|序言|楔子|序)(.*)$ ]]; then
        section=0; number=0; order=0; rest="${BASH_REMATCH[2]}"
    elif [[ "$stem" =~ ^epilogue(.*)$ ]]; then
        section=2; number=0; order=0; rest="${BASH_REMATCH[1]}"
    elif [[ "$stem" =~ ^(尾声|后记|终章|尾章|结局)(.*)$ ]]; then
        section=2; number=0; order=0; rest="${BASH_REMATCH[2]}"
    elif [[ "$stem" =~ ^chapter[[:space:]_.-]*([0-9]+)(.*)$ ]]; then
        section=1; number=$((10#${BASH_REMATCH[1]})); order=0; rest="${BASH_REMATCH[2]}"
    elif [[ "$stem" =~ ^第[[:space:]]*([0-9]+)[[:space:]]*(章|回)(.*)$ ]]; then
        section=1; number=$((10#${BASH_REMATCH[1]})); order=0; rest="${BASH_REMATCH[3]}"
    elif [[ "$stem" =~ ^第([零〇一二两三四五六七八九十百千万]+)(章|回)(.*)$ ]]; then
        cn="$(cn_num "${BASH_REMATCH[1]}")" || return 0
        [ -n "$cn" ] && [ "$cn" -gt 0 ] || return 0
        section=1; number=$cn; order=0; rest="${BASH_REMATCH[3]}"
    elif [[ "$stem" =~ ^interlude[[:space:]_.-]*([0-9]+)(.*)$ ]]; then
        section=1; number=$((10#${BASH_REMATCH[1]})); order=1; rest="${BASH_REMATCH[2]}"
    elif [[ "$stem" =~ ^(间章|幕间|插章)[[:space:]_.-]*([0-9]+)(.*)$ ]]; then
        section=1; number=$((10#${BASH_REMATCH[2]})); order=1; rest="${BASH_REMATCH[3]}"
    elif [[ "$stem" =~ ^(间章|幕间|插章)[[:space:]_.-]*([零〇一二两三四五六七八九十百千万]+)(.*)$ ]]; then
        cn="$(cn_num "${BASH_REMATCH[2]}")" || return 0
        [ -n "$cn" ] && [ "$cn" -gt 0 ] || return 0
        section=1; number=$cn; order=1; rest="${BASH_REMATCH[3]}"
    else
        return 0
    fi

    rest="${rest//[()]/ }"
    while [[ "$rest" =~ ^[[:space:]_.　·-](.*)$ ]]; do rest="${BASH_REMATCH[1]}"; done
    while [[ "$rest" =~ ^(.*)[[:space:]_.　·-]$ ]]; do rest="${BASH_REMATCH[1]}"; done
    if [[ "$rest" =~ ^(old|draft|backup|bak|copy|wip|archive|prev|previous|v[0-9]+|rev[0-9]*|旧稿|旧版|草稿|备份|副本|存档|归档|废弃)([[:space:]_.-]*[0-9]+)?$ ]]; then
        echo "retired"
    else
        echo "$section $number $order"
    fi
}

# Puts blank lines around "---" so Pandoc reads a scene break, not a heading.
normalize_scene_breaks() {
    awk '
    function emit(text) {
        if (need_blank && text != "") print ""
        need_blank = 0
        print text
        previous = text
    }
    function scene_break() {
        if (previous != "") print ""
        print "---"
        previous = "---"
        need_blank = 1
    }
    {
        line = $0
        sub(/\r$/, "", line)
        if (NR == 1 && line ~ /^ *--- *$/) { pending = 1; next }
        if (pending) {
            pending = 0
            if (line ~ /^[A-Za-z0-9_-]+:/) { print "---"; in_yaml = 1 } else scene_break()
        }
        if (in_yaml) {
            print line
            if (line ~ /^(---|\.\.\.) *$/) { in_yaml = 0; previous = line }
            next
        }
        if (match(line, /^ ? ? ?(```+|~~~+)/)) {
            marker = substr(line, RSTART, RLENGTH)
            rest = substr(line, RSTART + RLENGTH)
            gsub(/ /, "", marker)
            if (!fence_length) {
                fence_char = substr(marker, 1, 1)
                fence_length = length(marker)
                emit(line)
                next
            }
            if (substr(marker, 1, 1) == fence_char && length(marker) >= fence_length && rest ~ /^[ \t]*$/) {
                fence_length = 0
                emit(line)
                next
            }
        }
        if (!fence_length && line ~ /^ *--- *$/) { scene_break(); next }
        emit(line)
    }
    END { if (pending) print "---" }
    ' "$1"
}

[ -d "$CHAPTERS_DIR" ] || die "Chapters directory not found at $CHAPTERS_DIR"
mkdir -p "$MANUSCRIPT_DIR"

INDEX="$(mktemp "$MANUSCRIPT_DIR/.chapters.XXXXXX")"
TEMP_OUTPUT="$(mktemp "$MANUSCRIPT_DIR/.combined.XXXXXX")"
SNAPSHOT_DIR="$(mktemp -d "$MANUSCRIPT_DIR/.sources.XXXXXX")"
trap 'rm -rf "$INDEX" "$TEMP_OUTPUT" "$SNAPSHOT_DIR"' EXIT

shopt -s nullglob
for file in "$CHAPTERS_DIR"/*.md; do
    name="$(basename "$file")"
    key="$(classify "${name%.md}")"
    case "$key" in
        "") warn "Skipping $name (not a Prologue, Chapter, Interlude, or Epilogue name)" ;;
        retired) warn "Skipping $name (looks like an old copy)" ;;
        *) printf '%s\t%s\n' "$key" "$file" >> "$INDEX" ;;
    esac
done

[ -s "$INDEX" ] || die "No chapter files found in $CHAPTERS_DIR"

SORTED="$(LC_ALL=C sort -t ' ' -k1,1n -k2,2n -k3,3n "$INDEX")"

DUPLICATES="$(printf '%s\n' "$SORTED" | cut -f1 | uniq -d)"
if [ -n "$DUPLICATES" ]; then
    while IFS= read -r key; do
        echo "Error: these files claim the same place in the book:" >&2
        printf '%s\n' "$SORTED" | awk -F '\t' -v k="$key" '$1 == k { print "  " $2 }' >&2
    done <<< "$DUPLICATES"
    exit 1
fi

FILES=()
while IFS=$'\t' read -r _ file; do FILES+=("$file"); done <<< "$SORTED"

GAPS="$(printf '%s\n' "$SORTED" | cut -f1 | awk '
    $1 == 1 && $3 == 0 { if (seen && $2 > last + 1) printf "%d-%d ", last + 1, $2 - 1; last = $2; seen = 1 }')"
[ -z "$GAPS" ] || warn "Chapter numbers are missing: $GAPS"

SOURCES=()
[ ! -f "$FRONT_MATTER_FILE" ] || SOURCES+=("$FRONT_MATTER_FILE")
SOURCES+=("${FILES[@]}")
[ ! -f "$BACK_MATTER_FILE" ] || SOURCES+=("$BACK_MATTER_FILE")

# Check and assemble the same copy of each file, even if a chapter is edited mid-build.
SNAPSHOTS=()
for index in "${!SOURCES[@]}"; do
    file="${SOURCES[$index]}"
    [ -r "$file" ] || die "Cannot read $file"
    cp "$file" "$SNAPSHOT_DIR/$index" || die "Cannot read $file"
    SNAPSHOTS+=("$SNAPSHOT_DIR/$index")
done

FLAGGED=0
for index in "${!SNAPSHOTS[@]}"; do
    count="$(grep -Fc "$FLAG" "${SNAPSHOTS[$index]}" || true)"
    if [ "$count" -gt 0 ]; then
        warn "$(basename "${SOURCES[$index]}") has $count open [NEED RESEARCH] flag(s)"
        FLAGGED=$((FLAGGED + count))
    fi
done
if [ "$STRICT" -eq 1 ] && [ "$FLAGGED" -gt 0 ]; then
    echo "Error: resolve $FLAGGED research flag(s) before the final build." >&2
    exit 3
fi

info "Assembling ${#FILES[@]} chapter file(s)..."
for index in "${!SNAPSHOTS[@]}"; do
    if ! grep -q '[^[:space:]]' "${SNAPSHOTS[$index]}"; then
        warn "Skipping $(basename "${SOURCES[$index]}") (the file is empty)"
        continue
    fi
    if [ -s "$TEMP_OUTPUT" ]; then
        printf '\n\n%s\n\n' "$PAGE_BREAK" >> "$TEMP_OUTPUT"
    fi
    normalize_scene_breaks "${SNAPSHOTS[$index]}" >> "$TEMP_OUTPUT"
done

[ -s "$TEMP_OUTPUT" ] || die "Every chapter file is empty. Your previous manuscript was kept."

mv -f "$TEMP_OUTPUT" "$OUTPUT_FILE"

WORDS="$({ grep -Fv "$PAGE_BREAK" "$OUTPUT_FILE" || true; } | wc -w | tr -d ' ')"
info "Manuscript complete: $OUTPUT_FILE"
info "Chapter files: ${#FILES[@]}. Estimated words: $WORDS."
