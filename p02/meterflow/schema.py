# WSU-DTS 206 Data Engineering Laboratory
# MeterFlow  |  schema.py: the schema contracts that every file must meet (Practical 2)
# (c) 2026 Wellspring University, Faculty of Computing. For registered WSU-DTS 206 students.
"""A schema contract is a written, testable agreement about a dataset: which columns it has, what type each holds,
which are required and which values are allowed. The pipeline checks every file against its contract before it
trusts it, and the same contract later produces the data dictionary (Practical 12)."""
import re
from collections import Counter
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Field:
    name: str
    kind: str                       # "text", "int", "float", "timestamp" or "date"
    required: bool = True
    pattern: str = ""               # a regular expression the text must match completely
    allowed: tuple = ()             # the only values allowed (empty: any)
    minimum: float = None
    maximum: float = None
    description: str = ""


@dataclass(frozen=True)
class Violation:
    line: int                       # line in the source file (or row number if there is none)
    column: str
    value: str
    rule: str                       # "required", "pattern" or "allowed"


@dataclass
class Contract:
    name: str
    fields: list = field(default_factory=list)

    @property
    def names(self):
        return [f.name for f in self.fields]


METER_ID = r"[A-Z]{3}-[GDS][0-9]"

RAW_READINGS = Contract("Vendor A meter export (raw text)", [
    Field("meter_id", "text", description="Meter identifier as written by the vendor"),
    Field("timestamp", "text", description="Start of the hour, in one of the vendor's date formats"),
    Field("kwh", "text", required=False, description="Energy in that hour as text; may be missing"),
])

READING = Contract("reading (warehouse table)", [
    Field("meter_id", "text", pattern=METER_ID, description="Meter that measured the energy; must exist in meter"),
    Field("ts", "timestamp", description="Start of the hour, local time (WAT, UTC+1), YYYY-MM-DD HH:00"),
    Field("kwh", "float", minimum=0, description="Energy delivered in that hour, in kilowatt-hours"),
    Field("source_file", "text", description="File the value came from"),
    Field("source_line", "int", minimum=2, description="Line of that file (the header is line 1)"),
    Field("run_id", "text", required=False, description="Pipeline run that loaded the value (Practical 8)"),
])

METER = Contract("meter (warehouse table)", [
    Field("meter_id", "text", pattern=METER_ID, description="Unique meter identifier: building code, source letter, number"),
    Field("source", "text", allowed=("grid", "generator", "solar"), description="Where the energy comes from"),
    Field("capacity_kw", "float", minimum=0, description="Largest power the meter's supply can deliver, in kW"),
    Field("installed", "date", required=False, description="Date the meter was installed"),
    Field("location_building", "text", description="Building the meter serves"),
    Field("location_zone", "text", required=False, allowed=("North", "Central", "South"), description="Campus zone"),
])


def check_columns(df, contract):
    """(missing, extra): contract columns absent from df, and df columns the contract does not know (both sorted).
    The helper column source_line is never 'extra'."""
    # TODO (P2 Part A): compare set(df.columns) (without "source_line") with set(contract.names).
    return [], []


def check_values(df, contract):
    """Every text-level violation: a required value that is empty, a value that does not match the pattern, or a
    value outside `allowed`. Empty optional values are not checked further. Returns a list of Violation."""
    out = []
    lines = df["source_line"] if "source_line" in df.columns else range(1, len(df) + 1)
    for f in contract.fields:
        if f.name not in df.columns:
            continue
        for line, raw in zip(lines, df[f.name]):
            value = "" if raw is None else str(raw).strip()
            if value == "":
                if f.required:
                    out.append(Violation(int(line), f.name, value, "required"))
                continue
            # TODO (P2 Part B): if the field has a pattern and re.fullmatch does not match the value, record a
            # "pattern" violation; otherwise, if the field has allowed values and the value is not one of them,
            # record an "allowed" violation.
            pass
    return out


def summarise(violations):
    """Counts by (column, rule), most common first."""
    return Counter((v.column, v.rule) for v in violations).most_common()
