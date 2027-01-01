from __future__ import annotations

import json

from half_json._helpers import insert_at, remove_range
from half_json.diagnosis import ErrorType, ParseContext
from half_json.rules import FixCandidate


class InsertMissingKey:
    name = "insert_missing_key"

    def applies_to(self, ctx: ParseContext) -> bool:
        return ctx.error_type == ErrorType.OBJECT_EXPECT_KEY

    def apply(self, ctx: ParseContext) -> FixCandidate | None:
        pos = ctx.pos
        nc = ctx.nextchar
        lc = ctx.lastchar
        line = ctx.input

        if nc == "":
            return FixCandidate(insert_at(line, "}", pos), self.name)
        if nc == ":":
            return FixCandidate(insert_at(line, '""', pos), self.name)
        if lc in "{," and nc == ",":
            return FixCandidate(remove_range(line, pos, pos + 1), self.name)
        if lc == "," and nc == "}":
            return FixCandidate(remove_range(line, pos - 1, pos), self.name)
        if nc in "[{":
            return FixCandidate(insert_at(line, '"":', pos), self.name)
        # Fallback: insert a quote to start a key
        return FixCandidate(insert_at(line, '"', pos), self.name)


class InsertMissingColon:
    name = "insert_missing_colon"

    def applies_to(self, ctx: ParseContext) -> bool:
        return ctx.error_type == ErrorType.OBJECT_EXPECT_COLON

    def apply(self, ctx: ParseContext) -> FixCandidate | None:
        # An apparent empty key may be a doubled opening quote. Only remove
        # it if the second quote starts a complete key followed by a colon.
        prefix = ctx.input[: ctx.pos].rstrip()
        if prefix.endswith('""') and prefix[:-2].rstrip().endswith(("{", ",")):
            start = len(prefix) - 1
            try:
                _, end = json.JSONDecoder().raw_decode(ctx.input, start)
            except json.JSONDecodeError:
                pass
            else:
                if ctx.input[end:].lstrip().startswith(":"):
                    return FixCandidate(remove_range(ctx.input, start - 1, start), self.name)
        return FixCandidate(insert_at(ctx.input, ":", ctx.pos), self.name)


class InsertMissingValue:
    name = "insert_missing_value"

    def applies_to(self, ctx: ParseContext) -> bool:
        return ctx.error_type == ErrorType.OBJECT_EXPECT_VALUE

    def apply(self, ctx: ParseContext) -> FixCandidate | None:
        pos = ctx.pos
        nc = ctx.nextchar
        lc = ctx.lastchar
        line = ctx.input

        if nc == "":
            if lc == "{":
                return FixCandidate(insert_at(line, "}", pos), self.name)
            return FixCandidate(insert_at(line, "null}", pos), self.name)
        if nc == "}":
            return FixCandidate(insert_at(line, "null", pos), self.name)
        return FixCandidate(insert_at(line, '"', pos), self.name)


class CloseOrCommaObject:
    name = "close_or_comma_object"

    def applies_to(self, ctx: ParseContext) -> bool:
        return ctx.error_type == ErrorType.OBJECT_EXPECT_COMMA

    def apply(self, ctx: ParseContext) -> FixCandidate | None:
        pos = ctx.pos
        nc = ctx.nextchar
        line = ctx.input

        if nc == "":
            return FixCandidate(insert_at(line, "}", pos), self.name)
        return FixCandidate(insert_at(line, ",", pos), self.name)
